from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os

# Show DB path (debug)
print(os.path.abspath("database.db"))

app = Flask(__name__)
app.secret_key = "mysecret"

# ================= DATABASE CONNECTION =================
def get_database():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row  # allows dict-like access
    return conn


# ================= AUTH (LOGIN) =================
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_database()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cur.fetchone()
        conn.close()

        # Validate user
        if user and check_password_hash(user["password"], password):
            session["user"] = user["name"]
            session["role"] = user["role"]

            # Redirect based on role
            if user["role"] == "admin":
                return redirect(url_for("admin"))
            return redirect(url_for("dashboard"))

        return "Invalid Email or Password ❌"

    return render_template("login.html")


# ================= REGISTER =================
@app.route("/registration", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        # Assign role
        role = "admin" if email == "chaitanya@gmail.com" else "student"

        conn = get_database()
        cur = conn.cursor()

        # Check duplicate email
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        if cur.fetchone():
            return "Email already exists!"

        # Insert user
        cur.execute("""
            INSERT INTO users (name, email, password, role)
            VALUES (?, ?, ?, ?)
        """, (name, email, password, role))

        conn.commit()
        conn.close()

        return redirect(url_for("login"))

    return render_template("registration.html")


# ================= DASHBOARD =================
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_database()
    cur = conn.cursor()

    # Get user details
    cur.execute("SELECT * FROM users WHERE name=?", (session["user"],))
    user = cur.fetchone()

    # Total aptitude questions
    cur.execute("SELECT COUNT(*) FROM questions")
    total = cur.fetchone()[0]

    # Total correct answers (SUM of scores)
    cur.execute("SELECT SUM(score) FROM results WHERE user=?", (session["user"],))
    solved = cur.fetchone()[0] or 0

    # Fix negative issue
    pending = max(total - solved, 0)

    # Fix >100% issue
    readiness = int((solved / total) * 100) if total > 0 else 0
    if readiness > 100:
        readiness = 100

    conn.close()

    return render_template(
        "dashboard.html",
        name=session["user"],
        email=user["email"],
        total=total,
        solved=solved,
        pending=pending,
        readiness=readiness
    )

# @app.route("/history")
# def history():
#     if "user" not in session:
#         return redirect(url_for("login"))

#     conn = get_database()
#     cur = conn.cursor()

#     cur.execute("""
#         SELECT score, total, percentage 
#         FROM results 
#         WHERE user=? 
#         ORDER BY id DESC
#     """, (session["user"],))

#     data = cur.fetchall()
#     conn.close()

#     return render_template("history.html", data=data)


# ================= APTITUDE =================
@app.route("/aptitude")
def aptitude():
    conn = get_database()
    cur = conn.cursor()

    cur.execute("SELECT * FROM questions")
    questions = cur.fetchall()

    conn.close()
    return render_template("apptitude.html", questions=questions)


# ================= EDIT PROFILE =================
@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_database()
    cur = conn.cursor()

    if request.method == "POST":
        name = request.form["name"]
        password = request.form["password"]

        # Update with password
        if password:
            password = generate_password_hash(password)
            cur.execute(
                "UPDATE users SET name=?, password=? WHERE name=?",
                (name, password, session["user"])
            )
        else:
            cur.execute(
                "UPDATE users SET name=? WHERE name=?",
                (name, session["user"])
            )

        conn.commit()
        session["user"] = name  # update session
        conn.close()

        return redirect(url_for("profile"))

    # GET request
    cur.execute("SELECT * FROM users WHERE name=?", (session["user"],))
    user = cur.fetchone()
    conn.close()

    return render_template("edit_profile.html", user=user)


# ================= SUBMIT TEST =================
@app.route("/submit_test", methods=["POST"])
def submit_test():
    conn = get_database()
    cur = conn.cursor()

    cur.execute("SELECT * FROM questions")
    questions = cur.fetchall()

    score = 0

    # Calculate score
    for q in questions:
        if request.form.get(f"q{q['id']}") == q["answer"]:
            score += 1

    total = len(questions)
    percentage = round((score / total) * 100, 2) if total > 0 else 0

    # Save result
    cur.execute("""
        INSERT INTO results (user, score, total, percentage)
        VALUES (?, ?, ?, ?)
    """, (session["user"], score, total, percentage))

    conn.commit()
    conn.close()

    return render_template("result.html", score=score, total=total, percentage=percentage)


# ================= ADMIN PANEL =================
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if "role" not in session or session["role"] != "admin":
        return "Access Denied ❌"

    conn = get_database()
    cur = conn.cursor()

    if request.method == "POST":
        form_type = request.form.get("type")

        # APTITUDE
        if form_type == "aptitude":
            cur.execute("""
                INSERT INTO questions (question, option1, option2, option3, option4, answer)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                request.form["question"],
                request.form["option1"],
                request.form["option2"],
                request.form["option3"],
                request.form["option4"],
                request.form["answer"]
            ))

        # CODING
        elif form_type == "coding":
            cur.execute("""
                INSERT INTO coding_questions (title, link, difficulty)
                VALUES (?, ?, ?)
            """, (
                request.form["title"],
                request.form["link"],
                request.form["difficulty"]
            ))

        conn.commit()

    # Fetch data
    cur.execute("SELECT * FROM questions")
    aptitude = cur.fetchall()

    cur.execute("SELECT * FROM coding_questions")
    coding = cur.fetchall()

    conn.close()

    return render_template("admin.html", aptitude=aptitude, coding=coding)


# ================= DELETE =================
@app.route("/delete_aptitude/<int:id>")
def delete_aptitude(id):
    conn = get_database()
    cur = conn.cursor()

    cur.execute("DELETE FROM questions WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect(url_for("admin"))


@app.route("/delete_coding/<int:id>")
def delete_coding(id):
    conn = get_database()
    cur = conn.cursor()

    cur.execute("DELETE FROM coding_questions WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect(url_for("admin"))


# ================= CODING PAGE =================
@app.route("/coding")
def coding():
    conn = get_database()
    cur = conn.cursor()

    cur.execute("SELECT * FROM coding_questions")
    questions = cur.fetchall()

    conn.close()
    return render_template("coding.html", questions=questions)


# ================= PROGRESS =================
@app.route("/progress")
def progress():
    conn = get_database()
    cur = conn.cursor()

    cur.execute("SELECT * FROM results WHERE user=?", (session["user"],))
    data = cur.fetchall()

    conn.close()
    return render_template("progress.html", data=data)


# ================= PROFILE =================
@app.route("/profile")
def profile():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_database()
    cur = conn.cursor()

    cur.execute("SELECT * FROM users WHERE name=?", (session["user"],))
    user = cur.fetchone()

    conn.close()
    return render_template("profile.html", user=user)


# ================= EXTRA =================
@app.route("/resume")
def resume():
    return "<h2>Resume Builder Coming Soon 📄</h2>"


@app.route("/history")
def history():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_database()
    cur = conn.cursor()

    cur.execute("""
        SELECT score, total, percentage 
        FROM results 
        WHERE user=? 
        ORDER BY id DESC
    """, (session["user"],))

    data = cur.fetchall()
    conn.close()

    return render_template("history.html", data=data)


# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ================= CREATE TABLE =================
def create_tables():
    conn = get_database()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS coding_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        link TEXT,
        difficulty TEXT
    )
    """)

    conn.commit()
    conn.close()

create_tables()

@app.route("/start_practice")
def start_practice():
    return render_template("start_practice.html")


# ================= RUN APP =================
if __name__ == "__main__":
    app.run()