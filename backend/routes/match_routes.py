
import json

from groq import Groq
from flask import Blueprint, jsonify, request

from config import Config
from database.connection import get_db_connection
from utils.auth import token_required

from services.ball_simulator import simulate_one_ball


# Groq Client Initialization
groq_client = Groq(api_key=Config.GROQ_API_KEY)


# Blueprint Initialization
match_bp = Blueprint("matches", __name__)


# Get All Matches
@match_bp.route("/", methods=["GET"])
def get_matches():
    connection = get_db_connection()

    if connection is None:
        return jsonify({"error": "Database unavailable"}), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, title, status, innings, created_at
            FROM matches
            ORDER BY created_at DESC
        """)

        matches = cursor.fetchall()

        for match in matches:
            if match["created_at"]:
                match["created_at"] = match["created_at"].isoformat()

        return jsonify({"matches": matches}), 200

    except Exception:
        return jsonify({"error": "Could not fetch matches"}), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()


# Get Match Balls
@match_bp.route("/<match_id>/balls", methods=["GET"])
def get_match_balls(match_id):
    since_value = request.args.get("since", "0")

    try:
        since = int(since_value)
        if since < 0:
            raise ValueError
    except ValueError:
        return jsonify({
            "error": "since must be a non-negative integer"
        }), 400

    connection = get_db_connection()

    if connection is None:
        return jsonify({"error": "Database unavailable"}), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id FROM matches WHERE id = %s",
            (match_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Match not found"}), 404

        cursor.execute("""
            SELECT
                seq,
                innings,
                over_number,
                ball_number,
                runs,
                wickets,
                is_legal,
                commentary
            FROM balls
            WHERE match_id = %s AND seq > %s
            ORDER BY seq ASC
        """, (match_id, since))

        balls = cursor.fetchall()

        return jsonify({"balls": balls}), 200

    except Exception:
        return jsonify({"error": "Could not fetch balls"}), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()


# Get Match Score
@match_bp.route("/<match_id>/score", methods=["GET"])
def get_match_score(match_id):
    connection = get_db_connection()

    if connection is None:
        return jsonify({"error": "Database unavailable"}), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id FROM matches WHERE id = %s",
            (match_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Match not found"}), 404

        cursor.execute("""
            SELECT
                innings,
                COALESCE(SUM(runs), 0) AS total_runs,
                COALESCE(SUM(wickets), 0) AS total_wickets,
                COALESCE(SUM(is_legal), 0) AS legal_balls
            FROM balls
            WHERE match_id = %s
            GROUP BY innings
            ORDER BY innings
        """, (match_id,))

        innings_data = cursor.fetchall()

        cursor.execute("""
            SELECT COALESCE(MAX(seq), 0) AS last_seq
            FROM balls
            WHERE match_id = %s
        """, (match_id,))

        last_seq = int(cursor.fetchone()["last_seq"])

        scores = []

        for item in innings_data:
            legal_balls = int(item["legal_balls"])
            total_runs = int(item["total_runs"])

            overs = f"{legal_balls // 6}.{legal_balls % 6}"

            run_rate = (
                round(total_runs * 6 / legal_balls, 2)
                if legal_balls > 0 else 0
            )

            scores.append({
                "innings": item["innings"],
                "runs": total_runs,
                "wickets": int(item["total_wickets"]),
                "legal_balls": legal_balls,
                "overs": overs,
                "run_rate": run_rate
            })

        return jsonify({
            "match_id": match_id,
            "scores": scores,
            "last_seq": last_seq
        }), 200

    except Exception as error:
        print("Score API Error:", error)
        return jsonify({"error": "Could not calculate score"}), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()


# Submit Prediction
@match_bp.route("/<match_id>/predictions", methods=["POST"])
@token_required(required_role="fan")
def submit_prediction(match_id):
    data = request.get_json(silent=True) or {}

    innings = data.get("innings")
    over = data.get("over")
    bucket = data.get("bucket")

    # Validate input
    if (
        not isinstance(innings, int)
        or isinstance(innings, bool)
        or innings < 1
    ):
        return jsonify({"error": "Invalid innings"}), 400

    if (
        not isinstance(over, int)
        or isinstance(over, bool)
        or over < 1
    ):
        return jsonify({"error": "Invalid over"}), 400

    if bucket not in ["0-5", "6-10", "11+"]:
        return jsonify({"error": "Invalid prediction bucket"}), 400

    connection = get_db_connection()

    if connection is None:
        return jsonify({"error": "Database unavailable"}), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        # Check match
        cursor.execute(
            "SELECT id FROM matches WHERE id = %s",
            (match_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Match not found"}), 404

        # Check whether the over has already started
        cursor.execute("""
            SELECT COUNT(*) AS ball_count
            FROM balls
            WHERE match_id = %s
              AND innings = %s
              AND over_number = %s
        """, (match_id, innings, over))

        result = cursor.fetchone()

        if result["ball_count"] > 0:
            return jsonify({
                "error": "Prediction is locked. This over has started."
            }), 409

        # Save prediction
        cursor.execute("""
            INSERT INTO predictions
            (user_id, match_id, innings, over_number, bucket)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            request.user_id,
            match_id,
            innings,
            over,
            bucket
        ))

        connection.commit()

        return jsonify({
            "message": "Prediction submitted successfully",
            "prediction": {
                "innings": innings,
                "over": over,
                "bucket": bucket
            }
        }), 201

    except Exception as error:
        connection.rollback()

        if getattr(error, "errno", None) == 1062:
            return jsonify({
                "error": "You have already predicted for this over"
            }), 409

        print("Prediction Error:", error)

        return jsonify({
            "error": "Could not submit prediction"
        }), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()


# Get Leaderboard
@match_bp.route("/<match_id>/leaderboard", methods=["GET"])
def get_leaderboard(match_id):
    connection = get_db_connection()

    if connection is None:
        return jsonify({"error": "Database unavailable"}), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id FROM matches WHERE id = %s",
            (match_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Match not found"}), 404

        cursor.execute("""
            SELECT
                u.id AS user_id,
                u.name,
                COALESCE(SUM(p.points), 0) AS total_points,
                COUNT(p.id) AS predictions_count
            FROM users u
            INNER JOIN predictions p ON p.user_id = u.id
            WHERE p.match_id = %s
            GROUP BY u.id, u.name
            ORDER BY total_points DESC, u.name ASC
        """, (match_id,))

        leaderboard = cursor.fetchall()

        for rank, player in enumerate(leaderboard, start=1):
            player["rank"] = rank
            player["total_points"] = int(player["total_points"])
            player["predictions_count"] = int(
                player["predictions_count"]
            )

        return jsonify({
            "match_id": match_id,
            "leaderboard": leaderboard
        }), 200

    except Exception as error:
        print("Leaderboard Error:", error)
        return jsonify({
            "error": "Could not fetch leaderboard"
        }), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()


# Ask the Match
@match_bp.route("/<match_id>/ask", methods=["POST"])
@token_required(required_role="fan")
def ask_match(match_id):

    data = request.get_json(silent=True) or {}
    question = data.get("question", "").strip()

    if not question:
        return jsonify({"error": "Question is required"}), 400

    connection = get_db_connection()

    if connection is None:
        return jsonify({"error": "Database unavailable"}), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, title, status, innings
            FROM matches
            WHERE id = %s
        """, (match_id,))

        match = cursor.fetchone()

        if not match:
            return jsonify({"error": "Match not found"}), 404

        cursor.execute("""
            SELECT
                innings,
                COALESCE(SUM(runs), 0) AS total_runs,
                COALESCE(SUM(wickets), 0) AS total_wickets,
                COALESCE(SUM(is_legal), 0) AS legal_balls
            FROM balls
            WHERE match_id = %s
            GROUP BY innings
            ORDER BY innings
        """, (match_id,))

        scores = cursor.fetchall()

        cursor.execute("""
            SELECT
                seq,
                innings,
                over_number,
                ball_number,
                runs,
                wickets,
                is_legal,
                commentary
            FROM balls
            WHERE match_id = %s
            ORDER BY seq DESC
            LIMIT 12
        """, (match_id,))

        recent_balls = cursor.fetchall()

        match_context = {
            "match": match,
            "scores": scores,
            "recent_balls": recent_balls
        }

        prompt = f"""
You are Krikbuzz Live Match Assistant.

Answer the user's question using ONLY the stored match data below.

Rules:
1. Do not invent runs, wickets, overs, players or statistics.
2. If the requested information is not available, clearly say:
   "This information is not available in the stored match data."
3. Calculate statistics only from the provided ball records.
4. Give a short and clear answer.

Stored Match Data:
{json.dumps(match_context, default=str)}

User Question:
{question}
"""

        response = groq_client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_completion_tokens=300
        )

        answer = response.choices[0].message.content.strip()

        return jsonify({
            "answer": answer
        }), 200

    except Exception as error:
        print("Ask Match Error:", error)

        return jsonify({
            "error": "Could not answer the question"
        }), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()


# Admin Match Simulation
@match_bp.route("/<match_id>/simulate", methods=["POST"])
@token_required(required_role="admin")
def simulate_match(match_id):

    if match_id != "demo":
        return jsonify({"error": "Match not found"}), 404

    try:
        simulate_one_ball()

        return jsonify({
            "message": "Simulation triggered"
        }), 200

    except Exception as error:
        print("Simulation Error:", error)

        return jsonify({
            "error": "Could not trigger simulation"
        }), 500