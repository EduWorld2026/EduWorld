import os

from flask import Flask

from .auth.routes import auth_bp
from .db import close_db
from .db import init_db
from .messages.routes import messages_bp


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)

    default_secret = os.environ.get("SECRET_KEY", "dev-change-me")
    app.config.from_mapping(
        SECRET_KEY=default_secret,
        DATABASE=os.path.join(app.instance_path, "message_board.sqlite3"),
    )

    if test_config is not None:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    app.register_blueprint(auth_bp)
    app.register_blueprint(messages_bp)
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()

    return app
