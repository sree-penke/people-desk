"""Run with python -m unittest -v. Tests never touch the project database."""

import json
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from sqlalchemy.exc import OperationalError

from agent import EXAMPLES, QuestionError, ask
from database import initialize
from db_connection import EmployeeStore
from server import Handler


class EmployeeTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test company.db"
        initialize(self.path)
        self.store = EmployeeStore(self.path)
        self.addCleanup(self.store.engine.dispose)

    def rows(self, question):
        return ask(self.store, question)["rows"]

    def test_help_examples(self):
        for question in EXAMPLES:
            with self.subTest(question=question):
                self.assertTrue(self.rows(question))

    def test_highest_salary(self):
        answer = ask(self.store, EXAMPLES[0])
        self.assertEqual(answer["rows"][0]["name"], "Arjun Reddy")
        self.assertIn("24,00,000", answer["answer"])
        self.assertIn(":area", answer["sql"])
        self.assertEqual(answer["params"], {"area": "it"})

    def test_tied_salaries(self):
        rows = self.rows("Who is the lowest-paid employee in Sales?")
        self.assertEqual([r["name"] for r in rows], ["Dev Kapoor", "Nikhil Jain"])

    def test_counts(self):
        for question, number in [
            ("How many employees?", 24), ("Count employees", 24),
            ("What is the employee count?", 24), ("How many IT employees are there?", 7),
            ("How many people work in Hyderabad?", 5), ("Count employees in HR", 4),
            ("How many employees earn above 15 lakh?", 7)
        ]:
            with self.subTest(question=question):
                self.assertEqual(self.rows(question), [{"employees": number}])

    def test_departments(self):
        rows = self.rows("Headcount by department")
        self.assertEqual({r["department"]: r["employees"] for r in rows},
                         {"Finance": 4, "HR": 4, "IT": 7, "Marketing": 4, "Sales": 5})
        self.assertEqual(self.rows("How many departments are there?"), [{"departments": 5}])

    def test_salary(self):
        self.assertEqual(self.rows("average salary in Finance"), [{"average_salary": 1130000}])
        self.assertEqual(len(self.rows("average salary by department")), 5)
        self.assertEqual(len(self.rows("employees earning above 12 lakh in IT")), 4)
        self.assertEqual(len(self.rows("Who earns above 15,00,000?")), 7)
        self.assertEqual(self.rows("Top 3 earners in IT")[1]["name"], "Rohan Kumar")

    def test_search(self):
        self.assertEqual(len(self.rows("Find Rao")), 2)
        self.assertEqual(self.rows("What is Priya Singh's salary?")[0]["salary"], 1350000)
        self.assertEqual(len(self.rows("Who works in IT?")), 7)
        self.assertEqual(len(self.rows("Hyderabad team")), 5)
        self.assertEqual(self.rows("Find Nobody"), [])
        self.assertEqual(self.rows("Highest salary in Unknown"), [])

    def test_invalid_questions(self):
        for question in ["", "x" * 241, None, "What is the weather today?",
                         "Delete all employees", "Select * from employees", "top 0 earners",
                         "Find Reddy'; DROP TABLE employees; --", "update salaries"]:
            with self.subTest(question=question), self.assertRaises(QuestionError):
                ask(self.store, question)

    def test_read_only_database(self):
        self.assertEqual(self.store.read("PRAGMA query_only")[0]["query_only"], 1)
        with self.assertRaises(OperationalError):
            self.store.read("DELETE FROM employees")
        self.assertEqual(len(self.rows("List employees")), 24)

    def test_no_overwrite_and_live_results(self):
        connection = sqlite3.connect(self.path)
        try:
            with connection:
                connection.execute("UPDATE employees SET salary = 3000000 WHERE id = 1")
        finally:
            connection.close()
        self.assertFalse(initialize(self.path))
        self.assertEqual(self.rows(EXAMPLES[0])[0]["name"], "Aarav Mehta")

    def test_http(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            server.store = self.store
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for method, path, question, status in [
                    ("GET", "/", None, 200), ("GET", "/api/employees", None, 200),
                    ("POST", "/api/ask", EXAMPLES[0], 200),
                    ("POST", "/api/ask", "drop table employees", 400),
                    ("GET", "/company.db", None, 404)
                ]:
                    with self.subTest(path=path, question=question):
                        client = HTTPConnection("127.0.0.1", server.server_port, timeout=4)
                        try:
                            body = json.dumps({"question": question}) if question else None
                            client.request(method, path, body, {"Content-Type": "application/json"})
                            response = client.getresponse()
                            self.assertEqual(response.status, status)
                            content = response.read()
                            if question == EXAMPLES[0]:
                                self.assertIn(b"Arjun Reddy", content)
                            if path == "/api/employees":
                                self.assertEqual(len(json.loads(content)["employees"]), 24)
                        finally:
                            client.close()
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
