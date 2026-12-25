
import websocket
import json
import time

url = "ws://127.0.0.1:5000/ws?matchId=demo&since=0"

try:
    print("Connecting first time...")

    ws = websocket.create_connection(url, timeout=10)

    print("First Connection Successful!")

    last_seq = 0

    for i in range(3):
        message = json.loads(ws.recv())
        last_seq = message["seq"]

        print("First Connection Ball:", last_seq)

    ws.close()
    print("\nConnection Disconnected!")

    time.sleep(5)

    reconnect_url = (
        f"ws://127.0.0.1:5000/ws?matchId=demo&since={last_seq}"
    )

    print("\nReconnecting...")

    ws = websocket.create_connection(reconnect_url, timeout=10)

    print("Reconnection Successful!")

    for i in range(3):
        message = json.loads(ws.recv())
        print("Recovered Ball:", message["seq"])

    ws.close()

except Exception as error:
    print("Reconnection Error:", error)
