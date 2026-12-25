import csv
import io
import math
import os
import string
import warnings
from datetime import datetime, timedelta

import pandas as pd
import requests
from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
)
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from flask_wtf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash

import support

warnings.filterwarnings("ignore")

RECAPTCHA_ENABLED = os.environ.get("RECAPTCHA_ENABLED", "1") == "1"
RECAPTCHA_SITE_KEY = os.environ.get("RECAPTCHA_SITE_KEY")
RECAPTCHA_SECRET_KEY = os.environ.get("RECAPTCHA_SECRET_KEY")

# Too easy to guess, even with numbers or symbols added at the end
COMMON_PASSWORDS = {
    "1q2w3e4r",
    "1q2w3e4r5t",
    "abc",
    "abcd",
    "admin",
    "football",
    "iloveyou",
    "letmein",
    "p@ssw0rd",
    "p@ssword",
    "passw0rd",
    "password",
    "qwerty",
    "qwertyuiop",
    "spendwise",
    "welcome",
}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY")
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=20)

login_manager = LoginManager(app)
login_manager.login_view = "login"  # where @login_required sends logged out users
csrf = CSRFProtect(app)

support.init_db()


class User(UserMixin):
    def __init__(self, id, username, email):
        self.id = id
        self.username = username
        self.email = email


# --------------- Helpers -----------------


@login_manager.user_loader
def load_user(user_id):
    query = "SELECT user_id, username, email FROM user_login WHERE user_id = ?"
    rows = support.execute_query("search", query, (user_id,))
    return User(*rows[0]) if rows else None


def find_user_by_email(email):
    """Returns (user_id, username, email, password) or None."""
    query = "SELECT user_id, username, email, password FROM user_login WHERE email = ?"
    rows = support.execute_query("search", query, (email,))
    return rows[0] if rows else None


@app.context_processor
def inject_template_globals():
    """Values shared by all templates."""
    # Warn 3 minutes before the session ends. "Remember me" users stay logged in.
    warning_ms = None
    if "remember_token" not in request.cookies:
        remaining = app.config["PERMANENT_SESSION_LIFETIME"] - timedelta(minutes=3)
        warning_ms = max(int(remaining.total_seconds() * 1000), 0)
    return {"current_year": datetime.now().year, "session_warning_ms": warning_ms}


def verify_recaptcha(expected_action, min_score=0.5):
    if not RECAPTCHA_ENABLED:
        return True
    payload = {
        "secret": RECAPTCHA_SECRET_KEY,
        "response": request.form.get("g-recaptcha-response"),
    }
    result = requests.post(
        "https://www.google.com/recaptcha/api/siteverify", data=payload
    ).json()
    return (
        result.get("success", False)
        and result.get("action") == expected_action
        and result.get("score", 0) >= min_score
    )


def check_password_policy(password, name, email):
    """Return what is wrong with a new password, or None if it is fine."""
    if len(password) < 8:
        return "Password must be at least 8 characters long!!"
    if len(password) > 128:
        return "Password can't be longer than 128 characters!!"
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        return "Password must have at least one letter and one number!!"

    lowered = password.lower()
    base_word = lowered.rstrip(string.digits + string.punctuation)
    if lowered in COMMON_PASSWORDS or base_word in COMMON_PASSWORDS:
        return "This password is too common, try another!!"

    # Short names like "Al" are skipped, they show up in too many normal words
    personal = name.lower().split() + [email.lower().split("@")[0]]
    if any(len(word) >= 4 and word in lowered for word in personal):
        return "Password can't contain your name or email!!"
    return None


def try_or(default, func, *args, **kwargs):
    """Call func, but return default if it fails.

    Keeps the home page working when one chart or card can't be built.
    """
    try:
        return func(*args, **kwargs)
    except Exception:
        app.logger.exception("%s failed", func.__name__)
        return default


def expense_exists(expense_id):
    """True if the expense belongs to the logged in user."""
    query = "SELECT id FROM user_expenses WHERE id = ? AND user_id = ?"
    return bool(support.execute_query("search", query, (expense_id, current_user.id)))


def parse_expense_input(date, amount):
    """Return a clean (date, amount), or raise ValueError with a message for the user."""
    try:
        # pandas also rejects dates that are too far away for the charts
        date = pd.to_datetime(str(date), format="%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise ValueError("Please enter a valid date.")
    try:
        amount = float(amount)
    except (ValueError, TypeError):
        amount = 0
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Amount must be a positive number.")
    return date, amount


def api_response(success, message, status):
    return jsonify({"success": success, "message": message}), status


# --------------- Login and registration -----------------


@app.route("/")
def login():
    if current_user.is_authenticated:
        return redirect("/home")
    return render_template(
        "login.html",
        recaptcha_site_key=RECAPTCHA_SITE_KEY,
        recaptcha_enabled=RECAPTCHA_ENABLED,
    )


@app.route("/login_validation", methods=["POST"])
def login_validation():
    if not verify_recaptcha("login"):
        flash("reCAPTCHA verification failed. Please try again.")
        return redirect("/")
    if current_user.is_authenticated:
        flash("Already a user is logged-in!")
        return redirect("/home")

    row = find_user_by_email(request.form.get("email"))
    # Same message for a wrong email and a wrong password, on purpose
    if not row or not check_password_hash(row[3], request.form.get("password")):
        flash("Invalid email and password!")
        return redirect("/")

    login_user(User(*row[:3]), remember=bool(request.form.get("remember")))
    session.permanent = True  # needed for the 20 minute timeout to apply
    flash("Successfully logged in!")
    return redirect("/home")


@app.route("/register")
def register():
    return render_template(
        "register.html",
        recaptcha_site_key=RECAPTCHA_SITE_KEY,
        recaptcha_enabled=RECAPTCHA_ENABLED,
    )


@app.route("/registration", methods=["POST"])
def registration():
    if not verify_recaptcha("register"):
        flash("reCAPTCHA verification failed. Please try again.")
        return redirect("/register")

    name = request.form.get("name")
    email = request.form.get("email")
    password = request.form.get("password")
    if len(name) <= 5 or len(email) <= 10:
        flash("Not enough data to register, try again!!")
        return redirect("/register")
    password_error = check_password_policy(password, name, email)
    if password_error:
        flash(password_error)
        return redirect("/register")

    hashed_password = generate_password_hash(password)
    try:
        # Fails if the email is taken, the column is UNIQUE
        query = "INSERT INTO user_login(username, email, password) VALUES(?,?,?)"
        support.execute_query("insert", query, (name, email, hashed_password))
    except Exception:
        flash("Email id already exists, use another email!!")
        return redirect("/register")

    login_user(User(*find_user_by_email(email)[:3]))
    session.permanent = True
    flash("Successfully Registered!!")
    return redirect("/home")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully!")
    return redirect("/")


# --------------- Public pages -----------------


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/feedback", methods=["POST"])
def feedback():
    name = request.form.get("name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    subject = request.form.get("sub")
    message = request.form.get("message")
    if not name or not email or not message:
        flash("Please fill in your name, email and message.")
        return redirect("/contact")
    try:
        query = "INSERT INTO feedback(name, email, phone, subject, message) VALUES(?,?,?,?,?)"
        support.execute_query("insert", query, (name, email, phone, subject, message))
        flash("Thanks for reaching out to us. We will contact you soon.")
    except Exception:
        flash("Something went wrong, please try again.")
    return redirect("/contact")


# --------------- Home page -----------------


@app.route("/home")
@login_required
def home():
    user_id = current_user.id

    # Tiles, cards and charts need all records
    query = "SELECT * FROM user_expenses WHERE user_id = ? ORDER BY pdate DESC"
    rows = support.execute_query("search", query, (user_id,))
    df = pd.DataFrame(
        rows, columns=["#", "User_Id", "Date", "Expense", "Amount", "Note"]
    )
    df = support.generate_df(df)

    # The table only shows one page of them. Bad values in the URL fall back to
    # the default, or to the nearest page that exists.
    per_page = min(max(request.args.get("per_page", 5, type=int), 1), 100)
    total_pages = (len(rows) + per_page - 1) // per_page  # rounded up
    page = max(min(request.args.get("page", 1, type=int), total_pages), 1)
    offset = (page - 1) * per_page
    table_data = rows[offset : offset + per_page]

    earning, spend, invest, saving = try_or([0, 0, 0, 0], support.top_tiles, df)
    bar, stack_bar = try_or((None, None), support.generate_Graph, df)

    def pie(expense, names):
        return try_or(None, support.makePieChart, df, expense, names)

    return render_template(
        "home.html",
        user_name=current_user.username,
        table_data=table_data,
        page=page,
        total_pages=total_pages,
        per_page=per_page,
        df_size=len(rows),
        earning=earning,
        spend=spend,
        invest=invest,
        saving=saving,
        monthly_data=try_or([], support.get_monthly_data, df, short=True),
        card_data=try_or([], support.sort_summary, df),
        goals=try_or([], support.expense_goal, df),
        bar=bar,
        stack_bar=stack_bar,
        pie1=pie("Earning", "Month_name"),
        pie2=pie("Spend", "Day_name"),
        pie3=pie("Investment", "Year"),
        pie4=pie("Saving", "Note"),
        pie5=pie("Saving", "Day_name"),
        pie6=pie("Investment", "Note"),
    )


@app.route("/home/add_expense", methods=["POST"])
@login_required
def add_expense():
    try:
        date, amount = parse_expense_input(
            request.form.get("e_date"), request.form.get("amount")
        )
    except ValueError as error:
        flash(str(error))
        return redirect("/home")

    values = (
        current_user.id,
        date,
        request.form.get("e_type"),
        amount,
        request.form.get("notes"),
    )
    try:
        query = "INSERT INTO user_expenses(user_id, pdate, expense, amount, pdescription) VALUES(?,?,?,?,?)"
        support.execute_query("insert", query, values)
        flash("Saved!!")
    except Exception:
        flash("Something went wrong.")
    return redirect("/home")


@app.route("/api/expense/delete/<int:expense_id>", methods=["POST"])
@login_required
def api_delete_expense(expense_id):
    if not expense_exists(expense_id):
        return api_response(False, "Expense not found.", 404)

    query = "DELETE FROM user_expenses WHERE id = ? AND user_id = ?"
    support.execute_query("insert", query, (expense_id, current_user.id))
    return api_response(True, "Expense deleted.", 200)


@app.route("/api/expense/edit/<int:expense_id>", methods=["POST"])
@login_required
def api_edit_expense(expense_id):
    data = request.get_json()
    date = data.get("date")
    expense = data.get("expense")
    amount = data.get("amount")
    note = data.get("note")

    if not date or not expense or not amount:
        return api_response(False, "Missing required fields.", 400)
    try:
        date, amount = parse_expense_input(date, amount)
    except ValueError as error:
        return api_response(False, str(error), 400)

    if not expense_exists(expense_id):
        return api_response(False, "Expense not found.", 404)

    query = """
        UPDATE user_expenses
        SET pdate = ?, expense = ?, amount = ?, pdescription = ?
        WHERE id = ? AND user_id = ?
    """
    support.execute_query(
        "insert", query, (date, expense, amount, note, expense_id, current_user.id)
    )
    return api_response(True, "Expense updated.", 200)


# --------------- Analysis -----------------


@app.route("/analysis")
@login_required
def analysis():
    query = "SELECT pdate, expense, pdescription, amount FROM user_expenses WHERE user_id = ?"
    rows = support.execute_query("search", query, (current_user.id,))
    if not rows:
        flash("No data records to analyze.")
        return redirect("/home")

    df = pd.DataFrame(rows, columns=["Date", "Expense", "Note", "Amount"])
    df = support.generate_df(df)
    note_totals = df.groupby(["Note", "Expense"], as_index=False)["Amount"].sum()

    return render_template(
        "analysis.html",
        user_name=current_user.username,
        pie=support.meraPie(
            df, "Expense", "Amount", hole=0.7, hole_text="Expense", hole_font=20
        ),
        bar=support.meraBarChart(
            note_totals,
            "Note",
            "Amount",
            color="Expense",
            x_label="Category",
            height=180,
            show_xtick=False,
        ),
        line=support.meraLine(df, "Date", "Amount", color="Expense"),
        scatter=support.meraScatter(
            df, "Date", "Amount", color="Expense", size="Amount"
        ),
        heat=support.meraHeatmap(
            df,
            "Day_name",
            "Month_name",
            height=200,
            title="Transaction count Day vs Month",
        ),
        month_bar=support.month_bar(df, height=280),
        sun=support.meraSunburst(df, height=280),
    )


# --------------- Profile -----------------


@app.route("/profile")
@login_required
def profile():
    return render_template(
        "profile.html", user_name=current_user.username, email=current_user.email
    )


@app.route("/updateprofile", methods=["POST"])
@login_required
def update_profile():
    name = request.form.get("name")
    email = request.form.get("email")
    name_changed = name != current_user.username
    email_changed = email != current_user.email

    if not name_changed and not email_changed:
        flash("No Change!!")
        return redirect("/profile")
    if email_changed and find_user_by_email(email):
        flash("Email already exists, try another!!")
        return redirect("/profile")

    query = "UPDATE user_login SET username = ?, email = ? WHERE user_id = ?"
    support.execute_query("insert", query, (name, email, current_user.id))
    if name_changed and email_changed:
        flash("Name and Email updated!!")
    elif email_changed:
        flash("Email updated!!")
    else:
        flash("Name updated!!")
    return redirect("/profile")


@app.route("/change_password", methods=["POST"])
@login_required
def change_password():
    current_password = request.form.get("current_password", "")
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")

    saved_hash = find_user_by_email(current_user.email)[3]
    password_error = check_password_policy(
        new_password, current_user.username, current_user.email
    )
    if not check_password_hash(saved_hash, current_password):
        flash("Current password is incorrect!!")
    elif password_error:
        flash(password_error)
    elif new_password != confirm_password:
        flash("New passwords do not match!!")
    elif new_password == current_password:
        flash("New password must be different from the current one!!")
    else:
        query = "UPDATE user_login SET password = ? WHERE user_id = ?"
        hashed_password = generate_password_hash(new_password)
        support.execute_query("insert", query, (hashed_password, current_user.id))
        flash("Password has been changed!!")
    return redirect("/profile")


# --------------- Transactions report -----------------


@app.route("/transactions_report", methods=["GET", "POST"])
@login_required
def export_transactions():
    if request.method != "POST":
        return render_template("export_page.html", user_name=current_user.username)

    start_date = request.form.get("start_date")
    end_date = request.form.get("end_date")
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
    except (TypeError, ValueError):  # missing or badly formatted date
        flash("Invalid date format.")
        return redirect("/transactions_report")
    if start > end:
        flash("Start date must be before or equal to end date.")
        return redirect("/transactions_report")

    query = """
        SELECT pdate, expense, amount, pdescription
        FROM user_expenses
        WHERE user_id = ? AND pdate BETWEEN ? AND ?
        ORDER BY pdate DESC
    """
    transactions = support.execute_query(
        "search", query, (current_user.id, start_date, end_date)
    )

    # Build the CSV in memory, no need for a temp file
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Expense", "Amount", "Note"])
    writer.writerows(transactions)

    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"transactions_{start_date}_to_{end_date}.csv",
    )


if __name__ == "__main__":
    app.run(debug=True)
