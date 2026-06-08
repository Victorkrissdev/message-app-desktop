from flask import Flask, render_template, request, redirect, url_for
from datetime import date
import sqlite3

app = Flask(__name__)

DB_NAME = "messages.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT,
            name TEXT,
            email TEXT,
            phone TEXT,
            category TEXT,
            urgency TEXT,
            message TEXT NOT NULL,
            permission TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            priority TEXT DEFAULT 'medium',
            due_date TEXT,
            completed INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_db()

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/submit", methods=["POST"])
def submit():
    req_type = request.form.get("type")
    name = request.form.get("name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    category = request.form.get("category")
    urgency = request.form.get("urgency")
    message = request.form.get("message")
    permission = request.form.get("permission")

    # ✅ Limit message length to 300 characters (backend protection)
    if message and len(message) > 100:
        message = message[:100]  # Trim extra characters safely

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        INSERT INTO messages (type, name, email, phone, category, urgency, message, permission)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (req_type, name, email, phone, category, urgency, message, permission))
    
    conn.commit()
    conn.close()

    return redirect("/admin")

@app.route("/admin", methods=["GET"])
def admin():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        SELECT id, type, name, email, phone, category, urgency, message, permission, created_at
        FROM messages ORDER BY created_at DESC
    """)
    messages = c.fetchall()
    conn.close()

    return render_template("admin.html", messages=messages)

@app.route("/todos")
def todos():
    filter_status = request.args.get("filter", "all")
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    if filter_status == "active":
        c.execute("SELECT * FROM todos WHERE completed = 0 ORDER BY created_at DESC")
    elif filter_status == "completed":
        c.execute("SELECT * FROM todos WHERE completed = 1 ORDER BY created_at DESC")
    else:
        c.execute("SELECT * FROM todos ORDER BY completed ASC, created_at DESC")
    todos = c.fetchall()
    c.execute("SELECT COUNT(*) FROM todos WHERE completed = 0")
    active_count = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM todos")
    total_count = c.fetchone()[0]
    conn.close()
    return render_template("todos.html", todos=todos, filter_status=filter_status,
                           active_count=active_count, total_count=total_count,
                           now=date.today().isoformat())

@app.route("/todos/add", methods=["POST"])
def add_todo():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    priority = request.form.get("priority", "medium")
    due_date = request.form.get("due_date", "").strip() or None
    if title:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO todos (title, description, priority, due_date) VALUES (?, ?, ?, ?)",
                  (title, description, priority, due_date))
        conn.commit()
        conn.close()
    return redirect(url_for("todos"))

@app.route("/todos/toggle/<int:todo_id>", methods=["POST"])
def toggle_todo(todo_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE todos SET completed = CASE WHEN completed = 0 THEN 1 ELSE 0 END WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("todos", filter=request.form.get("filter", "all")))

@app.route("/todos/delete/<int:todo_id>", methods=["POST"])
def delete_todo(todo_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("todos", filter=request.form.get("filter", "all")))

@app.route("/todos/edit/<int:todo_id>", methods=["POST"])
def edit_todo(todo_id):
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    priority = request.form.get("priority", "medium")
    due_date = request.form.get("due_date", "").strip() or None
    if title:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("UPDATE todos SET title = ?, description = ?, priority = ?, due_date = ? WHERE id = ?",
                  (title, description, priority, due_date, todo_id))
        conn.commit()
        conn.close()
    return redirect(url_for("todos", filter=request.form.get("filter", "all")))

@app.route("/todos/clear_completed", methods=["POST"])
def clear_completed():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM todos WHERE completed = 1")
    conn.commit()
    conn.close()
    return redirect(url_for("todos"))

if __name__ == "__main__":
    app.run(debug=True, port=5001)
