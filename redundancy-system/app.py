from flask import Flask, render_template, request, redirect, url_for, g, flash
import sqlite3
import os

BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE_DIR, "database.db")

def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_number TEXT NOT NULL UNIQUE,
            department TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = "dev-secret-key"

# Ensure database folder and file exist and initialize DB schema
os.makedirs(BASE_DIR, exist_ok=True)
with app.app_context():
    init_db()


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


@app.route("/")
def index():
    db = get_db()
    cur = db.execute("SELECT id, name, roll_number, department FROM students ORDER BY id DESC")
    students = cur.fetchall()
    return render_template("index.html", students=students)


@app.route("/add", methods=["POST"])
def add_student():
    name = request.form.get("name", "").strip()
    roll = request.form.get("roll", "").strip()
    dept = request.form.get("department", "").strip()

    # Server-side validation
    if not name or not roll or not dept:
        flash("All fields are required.", "error")
        return redirect(url_for("index"))

    # Check existing roll number
    db = get_db()
    cur = db.execute("SELECT 1 FROM students WHERE roll_number = ?", (roll,))
    exists = cur.fetchone()
    if exists:
        flash("Duplicate data found – Entry rejected.", "error")
        return redirect(url_for("index"))

    # Insert unique record
    try:
        db.execute(
            "INSERT INTO students (name, roll_number, department) VALUES (?, ?, ?)",
            (name, roll, dept),
        )
        db.commit()
        flash("Student record added successfully.", "success")
    except sqlite3.IntegrityError:
        flash("Duplicate data found – Entry rejected.", "error")

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
