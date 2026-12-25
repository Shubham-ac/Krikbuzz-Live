
import requests
from concurrent.futures import ThreadPoolExecutor
from getpass import getpass
import time

BASE_URL = "http://127.0.0.1:5000"

email = input("Enter Fan Email: ")
password = getpass("Enter Fan Password: ")

# Automatically login and obtain token
login_response = requests.post(
    f"{BASE_URL}/api/auth/login",
    json={
        "email": email,
        "password": password
    },
    timeout=15
)

print("Login Status:", login_response.status_code)

if login_response.status_code != 200:
    print("Login failed:", login_response.text)
    raise SystemExit

token = login_response.json()["token"]

headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

def send_message(number):
    try:
        response = requests.post(
            f"{BASE_URL}/api/matches/demo/chat",
            headers=headers,
            json={"text": f"Rate limit test message {number}"},
            timeout=30
        )
        return number, response.status_code

    except Exception as error:
        return number, "ERROR: " + str(error)


print("Waiting 11 seconds...")
time.sleep(11)

print("Sending 6 requests simultaneously...")

with ThreadPoolExecutor(max_workers=6) as executor:
    results = list(executor.map(send_message, range(1, 7)))

for number, status in results:
    print(f"Request {number}: HTTP {status}")