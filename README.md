# PeopleDesk

A local employee directory and question-answering app. It uses 24 fictional employees in five departments. Salary means annual pay in Indian rupees. The original schema and sample records were missing from the briefing, so this project uses a new example dataset.

## Start on this laptop

Open PowerShell in the project folder. The Python 3.12 virtual environment and database are already prepared.

```powershell
Set-Location 'C:\Users\SriVamsi-Work\python projects\chatbot'
.\.venv\Scripts\python.exe main.py --web
```

Open [PeopleDesk](http://127.0.0.1:8766/). If a server is already running at that address, just open the link. To stop a server started from your terminal, press Ctrl+C. To run a second copy, add `--port 8767` and open the address printed in PowerShell.

Use **Help** to try a supported question. **View SQL** shows the query and the values sent to SQLite. Search and filter the directory independently of the question box. Click a column heading to change the sort order.

## Try the terminal

```powershell
.\.venv\Scripts\python.exe main.py --sql "Who is the highest-paid employee in IT?"
.\.venv\Scripts\python.exe main.py
```

In interactive mode type `help` for examples, `sql` to toggle the query display or `exit` to quit.

- Who works in IT?
- Find Rao
- What is Priya Singh's salary?
- How many employees are in each department?
- Top 3 earners in IT
- Average salary in Finance
- Who earns more than 15 lakh?
- Show employees in Hyderabad

The current version recognizes specific English patterns, with one city or department filter at a time. It does not use a language model. Unknown wording may need rephrasing. An exact top or bottom N uses name order to resolve ties. A highest or lowest salary question returns every employee tied at that salary.

## Follow a question through the code

For a beginner-friendly explanation of the architecture and technology decisions, see [ARCHITECTURE.md](ARCHITECTURE.md).

1. `main.py` accepts a terminal question. In browser mode, `web/index.html`, `app.css`, `illustration.svg` and `app.js` provide the interface. `server.py` passes the question to the same Python function via a local HTTP endpoint.
2. `agent.py` recognizes the question and chooses a predefined SQL query. For the highest-paid IT employee, it filters the IT department, calculates its maximum salary, then finds everyone earning that amount. It passes the filter value separately from the SQL text.
3. `db_connection.py` uses SQLAlchemy to open a read-only SQLite connection. SQLite stores data in `company.db`, so no database server is required. The application executes the query and formats the returned records.
4. `database.py` is the separate setup script. It creates and fills the employees table only when the file is absent. Its columns are `id`, `name`, `department`, `job_title`, `city` and `salary`.

### Check the database and run tests

```powershell
.\.venv\Scripts\python.exe db_connection.py
.\.venv\Scripts\python.exe -m unittest -v
```

The first command uses LangChain Community's `SQLDatabase` to inspect the schema and count employees. The installed package emits a retirement warning, so this dependency is isolated to the inspection exercise. The regular application uses SQLAlchemy directly. Tests in `test_app.py` use separate temporary databases.

### Set up a fresh copy only

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe database.py
```

## Progress and limits

- Complete — Python environment, fictional data, SQLite connection, LangChain schema check, rule-based questions, terminal and browser interfaces, read-only access, automated tests.
- Deferred — model integration and an AI agent that chooses tools. A language model interprets text, an agent decides when to invoke a tool, and a framework like LangChain can coordinate that process. The current query function is a tool that a future agent could call.
- Later — PostgreSQL migration and Azure Blob Storage for documents.

This is a single-machine learning project. The server listens on 127.0.0.1 and serves the whole sample directory to the browser. There are no user accounts or salary permissions. Keep the sample data fictional.
