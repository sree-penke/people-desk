"""Rule-based English questions mapped to parameterized, read-only SQL."""

import re

FIELDS = "id, name, department, job_title, city, salary"
EXAMPLES = [
    "Who is the highest-paid employee in the IT department?",
    "How many employees are in each department?",
    "What is the average salary in Finance?",
    "Show employees in Hyderabad",
    "Who earns more than 15 lakh?",
    "Top 3 earners in IT",
    "What is Priya Singh's salary?",
    "Find Rao",
    "List departments",
]
UNSUPPORTED = "I couldn't match that question. Try a name, a department count or a salary question."
THRESHOLD = re.compile(
    r"(?:(how many) )?"
    r"(?:(?:employees|people) (?:who )?(?:earn|earning|with (?:a )?salary)?\s*|salary )?"
    r"(above|below|over|under|more than|less than|at least|at most|>|<) "
    r"(?:inr |rs\.? |₹\s*)?(\d+(?:,\d+)*(?:\.\d+)?)\s*(lakh|lakhs|lpa|k)?"
)
OPERATORS = {
    "above": ">", "over": ">", "more than": ">", ">": ">", "at least": ">=",
    "below": "<", "under": "<", "less than": "<", "<": "<", "at most": "<=",
}


class QuestionError(ValueError):
    """The question cannot safely be mapped to a supported query."""


def money(amount):
    digits = str(round(amount))
    groups = [digits[-3:]]
    rest = digits[:-3]
    while rest:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    return "INR " + ",".join(groups)


def parse(question):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 240:
        raise QuestionError("Enter a question of up to 240 characters.")
    q = question.lower().strip().rstrip("?.!").replace("’", "'").replace("-paid", " paid")
    if re.search(r"\b(delete|drop|update|insert|truncate|alter|create|replace|remove|change|set|select|pragma|attach)\b|;|--|/\*", q):
        raise QuestionError("Only read-only employee questions are supported. SQL commands are disabled.")
    q = re.sub(r"^(?:please |can you |could you )+", "", q)
    q = re.sub(r"^(?:show|give|tell|list|display|get)(?: me)? (?:the )?", "", q)
    q = re.sub(r"\b(?:the|all|our|company|currently)\b", "", q)
    q = " ".join(q.split())
    if q in {"departments", "department list", "cities", "locations"}:
        return ("departments" if "department" in q else "cities"), "", {}
    if re.fullmatch(r"(?:how many|number of|count(?: of)?) departments(?: are there)?", q):
        return "department_count", "", {}

    # Normalize common ways of asking the same question before selecting a query.
    q = re.sub(r"^(?:which employee has|who are|what is|what's|who is|who's|who has|who gets|who makes|who earns) ", "", q)
    q = re.sub(r"^(who works|who is working|working|who) (in|from|at) ", r"employees \2 ", q)
    q = re.sub(r"\b(?:are there|do we have|work|working|are)\b", "", q)
    q = re.sub(r"^(.*salary) of ([a-z]+) department$", r"\1 in \2", q)
    q = re.sub(r"^([a-z]+) team$", r"employees in \1", q)
    q = " ".join(q.split())
    q = re.sub(r"\b(?:in|for|from|at|by|per|of) (?:each |every )?department$", "by department", q)
    q = re.sub(r"^(?:department wise|department-wise) (.+)$", r"\1 by department", q)
    grouped = q.endswith(" by department")
    if grouped:
        q = q.removesuffix(" by department")
    # A single filter can refer to either a city or a department.
    where, values = "", {}
    scope = re.search(r" (?:in|from|at|for) (?:department (?:of )?)?([a-z]+)(?: department)?$", q)
    prefix_scope = re.fullmatch(r"((?:how many |count )?)(?!count |total |of )([a-z]+) (employees|staff)", q)
    if scope or prefix_scope:
        if scope:
            label = scope[1]
            q = q[:scope.start()]
        else:
            label = prefix_scope[2]
            q = prefix_scope[1] + prefix_scope[3]
        where = " WHERE (department = :area COLLATE NOCASE OR city = :area COLLATE NOCASE)"
        values["area"] = label

    if re.fullmatch(r"(?:how many (?:employees|people|staff|members)|(?:total )?(?:number of |count of |count )?(?:employees|staff)(?: count)?|employee count|headcount)", q):
        kind = "list" if q in {"employees", "staff"} and not grouped else "count"
    elif re.fullmatch(r"(?:average|avg|mean|total|sum of) (?:employee )?(?:salary|salaries|pay|payroll)", q):
        kind = "sum" if q.startswith(("sum", "total")) else "average"
    elif re.fullmatch(r"(?:highest|lowest|maximum|minimum|max|min|best|most|least)(?: paid| earning)?(?: employee| employees| earner| salary| pay| salary employee)?", q):
        kind = "min" if q.startswith(("low", "min", "least")) else "max"
    elif match := re.fullmatch(r"(top|bottom) (\d{1,3})(?: highest paid| lowest paid)? (?:employees|earners|salaries)(?: by salary)?", q):
        count = int(match[2])
        if not 1 <= count <= 100:
            raise QuestionError("Choose a number from 1 to 100.")
        kind = match[1]
        values["limit"] = count
    elif match := THRESHOLD.fullmatch(q):
        count_requested, comparison, number, unit = match.groups()
        operator = OPERATORS[comparison]
        scale = 1000 if unit == "k" else 100000 if unit else 1
        amount = float(number.replace(",", "")) * scale
        if amount > 10**12:
            raise QuestionError("Enter a smaller annual salary.")
        values["amount"] = round(amount, 2)
        where += (" AND " if where else " WHERE ") + "salary " + operator + " :amount"
        kind = "count" if count_requested else "list"
    elif not where and not grouped:
        name = re.fullmatch(r"(?:find |search for |details (?:of|for) |employee (?:details for )?|salary of |about |how much does )?([a-z]+(?: [a-z]+)?)(?:'s (?:salary|details|department|job title)| earn)?", q)
        if not name:
            raise QuestionError(UNSUPPORTED)
        if name[1] == q and not re.match(r"^(?:who is |who's |find |search for |show |tell me )", question.lower().strip()):
            # Plain names are checked against actual records in ask().
            kind = "bare_name"
        else:
            kind = "name"
        where = " WHERE name LIKE :name"
        values["name"] = "%" + name[1] + "%"
    else:
        raise QuestionError(UNSUPPORTED)

    if grouped:
        if kind not in {"count", "average", "sum", "min", "max"} or where:
            raise QuestionError(UNSUPPORTED)
        kind += "_group"
    return kind, where, values


def ask(store, question):
    kind, where, params = parse(question)
    metric = kind.removesuffix("_group")
    measures = {
        "count": ("COUNT(*)", "employees", "Employee count"),
        "average": ("ROUND(AVG(salary))", "average_salary", "Average annual salary"),
        "sum": ("SUM(salary)", "total_salary", "Total annual payroll"),
        "min": ("MIN(salary)", "lowest_salary", "Lowest annual salary"),
        "max": ("MAX(salary)", "highest_salary", "Highest annual salary"),
    }
    if kind.endswith("_group"):
        function, alias, label = measures[metric]
        sql = f"SELECT department, {function} AS {alias} FROM employees GROUP BY department ORDER BY department"
    elif kind in {"count", "sum", "average", "department_count"}:
        if kind == "department_count":
            function, alias, label = "COUNT(DISTINCT department)", "departments", "Department count"
        else:
            function, alias, label = measures[kind]
        sql = f"SELECT {function} AS {alias} FROM employees" + where
    elif kind in {"departments", "cities"}:
        column = "department" if kind == "departments" else "city"
        sql = f"SELECT DISTINCT {column} FROM employees ORDER BY {column}"
    else:
        sql = f"SELECT {FIELDS} FROM employees" + where
        if kind in {"min", "max"}:
            function = measures[kind][0]
            sql += (" AND " if where else " WHERE ") + f"salary = (SELECT {function} FROM employees{where})"
        if kind in {"top", "bottom"}:
            direction = "DESC" if kind == "top" else "ASC"
            sql += f" ORDER BY salary {direction}, name LIMIT :limit"
        else:
            sql += " ORDER BY name"

    rows = store.read(sql, params)
    if not rows and kind == "bare_name":
        raise QuestionError(UNSUPPORTED)
    if not rows or next(iter(rows[0].values())) is None:
        answer = "No matching records found."
        rows = []
    elif kind.endswith("_group"):
        answer = label + " by department"
    elif kind in {"average", "sum", "count", "department_count"}:
        value = rows[0][alias]
        answer = f"{label}: {money(value) if kind in ('average', 'sum') else value}."
    elif kind in {"departments", "cities"}:
        answer = f"{len(rows)} {kind} found."
    elif len(rows) == 1:
        person = rows[0]
        answer = (f"{person['name']} works in {person['department']} as {person['job_title']} "
                  f"and earns {money(person['salary'])} per year.")
    elif kind in {"min", "max"}:
        rank = "highest" if kind == "max" else "lowest"
        answer = f"{len(rows)} employees share the {rank} annual salary of {money(rows[0]['salary'])}."
    else:
        answer = f"Found {len(rows)} employees."
    return {"answer": answer, "rows": rows, "sql": sql, "params": params}
