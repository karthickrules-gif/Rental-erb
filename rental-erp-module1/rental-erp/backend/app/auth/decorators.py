"""
Route-protection decorators used across every module.

@login_required        -> any authenticated user, attaches request.user
@role_required(*roles) -> authenticated AND role in the allowed list

Usage in a later module (example, Contract Management):

    @contracts_bp.route("/api/contracts", methods=["POST"])
    @role_required("ADMIN", "SALES")
    def create_contract():
        ...
"""

from functools import wraps
from flask import request, jsonify, g
import jwt

from app.utils.jwt_utils import decode_access_token


def _extract_token():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return None


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        token = _extract_token()
        if not token:
            return jsonify({"success": False, "error": "Missing authentication token"}), 401
        try:
            payload = decode_access_token(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"success": False, "error": "Session expired, please log in again"}), 401
        except jwt.PyJWTError:
            return jsonify({"success": False, "error": "Invalid authentication token"}), 401

        # Attach the authenticated user's context to Flask's request-global `g`
        g.current_user = {
            "user_id": int(payload["sub"]),
            "employee_code": payload["employee_code"],
            "full_name": payload["full_name"],
            "role": payload["role"],
            "branch_id": payload["branch_id"],
        }
        return f(*args, **kwargs)
    return wrapper


def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        @login_required
        def wrapper(*args, **kwargs):
            if g.current_user["role"] not in allowed_roles:
                return jsonify({
                    "success": False,
                    "error": f"Role '{g.current_user['role']}' is not permitted to perform this action"
                }), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator
