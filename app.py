from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3
from functools import wraps

app = Flask(__name__)
app.secret_key = "secret123"

# ---------------- DATABASE ----------------
def get_db():
    return sqlite3.connect("database.db")

def init_db():
    db = get_db()
    cur = db.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT,
        role TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_name TEXT,
        date TEXT,
        status TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        description TEXT,
        due_date TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS materials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        description TEXT
    )
    """)

    # Default users
    cur.execute("SELECT * FROM users")
    if not cur.fetchall():
        cur.execute("INSERT INTO users VALUES (NULL,'teacher','teacher123','teacher')")
        cur.execute("INSERT INTO users VALUES (NULL,'student','student123','student')")

    db.commit()
    db.close()

# ---------------- LOGIN REQUIRED ----------------
def login_required(role):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if "user" not in session or session["role"] != role:
                return redirect("/")
            return f(*args, **kwargs)
        return wrapped
    return decorator

# ---------------- ROUTES ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]
        selected_role = request.form.get("role")

        db = get_db()
        cur = db.cursor()
        cur.execute("SELECT * FROM users WHERE username=? AND password=? AND role=?", (u, p, selected_role))
        user = cur.fetchone()
        db.close()

        if user:
            session["user"] = user[1]
            session["role"] = user[3]
            if user[3] == "teacher":
                return redirect("/teacher")
            else:
                return redirect("/student")
        else:
            error = "Invalid username, password, or role"
            return render_template("login.html", error=error)

    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]
        confirm_p = request.form["confirm_password"]
        selected_role = request.form.get("role")

        # Validation
        if not u or not p or not selected_role:
            error = "All fields are required"
            return render_template("signup.html", error=error)

        if p != confirm_p:
            error = "Passwords do not match"
            return render_template("signup.html", error=error)

        if len(p) < 6:
            error = "Password must be at least 6 characters long"
            return render_template("signup.html", error=error)

        db = get_db()
        cur = db.cursor()

        # Check if username already exists
        cur.execute("SELECT * FROM users WHERE username=?", (u,))
        if cur.fetchone():
            db.close()
            error = "Username already exists. Please choose another."
            return render_template("signup.html", error=error)

        # Create new user
        try:
            cur.execute("INSERT INTO users VALUES (NULL,?,?,?)", (u, p, selected_role))
            db.commit()
            db.close()
            success = "Account created successfully! Please log in."
            return render_template("signup.html", success=success)
        except Exception as e:
            db.close()
            error = "An error occurred. Please try again."
            return render_template("signup.html", error=error)

    return render_template("signup.html")

@app.route("/teacher")
@login_required("teacher")
def teacher_dashboard():
    return render_template("teacher_dashboard.html")

@app.route("/student")
@login_required("student")
def student_dashboard():
    return render_template("student_dashboard.html")

# ---------------- ATTENDANCE ----------------
@app.route("/attendance", methods=["GET", "POST"])
@login_required("teacher")
def attendance():
    if request.method == "POST":
        name = request.form["name"]
        date = request.form["date"]
        status = request.form["status"]

        db = get_db()
        cur = db.cursor()
        cur.execute("INSERT INTO attendance VALUES (NULL,?,?,?)", (name, date, status))
        db.commit()
        db.close()

    return render_template("attendance.html")

@app.route("/view_attendance")
@login_required("student")
def view_attendance():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM attendance")
    data = cur.fetchall()
    return render_template("attendance.html", data=data, view=True)

# ---------------- ASSIGNMENTS ----------------
@app.route("/assignments", methods=["GET", "POST"])
@login_required("teacher")
def assignments():
    if request.method == "POST":
        title = request.form["title"]
        desc = request.form["description"]
        due = request.form["due"]

        db = get_db()
        cur = db.cursor()
        cur.execute("INSERT INTO assignments VALUES (NULL,?,?,?)", (title, desc, due))
        db.commit()
        db.close()

    return render_template("assignments.html")

@app.route("/view_assignments")
@login_required("student")
def view_assignments():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM assignments")
    data = cur.fetchall()
    return render_template("assignments.html", data=data, view=True)

# ---------------- MATERIALS ----------------
@app.route("/materials", methods=["GET", "POST"])
@login_required("teacher")
def materials():
    if request.method == "POST":
        title = request.form["title"]
        desc = request.form["description"]

        db = get_db()
        cur = db.cursor()
        cur.execute("INSERT INTO materials VALUES (NULL,?,?)", (title, desc))
        db.commit()
        db.close()

    return render_template("materials.html")

@app.route("/view_materials")
@login_required("student")
def view_materials():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM materials")
    data = cur.fetchall()
    return render_template("materials.html", data=data, view=True)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
