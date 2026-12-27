
import queue
import random
import threading
import time

from services.websocket_service import (
    broadcast_ball,
    broadcast_commentary
)
from services.ai_commentary_service import generate_ball_commentary
from database.connection import get_db_connection

_simulator_started = False
_simulator_lock = threading.Lock()
commentary_queue = queue.Queue()


def generate_and_save_commentary(ball):
    commentary = generate_ball_commentary(ball)

    connection = get_db_connection()

    if connection is None:
        print("AI Commentary: Database unavailable")
        return

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE balls
            SET commentary = %s
            WHERE match_id = %s AND seq = %s
        """, (
            commentary,
            "demo",
            ball["seq"]
        ))

        connection.commit()
        print("COMMENTARY SAVED:", ball["seq"], commentary)

        broadcast_commentary(
            "demo",
            ball["seq"],
            commentary
        )

    except Exception as error:
        print("Commentary Save Error:", error)

        try:
            connection.rollback()
        except Exception as rollback_error:
            print("Commentary Rollback Error:", rollback_error)

    finally:
        if cursor:
            try:
                cursor.close()
            except Exception as close_error:
                print("Commentary Cursor Close Error:", close_error)

        try:
            connection.close()
        except Exception as close_error:
            print("Commentary Connection Close Error:", close_error)


def commentary_worker():
    while True:
        ball = commentary_queue.get()

        try:
            generate_and_save_commentary(ball)

        except Exception as error:
            print("Commentary Worker Error:", error)

        finally:
            commentary_queue.task_done()


def simulate_one_ball():
    connection = get_db_connection()

    if connection is None:
        print("Simulator: Database connection unavailable")
        return

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id FROM matches WHERE id = %s",
            ("demo",)
        )

        if not cursor.fetchone():
            print("Simulator: Demo match not found")
            return

        cursor.execute("""
            SELECT
                COALESCE(MAX(seq), 0) AS last_seq,
                COALESCE(SUM(is_legal), 0) AS legal_balls
            FROM balls
            WHERE match_id = %s
        """, ("demo",))

        state = cursor.fetchone()

        next_seq = state["last_seq"] + 1
        legal_balls = state["legal_balls"]

        runs = random.choices(
            [0, 1, 2, 3, 4, 6],
            weights=[30, 30, 15, 3, 15, 7]
        )[0]

        wicket = 1 if random.random() < 0.06 else 0
        is_legal = random.random() >= 0.04

        over_number = (legal_balls // 6) + 1
        ball_number = (legal_balls % 6) + 1

        cursor.execute("""
            INSERT INTO balls (
                match_id, seq, innings, over_number,
                ball_number, runs, wickets, is_legal, commentary
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            "demo",
            next_seq,
            1,
            over_number,
            ball_number,
            runs,
            wicket,
            is_legal,
            ""
        ))

        if is_legal and ball_number == 6:

            cursor.execute("""
                SELECT COALESCE(SUM(runs), 0) AS total_runs
                FROM balls
                WHERE match_id = %s
                  AND innings = %s
                  AND over_number = %s
            """, ("demo", 1, over_number))

            actual_runs = cursor.fetchone()["total_runs"]

            if actual_runs <= 5:
                actual_bucket = "0-5"
            elif actual_runs <= 10:
                actual_bucket = "6-10"
            else:
                actual_bucket = "11+"

            bucket_order = ["0-5", "6-10", "11+"]

            cursor.execute("""
                SELECT id, bucket
                FROM predictions
                WHERE match_id = %s
                  AND innings = %s
                  AND over_number = %s
            """, ("demo", 1, over_number))

            predictions = cursor.fetchall()

            for prediction in predictions:
                difference = abs(
                    bucket_order.index(prediction["bucket"])
                    - bucket_order.index(actual_bucket)
                )

                points = 10 if difference == 0 else (
                    3 if difference == 1 else 0
                )

                cursor.execute("""
                    UPDATE predictions
                    SET points = %s
                    WHERE id = %s
                """, (points, prediction["id"]))

        connection.commit()

        ball_data = {
            "seq": next_seq,
            "innings": 1,
            "over_number": over_number,
            "ball_number": ball_number,
            "runs": runs,
            "wickets": wicket,
            "is_legal": is_legal
        }

        broadcast_ball("demo", {
            **ball_data,
            "commentary": ""
        })

        commentary_queue.put(ball_data)

        print(
            f"New ball: seq={next_seq}, "
            f"over={over_number}.{ball_number}, "
            f"runs={runs}, wicket={wicket}"
        )

    except Exception as error:
        print("Ball Simulator Error:", error)

        try:
            connection.rollback()
        except Exception as rollback_error:
            print("Rollback Error:", rollback_error)

    finally:
        if cursor:
            try:
                cursor.close()
            except Exception as close_error:
                print("Simulator Cursor Close Error:", close_error)

        try:
            connection.close()
        except Exception as close_error:
            print("Simulator Connection Close Error:", close_error)


def _simulator_loop():
    interval = 3

    while True:
        start_time = time.monotonic()

        try:
            simulate_one_ball()

        except Exception as error:
            print("Simulator Loop Error:", error)

        elapsed = time.monotonic() - start_time

        print("Time:", time.strftime("%H:%M:%S"))

        time.sleep(max(0, interval - elapsed))


def start_ball_simulator():
    global _simulator_started

    with _simulator_lock:
        if _simulator_started:
            return

        threading.Thread(
            target=commentary_worker,
            daemon=True,
            name="krikbuzz-commentary-worker"
        ).start()

        thread = threading.Thread(
            target=_simulator_loop,
            daemon=True,
            name="krikbuzz-ball-simulator"
        )

        thread.start()
        _simulator_started = True

        print("Krikbuzz Ball Simulator started.")
