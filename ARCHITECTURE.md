# PeopleDesk architecture

This document explains how PeopleDesk works and why each technology was chosen. It is written for someone who is new to Python applications, databases, and AI agents.

## 1. What are we building?

PeopleDesk is a local employee information application. A user asks a question in normal English, such as:

> Who is the highest-paid employee in IT?

PeopleDesk finds the matching records in a database and shows the answer. The application currently uses a small, safe question parser. Ollama and an LLM are deliberately deferred so that the database, application flow, and security are understandable first.

The sample data is fictional. It contains 24 employees in five departments.

## 2. The complete request flow

```mermaid
flowchart LR
    U[User question] --> C{Choose an interface}
    C --> B[Browser interface]
    C --> T[Terminal interface]
    B --> H[server.py HTTP handler]
    T --> M[main.py]
    H --> A[agent.py question parser]
    M --> A
    A --> Q[Safe SQL template + bound values]
    Q --> S[db_connection.py EmployeeStore]
    S --> D[(SQLite company.db)]
    D --> S
    S --> A
    A --> R[Readable answer and result rows]
    R --> B
    R --> T
```

In plain language:

1. The browser or terminal receives the user's question.
2. `agent.py` recognizes a supported question pattern.
3. The application selects a predefined, read-only SQL statement.
4. The employee name, department, city, or salary is passed as a bound parameter.
5. `EmployeeStore` runs the statement through a read-only SQLite connection.
6. The result is formatted as a sentence and, when useful, a table.

The browser and terminal use the same question and database logic. This prevents the two interfaces from producing different answers.

## 3. The main parts

| Part | File or technology | Responsibility |
| --- | --- | --- |
| User interface | `web/index.html`, `web/app.css`, `web/app.js` | Displays the directory, question box, filters, and results. |
| Local web server | `server.py` | Serves the browser files and exposes local `/api/employees` and `/api/ask` endpoints. |
| Terminal interface | `main.py` | Accepts questions in PowerShell and prints answers and optional SQL. |
| Question layer | `agent.py` | Recognizes supported English patterns and chooses a safe query. |
| Database access | `db_connection.py` | Opens SQLite in read-only mode and executes parameterized statements. |
| Database setup | `database.py` | Creates the fictional `employees` table and seeds it once. |
| Database | `company.db` | Stores employee records locally in SQLite. It is generated locally and is not committed to Git. |
| Tests | `test_app.py` | Checks answers, security rules, the database connection, and HTTP endpoints. |

## 4. Important terms

These terms are related but have different meanings.

### Database

A database stores structured information. SQLite is the database engine used here. The `employees` table has these columns:

| Column | Meaning |
| --- | --- |
| `id` | Unique employee number |
| `name` | Employee name |
| `department` | Department such as IT or Finance |
| `job_title` | Employee's role |
| `city` | Office location |
| `salary` | Annual salary in INR |

### LLM

An LLM, or large language model, reads and generates text. An LLM could turn many different wordings of a question into a structured request. PeopleDesk does not call an LLM in the current version.

### Tool

A tool performs a specific operation. In this project, `EmployeeStore.read()` is the database tool. A future AI agent could call it after deciding that a database lookup is needed.

### Agent

An agent combines a model, instructions, and tools. It decides which tool to use and what to do next. The current `agent.py` is a learning step toward an agent. It parses known patterns but does not make open-ended decisions with an LLM yet.

### Framework

A framework provides reusable building blocks. LangChain is used only for the schema-inspection exercise in `db_connection.py`. The main application uses straightforward Python and SQLAlchemy so the learning path stays visible.

## 5. Technology decisions

### Python

**Chosen because**

- It is readable for a beginner.
- It has strong database and AI libraries.
- It works well on Windows PowerShell.

**Other options**

- JavaScript or TypeScript would be a good choice for a web-first product.
- Java or C# would be strong choices for a larger enterprise system.

**Why Python fits this project**

The project is primarily a learning exercise for databases and AI agents. Python keeps the amount of code small and makes each step easy to inspect.

### SQLite

**Chosen because**

- It needs no database server installation or account.
- The entire database is one local file.
- It is enough for 24 sample employees and a single-user learning application.

**Other options**

- PostgreSQL is a stronger choice for multiple users, concurrent writes, permissions, and production deployments.
- MySQL is another capable server database.
- A CSV file is simpler, but it does not provide the same SQL constraints and query behavior.

**Why SQLite fits now**

The first goal is to understand the question-to-query path. SQLite removes server setup while still teaching real SQL. PostgreSQL is planned as a later migration exercise.

### SQLAlchemy

**Chosen because**

- It gives Python a consistent database connection interface.
- It handles parameters and connection management.
- The code can move from SQLite toward PostgreSQL with fewer application changes.

**Other options**

- Python's built-in `sqlite3` module is smaller and perfectly adequate for a tiny SQLite-only script.
- A full ORM such as Django ORM can be useful when the application has many models and migrations.

**Why SQLAlchemy fits now**

It teaches a transferable database interface without hiding the SQL statements we are learning.

### Rule-based question parser

**Chosen because**

- Its behavior is predictable and easy to test.
- It cannot invent arbitrary SQL.
- It lets us finish and verify the complete application before adding model behavior.

**Other options**

- An LLM could understand more varied wording and generate a query.
- A fixed menu or form would be even more predictable, but less natural to use.
- A search engine could find text, but it is not designed for structured salary and department calculations.

**Why it fits now**

We can separate two learning problems. First we verify the database and application. Later we can replace or extend the parser with an LLM while keeping the database tool and read-only protections.

### Local HTTP server

**Chosen because**

- Python's standard library can serve this small local interface.
- It avoids adding a web framework while we learn the application flow.
- It listens only on `127.0.0.1`.

**Other options**

- Flask or FastAPI would provide routing, validation, and documentation features.
- Django would provide a larger full-stack framework.
- Streamlit would be convenient for a data-focused prototype.

**Why the standard library fits now**

The server has only two API routes and serves one page. A larger or public deployment should use a maintained web framework and a production server.

### LangChain

**Chosen for a limited exercise because**

- `SQLDatabase` demonstrates how a framework can inspect a database schema.
- It connects the project to the concepts in the original learning plan.

**Other options**

- Direct SQLAlchemy is simpler for the current application.
- LlamaIndex is another framework for retrieval and data applications.
- A model provider's SDK can be used without an orchestration framework.

**Why it is limited here**

The installed LangChain Community package reports that it is being sunset. The working application therefore uses SQLAlchemy directly, while `db_connection.py` keeps a small schema-inspection exercise. We can choose a current integration package when model integration begins.

### Ollama and a local LLM

**Planned later because**

- Ollama can run a model locally without sending employee questions to a hosted model.
- A local model can interpret more varied English questions.

**Other options**

- A hosted model API is usually easier to start and may produce stronger results, but it requires credentials and sends prompts to an external service.
- A cloud-hosted open model is another option with similar network and cost considerations.
- No model is the current option, which keeps the application deterministic.

**Why it is deferred**

The database and security boundaries should be tested before adding a model that can generate unpredictable text or SQL. A later agent should call a constrained database tool and never receive permission to perform writes.

## 6. Safety and data flow

The current application uses several protections:

- SQLite is opened with `mode=ro` and `PRAGMA query_only = ON`.
- SQL statements are selected from application templates.
- User values are bound as parameters rather than concatenated into SQL.
- Input rejects SQL words and comment markers such as `DROP`, `DELETE`, `SELECT`, `;`, and `--`.
- The HTTP server accepts requests only when the host is `127.0.0.1` or `localhost` on its listening port.
- The database setup script does not overwrite an existing database.
- The web application does not expose `company.db` as a static file.

These protections are appropriate for a local learning project. They are not a complete production security design. Production work would also need authentication, authorization, auditing, encrypted transport, secret management, backups, and a database account with the minimum required permissions.

## 7. Example walkthrough

For the question `Who is the highest-paid employee in IT?`:

1. The browser sends the text to `POST /api/ask`.
2. `server.py` validates that the request is JSON and passes the question to `ask()`.
3. `agent.py` recognizes the salary-ranking pattern and the `IT` department.
4. It builds a read-only query using `:area` as a bound parameter.
5. `EmployeeStore` opens the database in query-only mode.
6. SQLite finds the maximum salary within IT and returns the matching employee.
7. The application formats the result as `Arjun Reddy works in IT as Engineering Manager and earns INR 24,00,000 per year.`
8. The browser displays the answer and matching row.

## 8. Why the project is split into small files

Each file has one main responsibility. This is called separation of concerns.

- Database creation changes rarely, so it is isolated in `database.py`.
- Database reading is isolated in `db_connection.py`, making a future PostgreSQL change easier.
- Question interpretation is isolated in `agent.py`, making a future LLM replacement more focused.
- The terminal and browser are two interfaces over the same application logic.
- Tests can verify the parser and database without opening a browser.

This structure is slightly more files than a one-script prototype, but it makes the system easier to explain, test, and extend.

## 9. Planned evolution

The safest order for future work is:

1. Add more tests for the current question patterns.
2. Choose a current Ollama or hosted-model integration package.
3. Give the model a read-only employee lookup tool with a narrow schema.
4. Validate the model's tool arguments before executing anything.
5. Add PostgreSQL and compare the same tests against both databases.
6. Add authentication and authorization before using real employee data.
7. Add Azure Blob Storage for employee documents and a separate document-retrieval flow.

The browser, terminal, database tool, and tests can remain largely unchanged while the question layer grows from rules into an AI-assisted agent.

