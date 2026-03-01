from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.auth.routes import login_required
from app.db import get_db, utc_now_iso

messages_bp = Blueprint("messages", __name__)


@messages_bp.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("messages.feed"))
    return redirect(url_for("auth.login"))


@messages_bp.route("/feed", methods=["GET"])
@login_required
def feed():
    db = get_db()
    rows = db.execute(
        """
        SELECT m.id, m.content, m.timestamp, u.username
        FROM messages m
        JOIN users u ON u.id = m.user_id
        ORDER BY m.timestamp DESC
        """
    ).fetchall()
    return render_template("feed.html", messages=rows, username=session.get("username", ""))


@messages_bp.route("/messages", methods=["POST"])
@login_required
def post_message():
    content = request.form.get("content", "").strip()

    if not content:
        flash("Message cannot be empty.")
        return redirect(url_for("messages.feed"))

    if len(content) > 500:
        flash("Message must be 500 characters or fewer.")
        return redirect(url_for("messages.feed"))

    db = get_db()
    db.execute(
        "INSERT INTO messages (user_id, content, timestamp) VALUES (?, ?, ?)",
        (session["user_id"], content, utc_now_iso()),
    )
    db.commit()

    return redirect(url_for("messages.feed"))
