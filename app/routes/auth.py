import os
import sqlite3

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


auth_bp = Blueprint("auth", __name__)


@auth_bp.before_app_request
def require_authentication():
    endpoint = request.endpoint
    if endpoint == "static" or endpoint in {
        "auth.login",
        "auth.signup",
        "auth.account_create",
    }:
        if session.get("user_email") and endpoint in {"auth.login", "auth.signup"}:
            return redirect(url_for("home.home"))
        return None

    if not session.get("user_email"):
        return redirect(url_for("auth.login"))


def init_db(app):
    """Create the SQLite account table when the app starts."""
    os.makedirs(app.instance_path, exist_ok=True)
    database = app.config.get("AUTH_DATABASE", app.config["DATABASE"])
    database_directory = os.path.dirname(database)
    if database_directory:
        os.makedirs(database_directory, exist_ok=True)
    app.config["AUTH_DATABASE"] = database

    connection = sqlite3.connect(database)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            profile_image TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    columns = {
        row[1] for row in connection.execute("PRAGMA table_info(users)")
    }
    if "profile_image" not in columns:
        connection.execute("ALTER TABLE users ADD COLUMN profile_image TEXT")
    connection.commit()
    connection.close()


def get_db():
    if "auth_db" not in g:
        g.auth_db = sqlite3.connect(current_app.config["AUTH_DATABASE"])
        g.auth_db.row_factory = sqlite3.Row
    return g.auth_db


@auth_bp.record_once
def close_db_on_app_teardown(setup_state):
    def close_db(exception):
        if "auth_db" in g:
            g.pop("auth_db").close()

    setup_state.app.teardown_appcontext(close_db)


def create_account(name, email, password):
    """Validate and create a user account."""
    name = (name or "").strip()
    email = (email or "").strip().lower()

    if not name or not email or not password:
        return False, "Name, email, and password are required."
    if "@" not in email or "." not in email:
        return False, "Please enter a valid email address."
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    try:
        get_db().execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        get_db().commit()
        return True, "Account created successfully."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name") or request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        if confirm_password is not None and password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("pages/signup.html"), 400

        created, message = create_account(name, email, password)
        if not created:
            flash(message, "error")
            status = 409 if "already exists" in message else 400
            return render_template("pages/signup.html"), status

        session["user_email"] = email.strip().lower()
        session["user_name"] = name.strip()
        session["profile_image"] = None
        flash(message, "success")
        return redirect(url_for("home.home"))

    return render_template("pages/signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        account = get_db().execute(
            "SELECT name, email, password_hash, profile_image FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        if account is None or not check_password_hash(account["password_hash"], password):
            flash("Invalid email or password.", "error")
            return render_template("pages/login.html"), 401

        session["user_email"] = account["email"]
        session["user_name"] = account["name"]
        session["profile_image"] = account["profile_image"]
        flash("Logged in successfully.", "success")
        return redirect(url_for("home.home"))

    return render_template("pages/login.html")


@auth_bp.route("/account/create", methods=["POST"])
@auth_bp.route("/create-account", methods=["POST"])
def account_create():
    data = request.get_json(silent=True) or request.form
    name = data.get("name") or data.get("username")
    email = data.get("email")
    password = data.get("password")

    created, message = create_account(name, email, password)
    if not created:
        if request.is_json:
            return {"success": False, "message": message}, 400
        flash(message, "error")
        return redirect(url_for("auth.signup"))

    if request.is_json:
        return {"success": True, "message": message}, 201

    session["user_email"] = email.strip().lower()
    session["user_name"] = name.strip()
    session["profile_image"] = None
    flash(message, "success")
    return redirect(url_for("home.home"))


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))