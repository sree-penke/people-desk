"""Run the terminal assistant or start the local website with --web."""

import argparse
import json

from agent import EXAMPLES, QuestionError, ask, money
from db_connection import EmployeeStore


def print_answer(store, question, show_sql):
    try:
        result = ask(store, question)
    except QuestionError as error:
        print(error)
        return
    print(result["answer"])
    rows = result["rows"]
    if rows and (len(rows) > 1 or len(rows[0]) > 1):
        keys = list(rows[0])
        table = [[key.replace("_", " ").title() for key in keys]]
        for row in rows:
            table.append([money(row[k]) if "salary" in k else str(row[k]) for k in keys])
        widths = [max(map(len, column)) for column in zip(*table)]
        for row in table:
            print("  ".join(value.ljust(width) for value, width in zip(row, widths)))
    if show_sql:
        print(result["sql"])
        print("Parameters:", json.dumps(result["params"]))


def main():
    parser = argparse.ArgumentParser(description="Explore fictional employee records.")
    parser.add_argument("question", nargs="?", help="Ask one question and exit")
    parser.add_argument("--sql", action="store_true", help="Show SQL and bound parameters")
    parser.add_argument("--web", action="store_true", help="Start the local browser interface")
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    try:
        store = EmployeeStore()
    except FileNotFoundError as exc:
        parser.error(str(exc))
    if args.web:
        from server import serve

        serve(store, args.port)
    elif args.question:
        print_answer(store, args.question, args.sql)
    else:
        print("PeopleDesk | Fictional employees | Annual salaries in INR")
        print("Enter a question, 'help' for examples, 'sql' to toggle SQL or 'exit' to quit.")
        while True:
            try:
                question = input("\nYou > ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            command = question.lower()
            if command in {"quit", "exit"}:
                break
            if command == "help":
                print("\n".join(EXAMPLES))
            elif command == "sql":
                args.sql = not args.sql
                print("Show SQL:", args.sql)
            elif question:
                print_answer(store, question, args.sql)


if __name__ == "__main__":
    main()
