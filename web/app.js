"use strict";
const el = id => document.getElementById(id);
const salary = new Intl.NumberFormat("en-IN", { style:"currency", currency:"INR", maximumFractionDigits:0 });
const labels = {
  name:"Employee", department:"Department", job_title:"Job title", city:"Location",
  salary:"Annual salary", employees:"Employees", departments:"Departments",
  average_salary:"Average salary", total_salary:"Total salary", highest_salary:"Highest salary", lowest_salary:"Lowest salary"
};
let employees = [], examples = [], page = 1, order = "name", direction = 1;
const pageSize = 8;
const colors = ["IT","HR","Finance","Sales","Marketing"];

function element(tag, text, className) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (className) item.className = className;
  return item;
}

function table(rows, sortable = false) {
  if (!rows.length) return element("p", "No employees match these filters.", "empty");
  const keys = Object.keys(rows[0]).filter(k => k !== "id");
  const grid = element("table");
  const header = grid.createTHead().insertRow();
  for (const key of keys) {
    const th = element("th");
    if (typeof rows[0][key] === "number") th.className = "numeric";
    if (sortable) {
      const button = element("button", labels[key]);
      const active = order === key;
      if (active) th.setAttribute("aria-sort", direction === 1 ? "ascending" : "descending");
      button.append(element("span", active ? (direction === 1 ? "↑" : "↓") : "↕"));
      button.onclick = () => {
        direction = active ? -direction : key === "salary" ? -1 : 1;
        order = key;
        resetPage();
      };
      th.append(button);
    } else th.textContent = labels[key];
    header.append(th);
  }
  const body = grid.createTBody();
  for (const row of rows) {
    const tr = body.insertRow();
    for (const key of keys) {
      const cell = tr.insertCell();
      const value = row[key];
      if (key === "name") {
        const person = element("div", undefined, "person");
        const initials = value.split(" ").map(s => s[0]).join("").slice(0,2);
        const avatar = element("span", initials, "avatar c" + ((row.id - 1) % 5));
        avatar.setAttribute("aria-hidden", "true");
        person.append(avatar, value);
        cell.append(person);
      } else if (key === "department") {
        cell.append(element("span", value, "badge c" + colors.indexOf(value)));
      } else {
        if (typeof value === "number") cell.className = "numeric";
        cell.textContent = key.includes("salary") ? salary.format(value) : value;
      }
    }
  }
  return grid;
}

function render() {
  const search = el("searchBox").value.trim().toLowerCase();
  const dept = el("department").value;
  const rows = employees.filter(row => (!dept || row.department === dept)
    && [row.name,row.city,row.job_title,row.department].some(value => value.toLowerCase().includes(search)));
  rows.sort((a,b) => direction * (order === "salary" ? a.salary - b.salary : a[order].localeCompare(b[order])));
  const start = (page - 1) * pageSize;
  const pages = Math.max(1, Math.ceil(rows.length / pageSize));
  el("count").textContent = rows.length;
  el("directory").replaceChildren(table(rows.slice(start,start+pageSize),true));
  el("range").textContent = rows.length ? (start+1) + "–" + Math.min(rows.length,start+pageSize) + " of " + rows.length + " employees" : "No results";
  el("page").textContent = page + " of " + pages;
  el("prev").disabled = page <= 1;
  el("next").disabled = page >= pages;
}
function resetPage() { page = 1; render(); }

async function request(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

function display(answer, error = false) {
  el("result").hidden = false;
  el("result").classList.toggle("error", error);
  el("answer").textContent = answer;
  el("matches").replaceChildren();
  el("details").hidden = error;
  el("details").open = false;
}

let lastQuery = 0;
async function run(question) {
  const id = ++lastQuery;
  el("submit").disabled = true;
  try {
    const data = await request("/api/ask", {
      method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({question})
    });
    if (id !== lastQuery) return;
    display(data.answer);
    if (data.rows.length && (data.rows.length > 1 || Object.keys(data.rows[0]).length > 1))
      el("matches").append(table(data.rows));
    el("sql").textContent = data.sql + "\n\nParameters: " + JSON.stringify(data.params);
  } catch (error) {
    if (id === lastQuery) display(error.message, true);
  } finally {
    if (id === lastQuery) el("submit").disabled = false;
  }
}

function fillQuestion(question) {
  // Ignore any pending response for the previous question.
  lastQuery++;
  el("submit").disabled = false;
  el("result").hidden = true;
  el("question").value = question;
  el("question").focus();
}

el("ask").onsubmit = event => { event.preventDefault(); run(el("question").value); };
el("clear").onclick = () => fillQuestion("");
el("helpButton").onclick = () => el("guide").showModal();
el("dismiss").onclick = () => el("guide").close();
el("prev").onclick = () => { page--; render(); };
el("next").onclick = () => { page++; render(); };
el("department").onchange = resetPage;
el("searchBox").oninput = resetPage;

async function init() {
  try {
    const data = await request("/api/employees");
    employees = data.employees;
    examples = data.examples;
    el("status").textContent = "Database connected";
    el("status").className = "online";
    for (const dept of [...new Set(employees.map(e => e.department))].sort())
      el("department").add(new Option(dept,dept));
    for (const button of document.querySelectorAll("[data-example]"))
      button.onclick = () => fillQuestion(examples[button.dataset.example]);
    for (const question of examples) {
      const button = element("button", question);
      button.onclick = () => { el("guide").close(); fillQuestion(question); };
      el("examples").append(button);
    }
    render();
  } catch (error) {
    el("status").textContent = "Unavailable";
    display(error.message, true);
  }
}
init();
