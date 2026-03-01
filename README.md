# Simple Global Message Board (MVP)

A minimal Flask + SQLite message board prototype with account signup/login and a shared global feed.

## Features

- Signup and login with hashed passwords
- Signup auto-logs the new user into the home feed
- Session-based authentication
- Two channels on home page:
  - `Message board` for text posts (newest first)
  - `Playlist` for title + description cards with direct replies
- Card creation via `+` button modal on the Playlist page
- Logged-in default landing page is `Playlist`
- Profile pages:
  - Your profile: username, message count, join date, editable bio
  - Other users: username + bio only
- Input validation and SQL parameterization

## Project Structure

```
simple-global-message-board/
├── app/
│   ├── __init__.py
│   ├── db.py
│   ├── auth/
│   │   └── routes.py
│   ├── messages/
│   │   └── routes.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── login.html
│   │   ├── signup.html
│   │   └── feed.html
│   └── static/
│       └── styles.css
├── run.py
├── requirements.txt
└── README.md
```

## Installation

1. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Run Locally

```bash
python run.py
```

The app will be available at `http://127.0.0.1:5000`.

## Database

- Database engine: SQLite
- DB file location: `instance/message_board.sqlite3`
- Tables:
  - `users`: `id`, `username` (unique), `password_hash`, `created_at`, `bio`
  - `messages`: `id`, `user_id`, `content`, `timestamp`
  - `cards`: `id`, `user_id`, `title`, `description`, `timestamp`
  - `card_replies`: `id`, `card_id`, `user_id`, `content`, `timestamp`

The tables are created automatically on startup.

## Security Notes

- Passwords are stored using Werkzeug password hashing.
- SQL injection is mitigated via parameterized queries.
- Templates rely on Jinja auto-escaping to reduce XSS risk.
- Message length and auth checks are enforced server-side.

## Future Expansion Readiness

The code is organized with blueprints (`auth`, `messages`) and centralized DB helpers to make it easier to add:

- private messages
- channels/groups
- role-based accounts
- file uploads
- websockets/notifications
