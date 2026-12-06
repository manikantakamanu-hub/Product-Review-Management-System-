"""Product Review Management System - Flask application factory."""
import os

from flask import Flask, jsonify

from .models import db


def create_app(config=None):
    app = Flask(__name__)
    # SQLite by default; set DATABASE_URL for MySQL, e.g.
    # mysql+pymysql://user:password@localhost/prms
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///prms.db")
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    if config:
        app.config.update(config)

    db.init_app(app)

    from .routes import api

    app.register_blueprint(api)

    @app.get("/")
    def index():
        return jsonify({"name": "Product Review Management System", "api": "/api"})

    with app.app_context():
        db.create_all()
    return app
