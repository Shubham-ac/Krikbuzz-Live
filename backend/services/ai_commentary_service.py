
import time
import threading

from groq import Groq
from config import Config

groq_client = Groq(api_key=Config.GROQ_API_KEY)

commentary_lock = threading.Lock()
last_request_time = 0
quota_exhausted = False


def generate_ball_commentary(ball):
    global last_request_time, quota_exhausted

    with commentary_lock:

        if quota_exhausted:
            return "Commentary unavailable for this delivery."

        elapsed = time.time() - last_request_time

        if elapsed < 7:
            time.sleep(7 - elapsed)

        last_request_time = time.time()

        prompt = f"""
        Generate one short cricket commentary line.

        Runs: {ball['runs']}
        Wickets: {ball['wickets']}
        Over: {ball['over_number']}.{ball['ball_number']}
        Legal delivery: {ball['is_legal']}

        Rules:
        - Use only the provided data.
        - Do not invent player names or statistics.
        - Return only one short commentary sentence.
        """

        try:
            response = groq_client.chat.completions.create(
                model=Config.GROQ_MODEL,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_completion_tokens=300,
                timeout=20
            )

            commentary = response.choices[0].message.content

            print("AI RESPONSE:", commentary)

            return commentary.strip().replace("\n", " ")[:250]

        except Exception as error:
            print("AI Commentary Error:", error)

            if getattr(error, "status_code", None) == 429:
                quota_exhausted = True

            return "Commentary unavailable for this delivery."