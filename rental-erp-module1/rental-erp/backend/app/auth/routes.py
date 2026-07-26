"""
Authentication API.

Endpoints:
    POST /api/auth/login    -> issues access + refresh token
    POST /api/auth/refresh  -> exchanges a valid refresh token for a new access token
    POST /api/auth/logout   -> revokes the refresh token
    GET  /api/auth/me       -> returns the current authenticated user's profile
"""

from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, current_app, g
import bcrypt

from app.utils.db import get_db
from app.utils.jwt_utils import (
    create_access_token,
    create_refresh_token,
    hash_refresh_token,
)
from app.auth.decorators import login_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _log_audit(db, user_id, action_code, details=None):
    with db.cursor() as cur:
        cur.execute(
            """INSERT INTO audit_log (user_id, module_code, action_code, details, ip_address)
               VALUES (%s, 'auth', %s, %s, %s)""",
            (user_id, action_code, None, request.remote_addr),
        )
    db.commit()


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    identifier = (data.get("email") or data.get("employee_code") or "").strip()
    password = data.get("password") or ""

    if not identifier or not password:
        return jsonify({"success": False, "error": "Email/employee code and password are required"}), 400

    db = get_db()
    cfg = current_app.config
    with db.cursor() as cur:
        cur.execute(
            """SELECT u.user_id, u.employee_code, u.full_name, u.email, u.password_hash,
                      u.is_active, u.failed_login_count, u.locked_until, u.branch_id,
                      r.role_code
               FROM users u
               JOIN roles r ON r.role_id = u.role_id
               WHERE u.email = %s OR u.employee_code = %s
               LIMIT 1""",
            (identifier, identifier),
        )
        user = cur.fetchone()

    if not user:
        return jsonify({"success": False, "error": "Invalid credentials"}), 401

    if not user["is_active"]:
        return jsonify({"success": False, "error": "This account has been deactivated. Contact your administrator."}), 403

    if user["locked_until"] and user["locked_until"] > datetime.now():
        return jsonify({
            "success": False,
            "error": f"Account locked until {user['locked_until'].strftime('%H:%M:%S')} due to repeated failed attempts"
        }), 423

    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        with db.cursor() as cur:
            new_count = user["failed_login_count"] + 1
            lockout_sql = ""
            params = [new_count]
            if new_count >= cfg["MAX_FAILED_LOGIN_ATTEMPTS"]:
                lockout_sql = ", locked_until = DATE_ADD(NOW(), INTERVAL %s MINUTE)"
                params.append(cfg["LOCKOUT_MINUTES"])
            params.append(user["user_id"])
            cur.execute(
                f"UPDATE users SET failed_login_count = %s {lockout_sql} WHERE user_id = %s",
                params,
            )
        db.commit()
        return jsonify({"success": False, "error": "Invalid credentials"}), 401

    # --- success: reset failed attempts, record login, issue tokens ---
    user_payload = {
        "user_id": user["user_id"],
        "employee_code": user["employee_code"],
        "full_name": user["full_name"],
        "role_code": user["role_code"],
        "branch_id": user["branch_id"],
    }
    access_token = create_access_token(user_payload)
    raw_refresh, refresh_hash, expires_at = create_refresh_token()

    with db.cursor() as cur:
        cur.execute(
            """UPDATE users SET failed_login_count = 0, locked_until = NULL,
               last_login_at = NOW() WHERE user_id = %s""",
            (user["user_id"],),
        )
        cur.execute(
            """INSERT INTO refresh_tokens (user_id, token_hash, issued_at, expires_at, ip_address, user_agent)
               VALUES (%s, %s, NOW(), %s, %s, %s)""",
            (user["user_id"], refresh_hash, expires_at, request.remote_addr, request.headers.get("User-Agent", "")[:255]),
        )
    db.commit()
    _log_audit(db, user["user_id"], "login")

    return jsonify({
        "success": True,
        "access_token": access_token,
        "refresh_token": raw_refresh,
        "user": {
            "user_id": user["user_id"],
            "employee_code": user["employee_code"],
            "full_name": user["full_name"],
            "email": user["email"],
            "role": user["role_code"],
            "branch_id": user["branch_id"],
        }
    }), 200


@auth_bp.route("/refresh", methods=["POST"])
def refresh():
    data = request.get_json(silent=True) or {}
    raw_token = data.get("refresh_token")
    if not raw_token:
        return jsonify({"success": False, "error": "refresh_token is required"}), 400

    token_hash = hash_refresh_token(raw_token)
    db = get_db()
    with db.cursor() as cur:
        cur.execute(
            """SELECT rt.token_id, rt.user_id, rt.expires_at, rt.revoked_at,
                      u.employee_code, u.full_name, u.branch_id, u.is_active, r.role_code
               FROM refresh_tokens rt
               JOIN users u ON u.user_id = rt.user_id
               JOIN roles r ON r.role_id = u.role_id
               WHERE rt.token_hash = %s""",
            (token_hash,),
        )
        row = cur.fetchone()

    if not row or row["revoked_at"] is not None or row["expires_at"] < datetime.now():
        return jsonify({"success": False, "error": "Refresh token is invalid or expired, please log in again"}), 401

    if not row["is_active"]:
        return jsonify({"success": False, "error": "This account has been deactivated"}), 403

    new_access_token = create_access_token({
        "user_id": row["user_id"],
        "employee_code": row["employee_code"],
        "full_name": row["full_name"],
        "role_code": row["role_code"],
        "branch_id": row["branch_id"],
    })
    return jsonify({"success": True, "access_token": new_access_token}), 200


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    data = request.get_json(silent=True) or {}
    raw_token = data.get("refresh_token")
    db = get_db()
    if raw_token:
        token_hash = hash_refresh_token(raw_token)
        with db.cursor() as cur:
            cur.execute(
                "UPDATE refresh_tokens SET revoked_at = NOW() WHERE token_hash = %s",
                (token_hash,),
            )
        db.commit()
    _log_audit(db, g.current_user["user_id"], "logout")
    return jsonify({"success": True, "message": "Logged out"}), 200


@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    db = get_db()
    with db.cursor() as cur:
        cur.execute(
            """SELECT u.user_id, u.employee_code, u.full_name, u.email, u.mobile,
                      u.designation, r.role_code, r.role_name, b.branch_name, b.region
               FROM users u
               JOIN roles r ON r.role_id = u.role_id
               LEFT JOIN branches b ON b.branch_id = u.branch_id
               WHERE u.user_id = %s""",
            (g.current_user["user_id"],),
        )
        profile = cur.fetchone()
    return jsonify({"success": True, "user": profile}), 200
