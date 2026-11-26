from flask import Flask, render_template_string, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "campusguard-secret-key"

DATABASE = "campusguard.db"


# ============================================================
# DATABASE
# ============================================================

def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    db = get_db()

    # ---------------- USERS ----------------
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT,
            admission_no TEXT,
            dob TEXT
        )
    """)

    # Upgrade old database
    columns = [
        row[1]
        for row in db.execute("PRAGMA table_info(users)").fetchall()
    ]

    if "admission_no" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN admission_no TEXT")

    if "dob" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN dob TEXT")

    # ---------------- EMERGENCIES ----------------
    db.execute("""
        CREATE TABLE IF NOT EXISTS emergencies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            emergency_type TEXT,
            location TEXT,
            description TEXT,
            reported_by TEXT,
            status TEXT,
            created_at TEXT
        )
    """)

    # ---------------- LOST & FOUND ----------------
    db.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            status TEXT,
            item_name TEXT,
            category TEXT,
            location TEXT,
            item_date TEXT,
            description TEXT,
            reported_by TEXT,
            created_at TEXT
        )
    """)

    # Remove old demo student
    db.execute(
        "DELETE FROM users WHERE username = 'student'"
    )

    # ------------------------------------------------------------
    # FIXED DEMO ACCOUNTS
    # ------------------------------------------------------------
    # These accounts are always synchronized on startup so an old
    # campusguard.db cannot keep stale usernames/passwords.

    fixed_accounts = [
        # Main Admin account
        (
            "Campus Administrator",
            "administrator",
            "administrator123",
            "admin",
            "ADMIN",
            ""
        ),

        # Full-access Administrator accounts
        (
            "Nayan Roy",
            "Nayan123",
            "NayanRoy",
            "administrator",
            "ADMIN1",
            ""
        ),
        (
            "Soham Ghosh",
            "Soham321",
            "SohamGhosh",
            "administrator",
            "ADMIN2",
            ""
        )
    ]

    for account in fixed_accounts:
        db.execute("""
            INSERT INTO users
            (name, username, password, role, admission_no, dob)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET
                name = excluded.name,
                password = excluded.password,
                role = excluded.role,
                admission_no = excluded.admission_no,
                dob = excluded.dob
        """, account)

    db.commit()
    db.close()


# ============================================================
# STYLE
# ============================================================

STYLE = """

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f4f7fb;
    color: #14213d;
}

/* SIDEBAR */

.sidebar {
    position: fixed;
    left: 0;
    top: 0;
    bottom: 0;
    width: 240px;
    background: #06306f;
    color: white;
    padding: 25px 15px;
    overflow-y: auto;
}

.logo {
    font-size: 23px;
    font-weight: bold;
    padding: 10px;
    margin-bottom: 30px;
}

.sidebar a {
    display: block;
    text-decoration: none;
    color: white;
    padding: 14px;
    border-radius: 8px;
    margin-bottom: 7px;
}

.sidebar a:hover {
    background: #0d61d8;
}

/* MAIN */

.main {
    margin-left: 240px;
}

.topbar {
    background: white;
    padding: 20px 30px;
    border-bottom: 1px solid #ddd;
    display: flex;
    justify-content: space-between;
    gap: 15px;
}

.content {
    padding: 30px;
}

h1 {
    margin-top: 0;
}

/* CARDS */

.cards {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 15px;
    margin: 25px 0;
}

.card {
    background: white;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #e0e5ed;
}

.card h3 {
    margin: 0;
    color: #65748b;
    font-size: 14px;
}

.card strong {
    display: block;
    font-size: 32px;
    margin-top: 10px;
}

.red {
    border-left: 5px solid #e53935;
}

.green {
    border-left: 5px solid #2eaf68;
}

.orange {
    border-left: 5px solid #f39c12;
}

.blue {
    border-left: 5px solid #2474d8;
}

/* PANELS */

.panel {
    background: white;
    padding: 22px;
    border-radius: 12px;
    border: 1px solid #e0e5ed;
    margin-bottom: 20px;
}

.item {
    padding: 15px;
    border: 1px solid #e5e9ef;
    border-radius: 8px;
    margin-top: 10px;
}

/* BADGES */

.badge {
    padding: 5px 9px;
    border-radius: 5px;
    font-size: 11px;
    font-weight: bold;
    display: inline-block;
    margin-left: 5px;
}

.active {
    background: #ffe0e0;
    color: #c62828;
}

.inprogress {
    background: #fff0d5;
    color: #a75b00;
}

.resolved {
    background: #ddf6e8;
    color: #08743c;
}

.rejected {
    background: #eeeeee;
    color: #555;
}

.lost {
    color: #a75b00;
    background: #fff0d5;
}

.found {
    color: #08743c;
    background: #ddf6e8;
}

/* BUTTONS */

button,
.btn {
    border: none;
    background: #0c5bd7;
    color: white;
    padding: 11px 17px;
    border-radius: 7px;
    cursor: pointer;
    text-decoration: none;
    display: inline-block;
    font-weight: bold;
}

button:hover,
.btn:hover {
    opacity: 0.9;
}

.danger-btn {
    background: #d92323;
}

.warning-btn {
    background: #f39c12;
}

.success-btn {
    background: #159447;
}

.gray-btn {
    background: #666;
}

/* FORMS */

input,
select,
textarea {
    width: 100%;
    padding: 12px;
    margin: 7px 0 17px;
    border: 1px solid #ccd5e2;
    border-radius: 7px;
    font-size: 14px;
}

label {
    font-weight: bold;
    font-size: 13px;
}

.form-box {
    max-width: 700px;
    background: white;
    padding: 25px;
    border-radius: 12px;
}

/* TABLE */

.table-wrap {
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
    min-width: 700px;
}

th,
td {
    padding: 12px;
    border-bottom: 1px solid #e4e8ef;
    text-align: left;
}

th {
    background: #f1f5fa;
}

/* ALERT */

.alert {
    padding: 12px;
    background: #e4f8ed;
    color: #08743c;
    border-radius: 7px;
    margin-bottom: 15px;
}

/* ACTION GROUP */

.actions {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
    margin-top: 12px;
}

.actions form {
    display: inline;
}

/* LOGIN */

.login-page {
    min-height: 100vh;
    display: flex;
    justify-content: center;
    align-items: center;
    background: #06306f;
}

.login-box {
    background: white;
    width: 400px;
    padding: 35px;
    border-radius: 15px;
}

.login-box h1 {
    text-align: center;
}

.login-box button {
    width: 100%;
}

/* MOBILE */

@media(max-width: 900px) {

    .sidebar {
        position: static;
        width: 100%;
        min-height: auto;
    }

    .main {
        margin-left: 0;
    }

    .cards {
        grid-template-columns: 1fr 1fr;
    }

    .topbar {
        flex-direction: column;
    }
}

@media(max-width: 600px) {

    .content {
        padding: 18px;
    }

    .cards {
        grid-template-columns: 1fr;
    }
}

"""


# ============================================================
# LOGIN PAGE
# ============================================================

LOGIN_PAGE = """

<!DOCTYPE html>

<html>

<head>

<meta charset="UTF-8">

<meta name="viewport"
content="width=device-width, initial-scale=1.0">

<title>CampusGuard Secure Login</title>

<style>

* {
    box-sizing: border-box;
}

html,
body {
    height: 100%;
    overflow: hidden;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #03133f;
    color: #10254b;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
}

body:before,
body:after {
    content: "";
    position: absolute;
    border: 1px solid rgba(50,150,255,.35);
    border-radius: 50%;
    width: 300px;
    height: 300px;
    top: 50%;
    transform: translateY(-50%);
}

body:before {
    left: -150px;
}

body:after {
    right: -150px;
}

.bg-grid {
    position: absolute;
    inset: 0;

    background:
        radial-gradient(
            circle at 50% 20%,
            rgba(0,130,255,.18),
            transparent 35%
        ),
        linear-gradient(
            120deg,
            rgba(0,90,220,.08),
            transparent 40%,
            rgba(0,90,220,.08)
        );
}

.login-box {
    position: relative;
    z-index: 2;

    width: min(560px, 92vw);

    max-height: 94vh;

    background: rgba(255,255,255,.98);

    border: 1px solid rgba(110,180,255,.65);

    border-radius: 24px;

    padding: 28px 44px 24px;

    box-shadow:
        0 20px 70px rgba(0,0,0,.4),
        0 0 35px rgba(0,130,255,.25);
}

.logo-icon {
    text-align: center;
    font-size: 58px;
    line-height: 1;
    margin-bottom: 5px;
}

.login-box h1 {
    text-align: center;
    color: #0c224b;
    font-size: 42px;
    margin: 4px 0 5px;
    font-weight: 800;
}

.subtitle {
    text-align: center;
    color: #657898;
    font-size: 18px;
    margin-bottom: 22px;
}

.divider {
    display: flex;
    align-items: center;
    gap: 18px;
    margin: 0 0 20px;
}

.divider span {
    height: 1px;
    background: linear-gradient(
        90deg,
        transparent,
        #66b5ff,
        transparent
    );
    flex: 1;
}

.divider b {
    color: #1688ed;
    font-size: 18px;
}

/* LOGIN ROLE OPTIONS */
.role-options {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin: 0 0 20px;
}

.role-option {
    height: 42px;
    border: 1px solid #cbd8ec;
    border-radius: 10px;
    background: #f8faff;
    color: #31507a;
    font-size: 14px;
    font-weight: 700;
    cursor: pointer;
}

.role-option.active {
    color: white;
    border-color: #2577ff;
    background: linear-gradient(90deg, #0868ff, #6332f4);
}

.role-option:hover {
    border-color: #2577ff;
}

label {
    display: block;
    font-weight: 700;
    margin: 0 0 7px;
    color: #11274d;
    font-size: 16px;
}

.field {
    position: relative;
    margin-bottom: 15px;
}

.field input {
    width: 100%;
    height: 54px;

    padding: 0 52px 0 48px;

    border: 1px solid #cbd8ec;

    border-radius: 12px;

    font-size: 16px;

    color: #17325e;

    background: #fff;

    box-shadow:
        inset 0 1px 2px rgba(0,0,0,.03);
}

.field input:focus {
    outline: none;

    border-color: #2577ff;

    box-shadow:
        0 0 0 3px rgba(37,119,255,.12);
}

.icon {
    position: absolute;
    left: 16px;
    top: 15px;
    font-size: 21px;
}

.eye {
    position: absolute;

    right: 10px;
    top: 7px;

    width: 40px;
    height: 40px;

    border: 1px solid #d3deed;

    border-radius: 10px;

    background: white;

    cursor: pointer;

    font-size: 18px;

    color: #123b73;
}

.eye:hover {
    background: #f1f6ff;
}

.forgot {
    text-align: right;
    margin: 0 0 18px;
}

.forgot a {
    color: #0b61df;
    text-decoration: none;
    font-weight: 700;
}

.forgot a:hover {
    text-decoration: underline;
}

button.login-btn {
    width: 100%;

    height: 56px;

    border: 0;

    border-radius: 12px;

    background:
        linear-gradient(
            90deg,
            #0868ff,
            #6332f4
        );

    color: white;

    font-size: 21px;

    font-weight: 800;

    cursor: pointer;

    box-shadow:
        0 10px 25px rgba(50,75,220,.28);
}

button.login-btn:hover {
    filter: brightness(1.05);
    transform: translateY(-1px);
}

.error {
    background: #fff0f0;
    color: #c62828;
    border: 1px solid #ffd1d1;
    padding: 9px;
    border-radius: 9px;
    margin-bottom: 14px;
    text-align: center;
    font-size: 14px;
}

.secure {
    text-align: center;
    color: #64789b;
    margin-top: 15px;
    font-size: 14px;
}

.secure:before {
    content: "🛡️";
    margin-right: 7px;
}

.footer {
    text-align: center;
    color: #7d8da9;
    font-size: 13px;
    margin-top: 10px;
}

@media(max-height:760px) {

    .login-box {
        padding: 18px 36px 15px;
    }

    .logo-icon {
        font-size: 42px;
    }

    .login-box h1 {
        font-size: 34px;
    }

    .subtitle {
        font-size: 15px;
        margin-bottom: 12px;
    }

    .divider {
        margin-bottom: 12px;
    }

    .field {
        margin-bottom: 10px;
    }

    .field input {
        height: 48px;
    }

    .eye {
        top: 4px;
    }

    .login-btn {
        height: 50px !important;
    }

    .secure {
        margin-top: 9px;
    }
}

@media(max-width:600px) {

    .login-box {
        padding: 24px 22px;
    }

    .login-box h1 {
        font-size: 34px;
    }

}

</style>

</head>

<body>

<div class="bg-grid"></div>

<div class="login-box">

<div class="logo-icon">
🛡️
</div>

<h1>
CampusGuard
</h1>

<div class="subtitle">
Smart Campus Safety &amp; Assistance System
</div>

<div class="divider">
<span></span>
<b>🛡️</b>
<span></span>
</div>

<div class="role-options">

<button type="button" class="role-option active" id="studentRole" onclick="selectRole('student')">🎓 Student</button>
<button type="button" class="role-option" id="adminRole" onclick="selectRole('admin')">🛡️ Admin</button>
<button type="button" class="role-option" id="administratorRole" onclick="selectRole('administrator')">⚙️ Administrator</button>

</div>

{% with messages = get_flashed_messages() %}

{% for message in messages %}

<div class="error">
{{ message }}
</div>

{% endfor %}

{% endwith %}

<form method="POST" action="/login">

<input type="hidden" name="login_role" id="login_role" value="student">

<label id="username_label">
Admission Number
</label>

<div class="field">

<span class="icon">
👤
</span>

<input
id="username"
type="text"
name="username"
placeholder="Enter your admission number"
autocomplete="username"
required
>

</div>


<label>
Password
</label>

<div class="field">

<span class="icon">
🔐
</span>

<input
id="password"
type="password"
name="password"
placeholder="Enter your password"
autocomplete="current-password"
required
>

<button
type="button"
class="eye"
onclick="togglePassword()"
>
👁
</button>

</div>


<div class="forgot">

<a href="/forgot-password">
Forgot Password?
</a>

</div>


<button
class="login-btn"
type="submit"
>
🔐 &nbsp; Login &nbsp; →
</button>

</form>

<div class="secure">
Stay Safe, Stay Secure
</div>

<div class="footer">
© 2026 CampusGuard. All rights reserved.
</div>

</div>


<script>

function selectRole(role) {

    document.getElementById("login_role").value = role;

    document.getElementById("studentRole").classList.remove("active");
    document.getElementById("adminRole").classList.remove("active");
    document.getElementById("administratorRole").classList.remove("active");

    const label = document.getElementById("username_label");
    const input = document.getElementById("username");

    if (role === "student") {
        document.getElementById("studentRole").classList.add("active");
        label.innerText = "Admission Number";
        input.placeholder = "Enter your admission number";
    }
    else if (role === "admin") {
        document.getElementById("adminRole").classList.add("active");
        label.innerText = "Admin Username";
        input.placeholder = "Enter admin username";
    }
    else {
        document.getElementById("administratorRole").classList.add("active");
        label.innerText = "Administrator Username";
        input.placeholder = "Enter administrator username";
    }
}

function togglePassword() {

    const input =
        document.getElementById("password");

    if (input.type === "password") {

        input.type = "text";

    } else {

        input.type = "password";

    }

}

</script>

</body>

</html>

"""


# ============================================================
# BASE PAGE
# ============================================================

def page(content, title="CampusGuard"):

    admin_link = ""

    if session.get("role") in ["admin", "administrator"]:

        admin_link = """
        <a href="/admin">
            🛡️ Admin Panel
        </a>
        """

    return f"""

<!DOCTYPE html>

<html>

<head>

<meta charset="UTF-8">

<meta name="viewport"
content="width=device-width, initial-scale=1">

<title>{title}</title>

<style>

{STYLE}

</style>

</head>

<body>

<div class="sidebar">

<div class="logo">
🛡️ CampusGuard
</div>

<a href="/dashboard">
🏠 Dashboard
</a>

{admin_link}

<a href="/emergency">
🚨 Emergency
</a>

<a href="/lost-found">
🔎 Lost & Found
</a>

<a href="/history">
🕘 History
</a>

<a href="/about">
    ℹ️ About
</a>

<a href="/logout">
↪ Logout
</a>

</div>


<div class="main">

<div class="topbar">

<div>
Welcome, <b>{session.get("name")}</b>
</div>

<div>
Role:
<b>{session.get("role")}</b>
</div>

</div>


<div class="content">

{content}

</div>

</div>

</body>

</html>

"""


# ============================================================
# LOGIN
# ============================================================

@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        login_role = request.form.get(
            "login_role",
            "student"
        )

        if login_role not in ["student", "admin", "administrator"]:
            flash("❌ Invalid login type.")
            return redirect("/login")

        db = get_db()

        if login_role == "student":
            user = db.execute("""
                SELECT *
                FROM users
                WHERE
                    (admission_no = ? OR username = ?)
                    AND password = ?
                    AND role = 'student'
            """, (
                username,
                username,
                password
            )).fetchone()

        elif login_role == "admin":
            user = db.execute("""
                SELECT *
                FROM users
                WHERE
                    username = ?
                    AND password = ?
                    AND role = 'admin'
            """, (
                username,
                password
            )).fetchone()

        else:
            user = db.execute("""
                SELECT *
                FROM users
                WHERE
                    username = ?
                    AND password = ?
                    AND role = 'administrator'
            """, (
                username,
                password
            )).fetchone()

        db.close()

        if user:
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            return redirect("/dashboard")

        flash("❌ Invalid username or password.")

    return render_template_string(
        LOGIN_PAGE,
        style=STYLE
    )


# ============================================================
# FORGOT PASSWORD
# ============================================================

@app.route(
    "/forgot-password",
    methods=["GET", "POST"]
)
def forgot_password():

    error = ""
    success = ""

    if request.method == "POST":

        admission_no = request.form.get(
            "admission_no",
            ""
        ).strip()

        dob = request.form.get(
            "dob",
            ""
        ).strip()

        new_password = request.form.get(
            "new_password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        if not admission_no or not dob:

            error = (
                "Please enter admission number "
                "and date of birth."
            )

        elif len(new_password) < 6:

            error = (
                "Password must be at least "
                "6 characters."
            )

        elif new_password != confirm_password:

            error = (
                "New password and confirm "
                "password do not match."
            )

        else:

            db = get_db()

            user = db.execute("""
                SELECT id
                FROM users
                WHERE admission_no = ?
                AND dob = ?
            """, (
                admission_no,
                dob
            )).fetchone()

            if not user:

                error = (
                    "Admission number and date "
                    "of birth do not match."
                )

            else:

                db.execute("""
                    UPDATE users
                    SET password = ?
                    WHERE id = ?
                """, (
                    new_password,
                    user["id"]
                ))

                db.commit()

                success = (
                    "✅ Password changed successfully. "
                    "You can now login."
                )

            db.close()

    return render_template_string("""

<!DOCTYPE html>

<html>

<head>

<meta charset="UTF-8">

<meta name="viewport"
content="width=device-width, initial-scale=1.0">

<title>
Reset Password - CampusGuard
</title>

<style>

* {
    box-sizing: border-box;
}

html,
body {
    height: 100%;
    overflow: hidden;
}

body {

    margin: 0;

    font-family: Arial, sans-serif;

    background:
        linear-gradient(
            135deg,
            #03133f,
            #0b4fae
        );

    display: flex;

    align-items: center;

    justify-content: center;
}

.box {

    width: min(460px, 92vw);

    background: white;

    padding: 30px;

    border-radius: 20px;

    box-shadow:
        0 20px 60px rgba(0,0,0,.35);
}

h1 {

    text-align: center;

    color: #102d5d;

    margin: 5px 0;
}

.sub {

    text-align: center;

    color: #70809c;

    margin-bottom: 24px;
}

label {

    display: block;

    font-weight: bold;

    margin: 12px 0 7px;
}

input {

    width: 100%;

    height: 48px;

    padding: 0 13px;

    border: 1px solid #ccd7e8;

    border-radius: 9px;

    font-size: 15px;
}

button {

    width: 100%;

    height: 50px;

    border: 0;

    border-radius: 9px;

    background: #1265d8;

    color: white;

    font-size: 16px;

    font-weight: bold;

    margin-top: 20px;

    cursor: pointer;
}

.error,
.success {

    padding: 10px;

    border-radius: 8px;

    margin-bottom: 15px;

    text-align: center;
}

.error {

    background: #ffe9e9;

    color: #c62828;
}

.success {

    background: #e5f8ed;

    color: #08743c;
}

.back {

    display: block;

    text-align: center;

    margin-top: 18px;

    color: #1265d8;

    text-decoration: none;
}

</style>

</head>

<body>

<div class="box">

<div style="
text-align:center;
font-size:45px;
">
🔐
</div>

<h1>
Reset Password
</h1>

<div class="sub">
CampusGuard Account Recovery
</div>

{% if error %}

<div class="error">
{{error}}
</div>

{% endif %}

{% if success %}

<div class="success">
{{success}}
</div>

{% endif %}

<form
method="POST"
action="/forgot-password"
>

<label>
Admission Number
</label>

<input
name="admission_no"
placeholder="Enter admission number"
required
>


<label>
Date of Birth
</label>

<input
type="date"
name="dob"
required
>


<label>
New Password
</label>

<input
type="password"
name="new_password"
minlength="6"
placeholder="Enter new password"
required
>


<label>
Confirm New Password
</label>

<input
type="password"
name="confirm_password"
minlength="6"
placeholder="Re-enter new password"
required
>


<button type="submit">
🔑 Reset Password
</button>

</form>

<a
class="back"
href="/login"
>
← Back to Login
</a>

</div>

</body>

</html>

""",
        error=error,
        success=success
    )


# ============================================================
# DASHBOARD
# ============================================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:

        return redirect("/login")

    db = get_db()

    active = db.execute("""
        SELECT COUNT(*)
        FROM emergencies
        WHERE status = 'Active'
    """).fetchone()[0]

    in_progress = db.execute("""
        SELECT COUNT(*)
        FROM emergencies
        WHERE status = 'In Progress'
    """).fetchone()[0]

    resolved = db.execute("""
        SELECT COUNT(*)
        FROM emergencies
        WHERE status = 'Resolved'
    """).fetchone()[0]

    rejected = db.execute("""
        SELECT COUNT(*)
        FROM emergencies
        WHERE status = 'Rejected'
    """).fetchone()[0]

    lost = db.execute("""
        SELECT COUNT(*)
        FROM items
        WHERE status = 'Lost'
    """).fetchone()[0]

    found = db.execute("""
        SELECT COUNT(*)
        FROM items
        WHERE status = 'Found'
    """).fetchone()[0]

    emergencies = db.execute("""
        SELECT *
        FROM emergencies
        ORDER BY id DESC
        LIMIT 5
    """).fetchall()

    items = db.execute("""
        SELECT *
        FROM items
        ORDER BY id DESC
        LIMIT 5
    """).fetchall()

    db.close()

    content = f"""

<h1>
Campus Safety Dashboard
</h1>

<p>
Emergency and Lost & Found overview
</p>


<div class="cards">

<div class="card red">

<h3>
🚨 Active Emergencies
</h3>

<strong>
{active}
</strong>

</div>


<div class="card orange">

<h3>
⏳ In Progress
</h3>

<strong>
{in_progress}
</strong>

</div>


<div class="card green">

<h3>
✅ Resolved
</h3>

<strong>
{resolved}
</strong>

</div>


<div class="card blue">

<h3>
🔎 Lost Items
</h3>

<strong>
{lost}
</strong>

</div>

</div>


<div class="cards">

<div class="card blue">

<h3>
📦 Found Items
</h3>

<strong>
{found}
</strong>

</div>


<div class="card red">

<h3>
❌ Rejected
</h3>

<strong>
{rejected}
</strong>

</div>

</div>


<div class="panel">

<h2>
🚨 Recent Emergencies
</h2>

"""

    if not emergencies:

        content += """
        <div class="item">
            No emergency reports yet.
        </div>
        """

    for e in emergencies:

        status_class = "active"

        if e["status"] == "Resolved":
            status_class = "resolved"

        elif e["status"] == "In Progress":
            status_class = "inprogress"

        elif e["status"] == "Rejected":
            status_class = "rejected"

        content += f"""

<div class="item">

<b>
{e['emergency_type']} Emergency
</b>

<span class="badge {status_class}">
{e['status']}
</span>

<br>

📍 {e['location']}

<br>

<small>
{e['description']}
</small>

<br>

<small>
Reported by: {e['reported_by']}
</small>

<br>

<small>
{e['created_at']}
</small>

"""

        if (
            session.get("role") in ["admin", "administrator"]
            and e["status"] == "Active"
        ):

            content += f"""

<div class="actions">

<a
class="btn"
href="/emergency-details/{e['id']}"
>
View Details
</a>

<form
method="POST"
action="/emergency-status/{e['id']}"
>

<input
type="hidden"
name="status"
value="In Progress"
>

<button class="warning-btn">
In Progress
</button>

</form>

<form
method="POST"
action="/emergency-status/{e['id']}"
>

<input
type="hidden"
name="status"
value="Resolved"
>

<button class="success-btn">
Resolve
</button>

</form>

<form
method="POST"
action="/emergency-status/{e['id']}"
>

<input
type="hidden"
name="status"
value="Rejected"
>

<button class="gray-btn">
Reject
</button>

</form>

<form
method="POST"
action="/delete-emergency/{e['id']}"
onsubmit="return confirm('Delete this emergency?');"
>

<button class="danger-btn">
Delete
</button>

</form>

</div>

"""

        content += "</div>"

    content += """

</div>


<div class="panel">

<h2>
🔎 Recent Lost & Found
</h2>

"""

    if not items:

        content += """
        <div class="item">
            No Lost & Found reports yet.
        </div>
        """

    for i in items:

        item_class = (
            "lost"
            if i["status"] == "Lost"
            else "found"
        )

        content += f"""

<div class="item">

<b>
{i['item_name']}
</b>

<span class="badge {item_class}">
{i['status']}
</span>

<br>

Category:
{i['category']}

<br>

📍 {i['location']}

<br>

📅 {i['item_date']}

<br>

{i['description']}

<br>

<small>
Reported by: {i['reported_by']}
</small>

"""

        if session.get("role") in ["admin", "administrator"]:

            content += f"""

<div class="actions">

<a
class="btn"
href="/item-details/{i['id']}"
>
View
</a>

<form
method="POST"
action="/delete-item/{i['id']}"
onsubmit="return confirm('Delete this item?');"
>

<button class="danger-btn">
Delete
</button>

</form>

</div>

"""

        content += "</div>"

    content += """

</div>


<div class="panel">

<h2>
🗺️ SVIET Chandigarh Campus Map
</h2>

<p style="color:#65748b;margin-top:-5px;">
Swami Vivekanand Institute of Engineering &amp; Technology, Village Ramnagar, Near Banur, Punjab.
</p>

<div style="
width:100%;
height:420px;
border-radius:12px;
overflow:hidden;
border:1px solid #dfe5ee;
box-shadow:0 5px 20px rgba(0,0,0,.08);
">

<iframe
    title="SVIET Chandigarh Campus Map"
    src="https://www.google.com/maps?q=Swami%20Vivekanand%20Institute%20of%20Engineering%20%26%20Technology%2C%20Ramnagar%2C%20Near%20Banur%2C%20Punjab&output=embed"
    width="100%"
    height="100%"
    style="border:0;"
    loading="lazy"
    referrerpolicy="no-referrer-when-downgrade">
</iframe>

</div>

<div style="
margin-top:15px;
background:#f7f9fc;
padding:15px;
border-radius:10px;
">

<b>📍 Campus Location</b>
<p style="margin:7px 0 0;color:#65748b;">
SVIET, Village Ramnagar, Near Banur, Tehsil Rajpura, Patiala, Punjab - 140601
</p>

</div>

</div>

"""

    return page(content)


# ============================================================
# EMERGENCY REPORT
# ============================================================

@app.route(
    "/emergency",
    methods=["GET", "POST"]
)
def emergency():

    if "user_id" not in session:

        return redirect("/login")

    if request.method == "POST":

        db = get_db()

        db.execute("""
            INSERT INTO emergencies
            (
                emergency_type,
                location,
                description,
                reported_by,
                status,
                created_at
            )

            VALUES (?, ?, ?, ?, ?, ?)

        """, (

            request.form.get(
                "emergency_type",
                ""
            ),

            request.form.get(
                "location",
                ""
            ),

            request.form.get(
                "description",
                ""
            ),

            session["name"],

            "Active",

            datetime.now().strftime(
                "%d %b %Y %I:%M %p"
            )

        ))

        db.commit()
        db.close()

        flash(
            "Emergency alert sent successfully!"
        )

        return redirect("/dashboard")

    content = """

<h1>
🚨 Report Emergency
</h1>

<div class="form-box">

<form method="POST">

<label>
Emergency Type
</label>

<select name="emergency_type">

<option>Fire</option>
<option>Medical</option>
<option>Accident</option>
<option>Security</option>
<option>Other</option>

</select>


<label>
Campus Location
</label>

<select name="location">

<option>Physics Lab</option>
<option>Chemistry Lab</option>
<option>Main Block</option>
<option>Library</option>
<option>Canteen</option>
<option>Main Gate</option>
<option>Auditorium</option>
<option>Parking Area</option>
<option>Computer Lab</option>

</select>


<label>
Description
</label>

<textarea
name="description"
rows="6"
placeholder="Describe the emergency..."
required
></textarea>


<button class="danger-btn">
🚨 Send Emergency Alert
</button>

</form>

</div>

"""

    return page(
        content,
        "Report Emergency"
    )


# ============================================================
# LOST & FOUND
# ============================================================

@app.route(
    "/lost-found",
    methods=["GET", "POST"]
)
def lost_found():

    if "user_id" not in session:

        return redirect("/login")

    if request.method == "POST":

        db = get_db()

        db.execute("""
            INSERT INTO items
            (
                status,
                item_name,
                category,
                location,
                item_date,
                description,
                reported_by,
                created_at
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?)

        """, (

            request.form.get(
                "status",
                ""
            ),

            request.form.get(
                "item_name",
                ""
            ),

            request.form.get(
                "category",
                ""
            ),

            request.form.get(
                "location",
                ""
            ),

            request.form.get(
                "item_date",
                ""
            ),

            request.form.get(
                "description",
                ""
            ),

            session["name"],

            datetime.now().strftime(
                "%d %b %Y %I:%M %p"
            )

        ))

        db.commit()
        db.close()

        flash(
            "Lost & Found report submitted!"
        )

        return redirect("/lost-found")

    db = get_db()

    search = request.args.get(
        "search",
        ""
    ).strip()

    if search:

        items = db.execute("""
            SELECT *
            FROM items
            WHERE
                item_name LIKE ?
                OR category LIKE ?
                OR location LIKE ?
            ORDER BY id DESC
        """, (
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%"
        )).fetchall()

    else:

        items = db.execute("""
            SELECT *
            FROM items
            ORDER BY id DESC
        """).fetchall()

    db.close()

    content = """

<h1>
🔎 Lost & Found
</h1>

<div class="form-box">

<h2>
Report Item
</h2>

<form method="POST">

<label>
Status
</label>

<select name="status">

<option>Lost</option>
<option>Found</option>

</select>


<label>
Item Name
</label>

<input
name="item_name"
placeholder="Example: Black Wallet"
required
>


<label>
Category
</label>

<select name="category">

<option>Wallet</option>
<option>Mobile</option>
<option>Bag</option>
<option>Book</option>
<option>ID Card</option>
<option>Bottle</option>
<option>Keys</option>
<option>Electronics</option>
<option>Other</option>

</select>


<label>
Location
</label>

<select name="location">

<option>Library</option>
<option>Canteen</option>
<option>Main Block</option>
<option>Physics Lab</option>
<option>Chemistry Lab</option>
<option>Main Gate</option>
<option>Auditorium</option>
<option>Parking Area</option>

</select>


<label>
Date
</label>

<input
type="date"
name="item_date"
required
>


<label>
Description
</label>

<textarea
name="description"
rows="4"
placeholder="Describe the item..."
required
></textarea>


<button>
Submit Report
</button>

</form>

</div>


<div class="panel">

<h2>
🔍 Search Items
</h2>

<form method="GET">

<input
name="search"
value="{search}"
placeholder="Search item, category or location"
>

<button>
Search
</button>

</form>

"""

    if not items:

        content += """

<div class="item">
No Lost & Found records found.
</div>

"""

    for item in items:

        item_class = (
            "lost"
            if item["status"] == "Lost"
            else "found"
        )

        content += f"""

<div class="item">

<b>
{item['item_name']}
</b>

<span class="badge {item_class}">
{item['status']}
</span>

<br>

Category:
{item['category']}

<br>

📍 {item['location']}

<br>

📅 {item['item_date']}

<br>

{item['description']}

<br>

<small>
Reported by: {item['reported_by']}
</small>

"""

        if session.get("role") in ["admin", "administrator"]:

            content += f"""

<div class="actions">

<a
class="btn"
href="/item-details/{item['id']}"
>
View
</a>

<form
method="POST"
action="/delete-item/{item['id']}"
onsubmit="return confirm('Delete this item?');"
>

<button class="danger-btn">
Delete
</button>

</form>

</div>

"""

        content += """

</div>

"""

    content += """

</div>

"""

    return page(
        content,
        "Lost & Found"
    )


# ============================================================
# ADMIN PANEL
# ============================================================

@app.route("/admin")
def admin_panel():

    if (
        "user_id" not in session
        or session.get("role") not in ["admin", "administrator"]
    ):

        return redirect("/dashboard")

    db = get_db()

    users = db.execute("""
        SELECT
            id,
            name,
            admission_no,
            username,
            role,
            dob
        FROM users
        ORDER BY id DESC
    """).fetchall()

    emergencies = db.execute("""
        SELECT *
        FROM emergencies
        ORDER BY id DESC
    """).fetchall()

    items = db.execute("""
        SELECT *
        FROM items
        ORDER BY id DESC
    """).fetchall()

    db.close()

    # Build the role-specific fields in Python because this page is already
    # assembled as a normal HTML string (not rendered through Jinja).
    account_type_options = '<option value="student">🎓 Student</option>'
    admin_username_field = ""

    if session.get("role") == "administrator":
        account_type_options += '<option value="admin">🛡️ Admin</option>'
        admin_username_field = """
<label>
Admin Username (for Admin account)
</label>

<input
name="admin_username"
placeholder="Example: AdminUser123"
>
"""

    content = f"""

<h1>
🛡️ Admin Panel
</h1>

<p>
Manage students, emergencies and Lost & Found reports.
</p>


<div class="panel">

<h2>
➕ Add Account
</h2>

<form
method="POST"
action="/admin/add-user"
>

<label>
Account Type
</label>

<select name="account_role" id="account_role" onchange="toggleAdminUsername()">
{account_type_options}
</select>

<label>
Full Name
</label>

<input
name="name"
placeholder="Full name"
required
>


<div id="admissionNumberBox">
<label>
Admission Number
</label>

<input
name="admission_no"
placeholder="Example: CSE2026001"
>
</div>

<div id="adminUsernameBox">
{admin_username_field}
</div>

<label>
Date of Birth
</label>

<input
type="date"
name="dob"
required
>


<label>
Initial Password
</label>

<input
type="password"
name="password"
placeholder="Minimum 6 characters"
minlength="6"
required
>


<button>
➕ Add Account
</button>

</form>

</div>


<script>
function toggleAdminUsername() {{
    const select = document.getElementById("account_role");
    const adminBox = document.getElementById("adminUsernameBox");
    const admissionBox = document.getElementById("admissionNumberBox");
    const admissionInput = document.querySelector('input[name="admission_no"]');
    const adminInput = document.querySelector('input[name="admin_username"]');

    if (!select) return;

    if (select.value === "admin") {{
        if (adminBox) adminBox.style.display = "block";
        if (admissionBox) admissionBox.style.display = "none";
        if (admissionInput) {{
            admissionInput.required = false;
            admissionInput.value = "";
        }}
        if (adminInput) adminInput.required = true;
    }} else {{
        if (adminBox) adminBox.style.display = "none";
        if (admissionBox) admissionBox.style.display = "block";
        if (admissionInput) admissionInput.required = true;
        if (adminInput) {{
            adminInput.required = false;
            adminInput.value = "";
        }}
    }}
}}

toggleAdminUsername();
</script>


<div class="panel">

<h2>
👥 Student Accounts
</h2>

<div class="table-wrap">

<table>

<tr>

<th>
Name
</th>

<th>
Admission No
</th>

<th>
DOB
</th>

<th>
Role
</th>

</tr>

"""

    for u in users:

        content += f"""

<tr>

<td>
{u['name']}
</td>

<td>
{u['admission_no'] or '-'}
</td>

<td>
{u['dob'] or '-'}
</td>

<td>
{u['role']}
</td>

</tr>

"""

    content += """

</table>

</div>

</div>


<div class="panel">

<h2>
🚨 Emergency Management
</h2>

"""

    if not emergencies:

        content += """
        <div class="item">
            No emergency reports.
        </div>
        """

    for e in emergencies:

        status_class = "active"

        if e["status"] == "Resolved":
            status_class = "resolved"

        elif e["status"] == "In Progress":
            status_class = "inprogress"

        elif e["status"] == "Rejected":
            status_class = "rejected"

        content += f"""

<div class="item">

<b>
#{e['id']} — {e['emergency_type']} Emergency
</b>

<span class="badge {status_class}">
{e['status']}
</span>

<br>

📍 Location:
{e['location']}

<br>

👤 Reported by:
{e['reported_by']}

<br>

📅
{e['created_at']}

<br>

<small>
{e['description']}
</small>

<div class="actions">

<a
class="btn"
href="/emergency-details/{e['id']}"
>
👁 View Details
</a>

<form
method="POST"
action="/emergency-status/{e['id']}"
>

<input
type="hidden"
name="status"
value="In Progress"
>

<button class="warning-btn">
⏳ In Progress
</button>

</form>

<form
method="POST"
action="/emergency-status/{e['id']}"
>

<input
type="hidden"
name="status"
value="Resolved"
>

<button class="success-btn">
✅ Resolve
</button>

</form>

<form
method="POST"
action="/emergency-status/{e['id']}"
>

<input
type="hidden"
name="status"
value="Rejected"
>

<button class="gray-btn">
❌ Reject / Invalid
</button>

</form>

<form
method="POST"
action="/delete-emergency/{e['id']}"
onsubmit="return confirm('Are you sure you want to delete this emergency?');"
>

<button class="danger-btn">
🗑 Delete
</button>

</form>

</div>

</div>

"""

    content += """

</div>


<div class="panel">

<h2>
🔎 Lost & Found Management
</h2>

"""

    if not items:

        content += """
        <div class="item">
            No Lost & Found reports.
        </div>
        """

    for item in items:

        item_class = (
            "lost"
            if item["status"] == "Lost"
            else "found"
        )

        content += f"""

<div class="item">

<b>
#{item['id']} — {item['item_name']}
</b>

<span class="badge {item_class}">
{item['status']}
</span>

<br>

Category:
{item['category']}

<br>

📍 {item['location']}

<br>

📅 {item['item_date']}

<br>

Reported by:
{item['reported_by']}

<br>

{item['description']}

<div class="actions">

<a
class="btn"
href="/item-details/{item['id']}"
>
👁 View
</a>

<form
method="POST"
action="/delete-item/{item['id']}"
onsubmit="return confirm('Delete this Lost & Found record?');"
>

<button class="danger-btn">
🗑 Delete
</button>

</form>

</div>

</div>

"""

    content += """

</div>

"""

    return page(
        content,
        "Admin Panel"
    )


# ============================================================
# ADD STUDENT
# ============================================================

@app.route(
    "/admin/add-user",
    methods=["POST"]
)
def admin_add_user():

    if (
        "user_id" not in session
        or session.get("role") not in ["admin", "administrator"]
    ):
        return redirect("/dashboard")

    name = request.form.get("name", "").strip()
    admission_no = request.form.get("admission_no", "").strip()
    dob = request.form.get("dob", "").strip()
    password = request.form.get("password", "")
    requested_role = request.form.get("account_role", "student")

    # Admin can create Student only. Administrator can create Student or Admin.
    if session.get("role") == "admin":
        account_role = "student"
    elif requested_role in ["student", "admin"]:
        account_role = requested_role
    else:
        account_role = "student"

    # Student requires admission number + DOB.
    # Admin account requires a username; admission number/DOB are optional.
    if not name or len(password) < 6:
        flash("❌ Please fill all required fields. Password must be at least 6 characters.")
        return redirect("/admin")

    db = get_db()

    try:
        if account_role == "student":
            if not admission_no or not dob:
                flash("❌ Student admission number and date of birth are required.")
                return redirect("/admin")
            username = admission_no
        else:
            username = request.form.get("admin_username", "").strip()
            if not username:
                flash("❌ Admin username is required.")
                return redirect("/admin")
            # Admin accounts do not need a student admission number.
            admission_no = admission_no or username
            dob = dob or ""

        db.execute("""
            INSERT INTO users
            (name, username, password, role, admission_no, dob)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, username, password, account_role, admission_no, dob))
        db.commit()

        flash(
            "✅ Admin account created successfully."
            if account_role == "admin"
            else "✅ Student account created successfully."
        )

    except sqlite3.IntegrityError:
        flash("❌ Username or admission number already exists.")
    finally:
        db.close()

    return redirect("/admin")


# ============================================================
# EMERGENCY STATUS UPDATE
# ============================================================

@app.route(
    "/emergency-status/<int:eid>",
    methods=["POST"]
)
def emergency_status(eid):

    if (
        "user_id" not in session
        or session.get("role") not in ["admin", "administrator"]
    ):

        flash(
            "❌ Only admin can update emergency status."
        )

        return redirect("/dashboard")

    status = request.form.get(
        "status",
        ""
    )

    allowed = [
        "Active",
        "In Progress",
        "Resolved",
        "Rejected"
    ]

    if status not in allowed:

        flash(
            "❌ Invalid emergency status."
        )

        return redirect("/admin")

    db = get_db()

    db.execute("""
        UPDATE emergencies
        SET status = ?
        WHERE id = ?
    """, (
        status,
        eid
    ))

    db.commit()
    db.close()

    flash(
        f"✅ Emergency status changed to {status}."
    )

    return redirect("/admin")


# ============================================================
# OLD RESOLVE ROUTE
# ============================================================

@app.route(
    "/resolve/<int:eid>",
    methods=["POST"]
)
def resolve(eid):

    if session.get("role") not in ["admin", "administrator"]:

        flash(
            "Only admin can resolve emergencies."
        )

        return redirect("/dashboard")

    db = get_db()

    db.execute("""
        UPDATE emergencies
        SET status = 'Resolved'
        WHERE id = ?
    """, (eid,))

    db.commit()
    db.close()

    flash(
        "Emergency marked as resolved."
    )

    return redirect("/dashboard")


# ============================================================
# DELETE EMERGENCY
# ============================================================

@app.route(
    "/delete-emergency/<int:eid>",
    methods=["POST"]
)
def delete_emergency(eid):

    if session.get("role") not in ["admin", "administrator"]:

        flash(
            "❌ Only admin can delete emergencies."
        )

        return redirect("/dashboard")

    db = get_db()

    db.execute("""
        DELETE FROM emergencies
        WHERE id = ?
    """, (eid,))

    db.commit()
    db.close()

    flash(
        "🗑 Emergency deleted successfully."
    )

    return redirect("/admin")


# ============================================================
# EMERGENCY DETAILS
# ============================================================

@app.route(
    "/emergency-details/<int:eid>"
)
def emergency_details(eid):

    if "user_id" not in session:

        return redirect("/login")

    db = get_db()

    e = db.execute("""
        SELECT *
        FROM emergencies
        WHERE id = ?
    """, (eid,)).fetchone()

    db.close()

    if not e:

        flash(
            "❌ Emergency not found."
        )

        return redirect("/dashboard")

    status_class = "active"

    if e["status"] == "Resolved":
        status_class = "resolved"

    elif e["status"] == "In Progress":
        status_class = "inprogress"

    elif e["status"] == "Rejected":
        status_class = "rejected"

    content = f"""

<h1>
🚨 Emergency Details
</h1>

<div class="panel">

<h2>
{e['emergency_type']} Emergency
</h2>

<p>
<span class="badge {status_class}">
{e['status']}
</span>
</p>

<hr>

<p>
<b>Emergency ID:</b>
#{e['id']}
</p>

<p>
<b>Location:</b>
📍 {e['location']}
</p>

<p>
<b>Reported By:</b>
{e['reported_by']}
</p>

<p>
<b>Date & Time:</b>
{e['created_at']}
</p>

<p>
<b>Description:</b>
</p>

<div class="item">
{e['description']}
</div>

"""

    if session.get("role") in ["admin", "administrator"]:

        content += f"""

<div class="actions">

<form
method="POST"
action="/emergency-status/{e['id']}"
>

<input
type="hidden"
name="status"
value="In Progress"
>

<button class="warning-btn">
⏳ In Progress
</button>

</form>

<form
method="POST"
action="/emergency-status/{e['id']}"
>

<input
type="hidden"
name="status"
value="Resolved"
>

<button class="success-btn">
✅ Resolve
</button>

</form>

<form
method="POST"
action="/emergency-status/{e['id']}"
>

<input
type="hidden"
name="status"
value="Rejected"
>

<button class="gray-btn">
❌ Reject
</button>

</form>

<form
method="POST"
action="/delete-emergency/{e['id']}"
onsubmit="return confirm('Delete this emergency?');"
>

<button class="danger-btn">
🗑 Delete
</button>

</form>

</div>

"""

    content += """

<br>

<a
class="btn"
href="/dashboard"
>
← Back to Dashboard
</a>

</div>

"""

    return page(
        content,
        "Emergency Details"
    )


# ============================================================
# ITEM DETAILS
# ============================================================

@app.route(
    "/item-details/<int:item_id>"
)
def item_details(item_id):

    if "user_id" not in session:

        return redirect("/login")

    db = get_db()

    item = db.execute("""
        SELECT *
        FROM items
        WHERE id = ?
    """, (item_id,)).fetchone()

    db.close()

    if not item:

        flash(
            "❌ Item not found."
        )

        return redirect("/lost-found")

    item_class = (
        "lost"
        if item["status"] == "Lost"
        else "found"
    )

    content = f"""

<h1>
🔎 Lost & Found Details
</h1>

<div class="panel">

<h2>
{item['item_name']}
</h2>

<p>

<span class="badge {item_class}">
{item['status']}
</span>

</p>

<hr>

<p>
<b>Item ID:</b>
#{item['id']}
</p>

<p>
<b>Category:</b>
{item['category']}
</p>

<p>
<b>Location:</b>
📍 {item['location']}
</p>

<p>
<b>Date:</b>
📅 {item['item_date']}
</p>

<p>
<b>Reported By:</b>
{item['reported_by']}
</p>

<p>
<b>Report Created:</b>
{item['created_at']}
</p>

<p>
<b>Description:</b>
</p>

<div class="item">
{item['description']}
</div>

"""

    if session.get("role") in ["admin", "administrator"]:

        content += f"""

<div class="actions">

<form
method="POST"
action="/delete-item/{item['id']}"
onsubmit="return confirm('Delete this item?');"
>

<button class="danger-btn">
🗑 Delete
</button>

</form>

</div>

"""

    content += """

<br>

<a
class="btn"
href="/lost-found"
>
← Back to Lost & Found
</a>

</div>

"""

    return page(
        content,
        "Item Details"
    )


# ============================================================
# DELETE ITEM
# ============================================================

@app.route(
    "/delete-item/<int:item_id>",
    methods=["POST"]
)
def delete_item(item_id):

    if session.get("role") not in ["admin", "administrator"]:

        flash(
            "❌ Only admin can delete Lost & Found records."
        )

        return redirect("/lost-found")

    db = get_db()

    db.execute("""
        DELETE FROM items
        WHERE id = ?
    """, (item_id,))

    db.commit()
    db.close()

    flash(
        "🗑 Lost & Found record deleted successfully."
    )

    return redirect("/admin")


# ============================================================
# HISTORY
# ============================================================

@app.route("/history")
def history():

    if "user_id" not in session:

        return redirect("/login")

    db = get_db()

    emergencies = db.execute("""
        SELECT *
        FROM emergencies
        ORDER BY id DESC
    """).fetchall()

    items = db.execute("""
        SELECT *
        FROM items
        ORDER BY id DESC
    """).fetchall()

    db.close()

    content = """

<h1>
🕘 System History
</h1>


<div class="panel">

<h2>
Emergency History
</h2>

"""

    if not emergencies:

        content += """
        <div class="item">
            No emergency history.
        </div>
        """

    for e in emergencies:

        status_class = "active"

        if e["status"] == "Resolved":
            status_class = "resolved"

        elif e["status"] == "In Progress":
            status_class = "inprogress"

        elif e["status"] == "Rejected":
            status_class = "rejected"

        content += f"""

<div class="item">

<b>
{e['emergency_type']}
</b>

<span class="badge {status_class}">
{e['status']}
</span>

<br>

📍 {e['location']}

<br>

👤 {e['reported_by']}

<br>

{e['description']}

<br>

<small>
{e['created_at']}
</small>

</div>

"""

    content += """

</div>


<div class="panel">

<h2>
Lost & Found History
</h2>

"""

    if not items:

        content += """
        <div class="item">
            No Lost & Found history.
        </div>
        """

    for i in items:

        item_class = (
            "lost"
            if i["status"] == "Lost"
            else "found"
        )

        content += f"""

<div class="item">

<b>
{i['item_name']}
</b>

<span class="badge {item_class}">
{i['status']}
</span>

<br>

📍 {i['location']}

<br>

📅 {i['item_date']}

<br>

{ i['description'] }

</div>

"""

    content += """

</div>

"""

    return page(
        content,
        "History"
    )


# ---------------- ABOUT ---------------- 

@app.route("/about")
def about():

    if "user_id" not in session:
        return redirect("/login")

    content = """

<div style="max-width:900px; margin:auto;">

<div class="panel" style="
text-align:center;
padding:40px 25px;
">

<div style="font-size:65px;">
🛡️
</div>

<h1 style="
color:#06306f;
font-size:38px;
margin-bottom:8px;
">
CampusGuard
</h1>

<p style="
font-size:18px;
color:#65748b;
">
Smart Campus Safety & Assistance System
</p>

</div>


<div class="panel">

<h2>
📌 About the Project
</h2>

<p>
CampusGuard is a smart campus safety and assistance
system designed to help students and campus authorities
quickly report, manage and respond to emergency situations.
</p>

<p>
The system also provides a Lost & Found platform where
students can report lost or found belongings and search
for previously reported items.
</p>

</div>


<div class="panel">

<h2>
🚀 Key Features
</h2>

<div class="item">
🚨 <b>Emergency Alert System</b><br>
Report Fire, Medical, Accident, Security and other emergencies.
</div>

<div class="item">
🔎 <b>Lost & Found</b><br>
Report and search lost or found campus items.
</div>

<div class="item">
🛡️ <b>Admin Panel</b><br>
Administrators can manage emergencies and Lost & Found reports.
</div>

<div class="item">
👤 <b>Student Account System</b><br>
Students can login using their Admission Number and Password.
</div>

<div class="item">
🔐 <b>Password Recovery</b><br>
Students can reset their password using Admission Number and Date of Birth.
</div>

<div class="item">
🕘 <b>History</b><br>
View previous emergency and Lost & Found reports.
</div>

</div>


<div class="panel">

<h2>
💻 Technologies Used
</h2>

<div class="item">
🐍 Python
</div>

<div class="item">
🌐 Flask
</div>

<div class="item">
🗄️ SQLite
</div>

<div class="item">
🎨 HTML & CSS
</div>

</div>


<div class="panel">

<h2>
🎯 Project Goal
</h2>

<p>
The main goal of CampusGuard is to create a simple,
fast and centralized platform for improving campus
safety, emergency communication and assistance.
</p>

</div>


<div class="panel">

<h2>
👥 Project Team
</h2>

<div class="item">
👤 Nayan Roy — Team Leader
</div>

<div class="item">
👤 Soham Ghosh — Team Member
</div>

<div class="item">
👤 Hirak Bhattacharya — Team Member
</div>

<div class="item">
👤 Monalisa Das — Team Member
</div>

</div>


<div class="panel" style="
text-align:center;
">

<h2>
🛡️ CampusGuard
</h2>

<p>
Stay Safe, Stay Secure.
</p>

<p style="
color:#65748b;
font-size:13px;
">
© 2026 CampusGuard. All rights reserved.
</p>

</div>

</div>

"""

    return page(
        content,
        "About - CampusGuard"
    )

# ============================================================
# LOGOUT
# ============================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# ============================================================
# START APPLICATION
# ============================================================

init_db()


if __name__ == "__main__":

    app.run(
        debug=True,
        host="0.0.0.0",
        port=5000
    )