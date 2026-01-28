from flask import Flask, request, session, render_template, redirect, jsonify
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date

app = Flask(__name__)
app.secret_key = "super-secret-key"

DATABASE = "database.db"

# ---------- Database Helper ----------
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# ---------- Home ----------
@app.route("/")
def home():
    return render_template("login.html")

# ---------- SIGNUP ----------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if len(password) < 8:
            return "❌ Password must be at least 8 characters long"

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, generate_password_hash(password))
            )
            conn.commit()
            conn.close()
            return redirect("/login")
        except sqlite3.IntegrityError:
            conn.close()
            return "❌ Username already exists"

    return render_template("signup.html")

# ---------- LOGIN ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, password FROM users WHERE username = ?",
            (username,)
        )
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            return redirect("/habits")
        else:
            return "❌ Invalid username or password"

    return render_template("login.html")

# ---------- ADD HABIT ----------
@app.route("/add-habit", methods=["GET", "POST"])
def add_habit():
    user_id = session.get("user_id")
    if not user_id:
        return redirect("/login")

    if request.method == "POST":
        habit_name = request.form["habit"]
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO habits (user_id, name) VALUES (?, ?)",
            (user_id, habit_name)
        )
        conn.commit()
        conn.close()
        return redirect("/habits")

    return render_template("add_habit.html")

# ---------- VIEW HABITS ----------
@app.route("/habits")
def view_habits():
    user_id = session.get("user_id")
    if not user_id:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    # Fetch habits with latest status
    cursor.execute("""
        SELECT h.id, h.name,
            (SELECT status FROM habit_logs hl
             WHERE hl.habit_id = h.id
             ORDER BY hl.date DESC LIMIT 1) as last_status
        FROM habits h
        WHERE h.user_id = ?
    """, (user_id,))
    habits = cursor.fetchall()
    conn.close()

    return render_template("habits.html", habits=habits)

# ---------- LOG HABIT (checkbox toggle) ----------
@app.route("/log-habit/<int:habit_id>/<status>")
def log_habit(habit_id, status):
    user_id = session.get("user_id")
    if not user_id:
        return jsonify(success=False), 401

    today = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()

    # Ensure habit belongs to user
    cursor.execute(
        "SELECT id FROM habits WHERE id = ? AND user_id = ?",
        (habit_id, user_id)
    )
    habit = cursor.fetchone()
    if not habit:
        conn.close()
        return jsonify(success=False), 400

    # Insert or update log
    cursor.execute(
        "SELECT id FROM habit_logs WHERE habit_id = ? AND date = ?",
        (habit_id, today)
    )
    existing_log = cursor.fetchone()
    if existing_log:
        cursor.execute(
            "UPDATE habit_logs SET status = ? WHERE id = ?",
            (status, existing_log["id"])
        )
    else:
        cursor.execute(
            "INSERT INTO habit_logs (habit_id, date, status) VALUES (?, ?, ?)",
            (habit_id, today, status)
        )

    conn.commit()
    conn.close()
    return jsonify(success=True)

# ---------- EDIT HABIT ----------
@app.route("/edit-habit/<int:habit_id>", methods=["POST"])
def edit_habit(habit_id):
    user_id = session.get("user_id")
    if not user_id:
        return jsonify(success=False), 401

    new_name = request.json.get("name")
    if not new_name:
        return jsonify(success=False), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE habits SET name = ? WHERE id = ? AND user_id = ?",
        (new_name, habit_id, user_id)
    )
    conn.commit()
    conn.close()
    return jsonify(success=True, name=new_name)

# ---------- DELETE HABIT ----------
@app.route("/delete-habit/<int:habit_id>", methods=["POST"])
def delete_habit(habit_id):
    user_id = session.get("user_id")
    if not user_id:
        return jsonify(success=False), 401

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM habits WHERE id = ? AND user_id = ?",
        (habit_id, user_id)
    )
    conn.commit()
    conn.close()
    return jsonify(success=True)

# ---------- VIEW HISTORY ----------
@app.route("/history")
def habit_history():
    user_id = session.get("user_id")
    if not user_id:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT habits.name, habit_logs.date, habit_logs.status
        FROM habit_logs
        JOIN habits ON habit_logs.habit_id = habits.id
        WHERE habits.user_id = ?
        ORDER BY habit_logs.date DESC
    """, (user_id,))
    logs = cursor.fetchall()
    conn.close()
    return render_template("history.html", logs=logs)

# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ---------- RUN APP ----------
if __name__ == "__main__":
    app.run(debug=True)
