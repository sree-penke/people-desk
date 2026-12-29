"""Create the fictional employee database. Only this module needs write access."""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().with_name("company.db")
# Full name, department, job title, office, annual salary in INR.
SAMPLE = [
    ("Aarav Mehta", "IT", "Software Engineer", "Hyderabad", 1200000),
    ("Aditi Nair", "HR", "HR Manager", "Bengaluru", 1450000),
    ("Ananya Rao", "Finance", "Financial Analyst", "Mumbai", 1050000),
    ("Arjun Reddy", "IT", "Engineering Manager", "Hyderabad", 2400000),
    ("Dev Kapoor", "Sales", "Account Executive", "Delhi", 900000),
    ("Diya Shah", "Marketing", "Brand Manager", "Mumbai", 1650000),
    ("Farah Khan", "Finance", "Finance Manager", "Bengaluru", 1850000),
    ("Isha Bose", "Marketing", "Content Writer", "Delhi", 720000),
    ("Kabir Das", "Sales", "Sales Manager", "Mumbai", 1750000),
    ("Kavya Iyer", "IT", "Data Engineer", "Chennai", 1550000),
    ("Kiran Patel", "HR", "Recruiter", "Hyderabad", 850000),
    ("Maya Joshi", "Sales", "Sales Analyst", "Bengaluru", 950000),
    ("Meera Krishnan", "IT", "QA Engineer", "Chennai", 1000000),
    ("Neha Gupta", "Finance", "Accountant", "Delhi", 800000),
    ("Nikhil Jain", "Sales", "Account Executive", "Hyderabad", 900000),
    ("Pooja Sharma", "HR", "HR Specialist", "Delhi", 950000),
    ("Priya Singh", "IT", "Software Engineer", "Bengaluru", 1350000),
    ("Rahul Menon", "Marketing", "SEO Specialist", "Chennai", 880000),
    ("Riya Verma", "Finance", "Accountant", "Mumbai", 820000),
    ("Rohan Kumar", "IT", "Cloud Engineer", "Bengaluru", 1600000),
    ("Sana Ali", "HR", "HR Coordinator", "Chennai", 650000),
    ("Tara Desai", "Marketing", "Designer", "Bengaluru", 1100000),
    ("Varun Roy", "Sales", "Sales Director", "Delhi", 2150000),
    ("Vikram Rao", "IT", "Data Analyst", "Hyderabad", 1150000),
]


def initialize(path=DB_PATH):
    """Create a new database without replacing or reseeding an existing file."""
    try:
        path.touch(exist_ok=False)
    except FileExistsError:
        return False

    connection = sqlite3.connect(path)
    try:
        with connection:
            connection.execute("BEGIN")
            connection.execute("""
                CREATE TABLE employees (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    department TEXT NOT NULL,
                    job_title TEXT NOT NULL,
                    city TEXT NOT NULL,
                    salary INTEGER NOT NULL CHECK (salary >= 0)
                )
            """)
            connection.executemany(
                "INSERT INTO employees (name, department, job_title, city, salary) "
                "VALUES (?, ?, ?, ?, ?)", SAMPLE
            )
    finally:
        connection.close()
    return True


if __name__ == "__main__":
    if initialize():
        print(f"Created {DB_PATH} with {len(SAMPLE)} fictional employees.")
    else:
        print(f"Already exists, left unchanged: {DB_PATH}")
