from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_db, utc_now_iso

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user_id"):
        return redirect(url_for("messages.playlist"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        error = None
        if not username or not password:
            error = "Username and password are required."
        elif len(username) < 3 or len(username) > 32:
            error = "Username must be between 3 and 32 characters."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."

        if error is None:
            db = get_db()
            existing = db.execute(
                "SELECT id FROM users WHERE username = ?", (username,)
            ).fetchone()
            if existing:
                error = "Username already exists."
            else:
                # Use PBKDF2 explicitly for compatibility with Python builds
                # that do not expose hashlib.scrypt.
                password_hash = generate_password_hash(
                    password, method="pbkdf2:sha256"
                )
                db.execute(
                    """
                    INSERT INTO users (username, password_hash, created_at, bio)
                    VALUES (?, ?, ?, ?)
                    """,
                    (username, password_hash, utc_now_iso(), ""),
                )
                db.commit()
                user = db.execute(
                    "SELECT id, username FROM users WHERE username = ?",
                    (username,),
                ).fetchone()
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                return redirect(url_for("messages.playlist"))

        flash(error)

    return render_template("signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("messages.playlist"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid username or password.")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return redirect(url_for("messages.playlist"))

    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped_view
