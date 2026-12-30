from flask import Flask

from app import config
from app.clock import SystemClock
from app.db import init_db
from app.routes import bp as main_bp


def create_app(clock=None, config_overrides=None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        DB_PATH=str(config.DEFAULT_DB_PATH),
    )
    if config_overrides:
        app.config.update(config_overrides)

    app.extensions["clock"] = clock if clock is not None else SystemClock()
    init_db(app)
    app.register_blueprint(main_bp)
    return app
