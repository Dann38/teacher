import os

import requests
from dotenv import load_dotenv

load_dotenv()

STORAGE_HOST = os.environ.get("STORAGE_HOST", "storage")
STORAGE_PORT = os.environ.get("STORAGE_PORT", "2103")
BASE_URL = f"http://{STORAGE_HOST}:{STORAGE_PORT}/api/storage/data"
TIMEOUT = 5


def _get(path, params=None):
    url = f"{BASE_URL}{path}"
    response = requests.get(url, params=params, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def get_users(username):
    data = _get("/users", params={"username": username, "with_password": "1"})
    return data.get("items", [])


def get_user(user_id):
    return _get(f"/users/{user_id}")
