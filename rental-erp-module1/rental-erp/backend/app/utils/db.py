"""
Lightweight MySQL connection helper built on PyMySQL.

Every module's routes call get_db() to obtain a request-scoped
connection (stored on Flask's `g` object) and use DictCursor so
query results come back as dictionaries — ready to json.dumps
straight into API responses.
"""

import pymysql
import pymysql.cursors
from flask import g, current_app


def get_db():
    """Return a MySQL connection, reusing one per request context."""
    if "db" not in g:
        cfg = current_app.config
        g.db = pymysql.connect(
            host=cfg["DB_HOST"],
            port=cfg["DB_PORT"],
            user=cfg["DB_USER"],
            password=cfg["DB_PASSWORD"],
            database=cfg["DB_NAME"],
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
        )
    return g.db


def close_db(exception=None):
    """Close the request-scoped connection. Registered as a teardown handler."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_app(app):
    app.teardown_appcontext(close_db)
