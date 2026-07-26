"""
Application factory.

As each future module is generated (Customers, Contracts, Equipment,
Billing, Service, Dehire, Documents, Notifications, Reports, AI
Assistant, Settings) its blueprint gets registered here, following
the exact pattern used for `auth_bp` below.
"""

from flask import Flask, render_template
from flask_cors import CORS

from config.settings import Config
from app.utils import db as db_utils
from app.auth.routes import auth_bp


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    CORS(app, origins=app.config["CORS_ORIGINS"], supports_credentials=True)

    db_utils.init_app(app)

    # --- Blueprints ---
    app.register_blueprint(auth_bp)
    # Future: app.register_blueprint(customers_bp)
    # Future: app.register_blueprint(contracts_bp)
    # Future: app.register_blueprint(equipment_bp)
    # Future: app.register_blueprint(billing_bp)
    # ... etc, one per module.

    @app.route("/")
    def login_page():
        return render_template("login.html")

    @app.route("/health")
    def health():
        return {"success": True, "status": "ok", "module": "auth-foundation"}

    return app
