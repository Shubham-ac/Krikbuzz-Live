
import jwt
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import request, jsonify, current_app
from database.connection import get_db_connection


def generate_token(user_id, role):
    payload = {
        "user_id": user_id,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=24)
    }

    return jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm="HS256"
    )


def token_required(required_role=None):
    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            auth_header = request.headers.get("Authorization")

            if not auth_header or not auth_header.startswith("Bearer "):
                return jsonify({
                    "error": "Authorization token is required"
                }), 401

            token = auth_header.split(" ", 1)[1]

            try:
                data = jwt.decode(
                    token,
                    current_app.config["JWT_SECRET_KEY"],
                    algorithms=["HS256"]
                )

                if required_role and data["role"] != required_role:
                    return jsonify({
                        "error": "Access denied"
                    }), 403

                request.user_id = data["user_id"]
                request.user_role = data["role"]

            except jwt.ExpiredSignatureError:
                return jsonify({"error": "Token expired"}), 401

            except jwt.InvalidTokenError:
                return jsonify({"error": "Invalid token"}), 401

            return function(*args, **kwargs)

        return wrapper

    return decorator