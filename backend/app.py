import os
from flask_sock import Sock
from flask import Flask, jsonify, request
from flask_cors import CORS

from config import Config
from database.connection import get_db_connection

from routes.auth_routes import auth_bp
from routes.match_routes import match_bp
from routes.chat_routes import chat_bp

from services.ball_simulator import start_ball_simulator
from services.websocket_service import handle_websocket


# Flask Application Initialization
app = Flask(__name__)
app.config.from_object(Config)
app.config["SOCK_SERVER_OPTIONS"] = {
    "cors_allowed_origins": [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        os.getenv("FRONTEND_URL", "")
    ]
}
sock = Sock(app)


# CORS Configuration
CORS(app, resources={
    r"/api/*": {
        "origins": [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            os.getenv("FRONTEND_URL", "")
        ]
    }
})


# Blueprint Registration
app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(match_bp, url_prefix="/api/matches")
app.register_blueprint(chat_bp, url_prefix="/api/matches")


# Health Check API
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


# WebSocket Endpoint
@sock.route("/ws")
def websocket_endpoint(ws):
    return handle_websocket(ws, request)


# Database Health Check API
@app.route("/api/db-health", methods=["GET"])
def database_health():
    connection = get_db_connection()

    if connection is None:
        return jsonify({
            "status": "error",
            "message": "Database connection failed"
        }), 500

    try:
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")
        database_name = cursor.fetchone()[0]

        cursor.close()
        connection.close()

        return jsonify({
            "status": "success",
            "database": database_name
        }), 200

    except Exception as error:
        connection.close()
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# Application Entry Point
start_ball_simulator()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        threaded=True,
        use_reloader=False
    )