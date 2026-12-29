"""Share a read-only SQLAlchemy engine with LangChain and the application."""

import sqlite3

from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from database import DB_PATH


class EmployeeStore:
    def __init__(self, path=DB_PATH):
        if not path.is_file():
            raise FileNotFoundError("Run python database.py first.")

        def connect():
            connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            connection.execute("PRAGMA query_only = ON")
            return connection

        self.engine = create_engine("sqlite://", creator=connect, poolclass=NullPool)

    def inspect_with_langchain(self):
        from langchain_community.utilities import SQLDatabase

        return SQLDatabase(self.engine, include_tables=["employees"], sample_rows_in_table_info=0)

    def read(self, statement, params=None):
        # Statements come from application templates. User values are bound separately.
        with self.engine.connect() as connection:
            result = connection.execute(text(statement), params or {})
            return [dict(row) for row in result.mappings()]


if __name__ == "__main__":
    store = EmployeeStore()
    schema = store.inspect_with_langchain()
    print("LangChain tables:", list(schema.get_usable_table_names()))
    print(schema.get_table_info(["employees"]))
    print("Employee count:", schema.run("SELECT COUNT(*) FROM employees"))
    print("Query-only mode:", store.read("PRAGMA query_only")[0]["query_only"])
