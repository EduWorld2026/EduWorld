from collections import defaultdict

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.auth.routes import login_required
from app.db import get_db, utc_now_iso

messages_bp = Blueprint("messages", __name__)


def _render_channel_page(channel):
    db = get_db()
    messages = []
    cards = []
    replies_by_card = {}

    if channel == "board":
        messages = db.execute(
            """
            SELECT m.id, m.content, m.timestamp, u.username
            FROM messages m
            JOIN users u ON u.id = m.user_id
            ORDER BY m.timestamp DESC
            """
        ).fetchall()
        active_nav = "board"
    else:
        cards = db.execute(
            """
            SELECT c.id, c.title, c.description, c.timestamp, u.username
            FROM cards c
            JOIN users u ON u.id = c.user_id
            ORDER BY c.timestamp DESC
            """
        ).fetchall()

        if cards:
            reply_rows = db.execute(
                """
                SELECT r.id, r.card_id, r.content, r.timestamp, u.username
                FROM card_replies r
                JOIN users u ON u.id = r.user_id
                ORDER BY r.timestamp ASC
                """
            ).fetchall()
            grouped = defaultdict(list)
            for reply in reply_rows:
                grouped[reply["card_id"]].append(reply)
            replies_by_card = dict(grouped)
        active_nav = "playlist"

    return render_template(
        "feed.html",
        channel=channel,
        active_nav=active_nav,
        messages=messages,
        cards=cards,
        replies_by_card=replies_by_card,
        username=session.get("username", ""),
    )


@messages_bp.route("/", methods=["GET"])
def root():
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    return redirect(url_for("messages.playlist"))


@messages_bp.route("/playlist", methods=["GET"])
@login_required
def playlist():
    return _render_channel_page("cards")


@messages_bp.route("/message-board", methods=["GET"])
@login_required
def message_board():
    return _render_channel_page("board")


@messages_bp.route("/feed", methods=["GET"])
def feed_legacy():
    return redirect(url_for("messages.playlist"))


@messages_bp.route("/messages", methods=["POST"])
@login_required
def post_message():
    content = request.form.get("content", "").strip()

    if not content:
        flash("Message cannot be empty.")
        return redirect(url_for("messages.message_board"))

    if len(content) > 500:
        flash("Message must be 500 characters or fewer.")
        return redirect(url_for("messages.message_board"))

    db = get_db()
    db.execute(
        "INSERT INTO messages (user_id, content, timestamp) VALUES (?, ?, ?)",
        (session["user_id"], content, utc_now_iso()),
    )
    db.commit()

    return redirect(url_for("messages.message_board"))


@messages_bp.route("/cards", methods=["POST"])
@login_required
def create_card():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()

    if not title or not description:
        flash("Card title and description are required.")
        return redirect(url_for("messages.playlist"))

    if len(title) > 120:
        flash("Card title must be 120 characters or fewer.")
        return redirect(url_for("messages.playlist"))

    if len(description) > 1200:
        flash("Card description must be 1200 characters or fewer.")
        return redirect(url_for("messages.playlist"))

    db = get_db()
    db.execute(
        "INSERT INTO cards (user_id, title, description, timestamp) VALUES (?, ?, ?, ?)",
        (session["user_id"], title, description, utc_now_iso()),
    )
    db.commit()

    return redirect(url_for("messages.playlist"))


@messages_bp.route("/cards/<int:card_id>/replies", methods=["POST"])
@login_required
def reply_to_card(card_id):
    content = request.form.get("content", "").strip()
    if not content:
        flash("Reply cannot be empty.")
        return redirect(url_for("messages.playlist"))

    if len(content) > 500:
        flash("Reply must be 500 characters or fewer.")
        return redirect(url_for("messages.playlist"))

    db = get_db()
    card_exists = db.execute("SELECT id FROM cards WHERE id = ?", (card_id,)).fetchone()
    if card_exists is None:
        abort(404)

    db.execute(
        """
        INSERT INTO card_replies (card_id, user_id, content, timestamp)
        VALUES (?, ?, ?, ?)
        """,
        (card_id, session["user_id"], content, utc_now_iso()),
    )
    db.commit()

    return redirect(url_for("messages.playlist"))


@messages_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard():
    db = get_db()
    stats = db.execute(
        """
        SELECT u.username, COUNT(m.id) AS message_count
        FROM users u
        LEFT JOIN messages m ON m.user_id = u.id
        WHERE u.id = ?
        GROUP BY u.id
        """,
        (session["user_id"],),
    ).fetchone()
    return render_template("dashboard.html", active_nav="dashboard", stats=stats)


@messages_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    db = get_db()
    user_id = session["user_id"]

    if request.method == "POST":
        bio = request.form.get("bio", "").strip()
        if len(bio) > 800:
            flash("Bio must be 800 characters or fewer.")
            return redirect(url_for("messages.profile"))
        db.execute("UPDATE users SET bio = ? WHERE id = ?", (bio, user_id))
        db.commit()
        flash("Profile updated.")
        return redirect(url_for("messages.profile"))

    profile_row = db.execute(
        """
        SELECT u.username, u.created_at, u.bio, COUNT(m.id) AS message_count
        FROM users u
        LEFT JOIN messages m ON m.user_id = u.id
        WHERE u.id = ?
        GROUP BY u.id
        """,
        (user_id,),
    ).fetchone()

    return render_template("profile.html", active_nav="", profile=profile_row)


@messages_bp.route("/users/<username>", methods=["GET"])
@login_required
def public_profile(username):
    db = get_db()
    user = db.execute(
        "SELECT username, bio FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    if user is None:
        abort(404)

    return render_template("public_profile.html", active_nav="", user=user)
