# debug_api.py
import requests
import sys

BASE_URL = "http://127.0.0.1:8000"

def test_api():
    print(f" Testing Backend at {BASE_URL}...\n")

    # 1. Test Root (GET)
    try:
        r = requests.get(f"{BASE_URL}/")
        print(f" Root Endpoint: {r.status_code} (Expected 200)")
    except requests.exceptions.ConnectionError:
        print(" CRITICAL: Could not connect to backend. Is uvicorn running?")
        sys.exit(1)


    try:
        payload = {"word_count": 5, "difficulty_preference": 1}
        r = requests.post(f"{BASE_URL}/api/sessions/start", json=payload)
        
        if r.status_code == 200:
            print(f" Start Session: 200 OK")
            print(f"   Session ID: {r.json().get('session_id')}")
        else:
            print(f" Start Session Failed: {r.status_code}")
            print(f"   Response: {r.text}")
    except Exception as e:
        print(f" Start Session Error: {e}")

    # 3. Test Stats (GET)
    try:
        r = requests.get(f"{BASE_URL}/api/stats/overview")
        if r.status_code == 200:
            print(f" Stats Overview: 200 OK")
        else:
            print(f" Stats Overview Failed: {r.status_code}")
            print(f"   Response: {r.text}")
    except Exception as e:
        print(f" Stats Error: {e}")

if __name__ == "__main__":
    test_api()