
from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

from database.connection import get_db_connection
from utils.auth import generate_token

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({
            "error": "Name, email and password are required"
        }), 400

    if len(password) < 10:
        return jsonify({
            "error": "Password must contain at least 10 characters"
        }), 400

    if "@" not in email:
        return jsonify({
            "error": "Enter a valid email address"
        }), 400

    connection = get_db_connection()

    if connection is None:
        return jsonify({"error": "Database unavailable"}), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({
                "error": "Email already registered"
            }), 409

        password_hash = generate_password_hash(password)

        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash, role)
            VALUES (%s, %s, %s, 'fan')
            """,
            (name, email, password_hash)
        )

        user_id = cursor.lastrowid
        connection.commit()

        token = generate_token(user_id, "fan")

        return jsonify({
            "token": token,
            "user": {
                "id": user_id,
                "name": name,
                "email": email,
                "role": "fan"
            }
        }), 201

    except Exception:
        connection.rollback()
        return jsonify({"error": "Signup failed"}), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "error": "Email and password are required"
        }), 400

    connection = get_db_connection()

    if connection is None:
        return jsonify({"error": "Database unavailable"}), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, name, email, password_hash, role
            FROM users
            WHERE email = %s
            """,
            (email,)
        )

        user = cursor.fetchone()

        if not user or not check_password_hash(
            user["password_hash"], password
        ):
            return jsonify({
                "error": "Invalid email or password"
            }), 401

        token = generate_token(user["id"], user["role"])

        return jsonify({
            "token": token,
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "role": user["role"]
            }
        }), 200

    except Exception as error:
        print("LOGIN ERROR:", repr(error))
        return jsonify({"error": "Login failed"}), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()