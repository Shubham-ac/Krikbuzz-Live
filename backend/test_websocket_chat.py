
import websocket
import requests
import json
from getpass import getpass

BASE_URL = "http://127.0.0.1:5000"
MATCH_ID = "demo"

# Fan login
email = input("Fan Email: ")
password = getpass("Fan Password: ")

login = requests.post(
    f"{BASE_URL}/api/auth/login",
    json={"email": email, "password": password},
    timeout=15
)

if login.status_code != 200:
    print("Login Failed:", login.text)
    raise SystemExit

token = login.json()["token"]

headers = {
    "Authorization": f"Bearer {token}"
}

# Get latest ball sequence
response = requests.get(
    f"{BASE_URL}/api/matches/{MATCH_ID}/balls?since=0",
    timeout=15
)

if response.status_code != 200:
    print("Unable to get latest ball sequence")
    raise SystemExit

balls = response.json()["balls"]
last_seq = max((int(ball["seq"]) for ball in balls), default=0)

# Connect WebSocket
url = (
    f"ws://127.0.0.1:5000/ws"
    f"?matchId={MATCH_ID}&since={last_seq}"
)

try:
    print("\nConnecting WebSocket...")

    ws = websocket.create_connection(url, timeout=15)

    print("WebSocket Connected Successfully!")

    # Send chat through API
    chat_text = "Realtime chat test message"

    chat_response = requests.post(
        f"{BASE_URL}/api/matches/{MATCH_ID}/chat",
        headers=headers,
        json={"text": chat_text},
        timeout=30
    )

    print("Chat API Status:", chat_response.status_code)

    if chat_response.status_code != 201:
        print("Chat API Error:", chat_response.text)
        raise SystemExit

    # Wait for realtime chat message
    while True:
        data = json.loads(ws.recv())

        if data.get("type") == "chat":
            print("\nRealtime Chat Received!")
            print(json.dumps(data, indent=4))
            break

    ws.close()

except Exception as error:
    print("WebSocket Chat Error:", error)
