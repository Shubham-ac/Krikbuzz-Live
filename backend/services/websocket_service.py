import json
import threading
import os

from simple_websocket import Server
from database.connection import get_db_connection


clients = {}
clients_lock = threading.Lock()


def get_balls_since(match_id, since):
    connection = get_db_connection()

    if connection is None:
        raise RuntimeError("Database unavailable")

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT seq, innings, over_number, ball_number,
                   runs, wickets, is_legal, commentary
            FROM balls
            WHERE match_id = %s AND seq > %s
            ORDER BY seq ASC
        """, (match_id, since))

        return cursor.fetchall()

    finally:
        if cursor:
            cursor.close()
        connection.close()


def broadcast_ball(match_id, ball):
    message = json.dumps({
        "type": "ball",
        **ball
    }, default=str)

    seq = int(ball["seq"])

    with clients_lock:
        match_clients = clients.get(match_id, {})

        for ws in list(match_clients):
            last_seq = match_clients[ws]

            if seq <= last_seq:
                continue

            try:
                ws.send(message)
                match_clients[ws] = seq

            except Exception:
                match_clients.pop(ws, None)


# AI Commentary broadcast
def broadcast_commentary(match_id, seq, commentary):
    message = json.dumps({
        "type": "commentary",
        "seq": seq,
        "commentary": commentary
    })

    with clients_lock:
        match_clients = clients.get(match_id, {})

        for ws in list(match_clients):
            try:
                ws.send(message)

            except Exception:
                match_clients.pop(ws, None)


# Realtime fan chat broadcast
def broadcast_chat(match_id, chat_message):
    message = json.dumps({
        "type": "chat",
        "data": chat_message
    }, default=str)

    with clients_lock:
        match_clients = clients.get(match_id, {})

        for ws in list(match_clients):
            try:
                ws.send(message)

            except Exception:
                match_clients.pop(ws, None)


def handle_websocket(request):
    origin = request.headers.get("Origin")

    allowed_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        os.getenv("FRONTEND_URL", "")
    ]

    if origin not in allowed_origins:
        print("WebSocket Origin rejected:", origin)
        return ""

    environ = request.environ.copy()
    environ.pop("HTTP_ORIGIN", None)

    ws = Server.accept(environ)

    if ws is None:
        return ""

    match_id = request.args.get("matchId", "demo")

    try:
        since = int(request.args.get("since", "0"))

        if since < 0:
            raise ValueError

        with clients_lock:
            missed_balls = get_balls_since(match_id, since)

            last_seq = since

            for ball in missed_balls:
                ws.send(json.dumps({
                    "type": "ball",
                    **ball
                }, default=str))

                last_seq = max(last_seq, int(ball["seq"]))

            clients.setdefault(match_id, {})[ws] = last_seq

        while True:
            ws.receive(timeout=30)

    except Exception as error:
        print("WebSocket disconnected:", error)

    finally:
        with clients_lock:
            clients.get(match_id, {}).pop(ws, None)

        ws.close()

    return ""