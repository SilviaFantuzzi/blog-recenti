# Shared fixtures: BASE_URL, Clerk admin session token
import os
import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
CLERK = "https://api.clerk.com/v1"
ADMIN_EMAIL = "admin+clerk_test@example.com"


def _clerk_headers():
    return {"Authorization": f"Bearer {os.environ['CLERK_SECRET_KEY']}", "User-Agent": "emergent-test"}


def admin_user_id():
    r = requests.get(f"{CLERK}/users", params={"email_address": ADMIN_EMAIL}, headers=_clerk_headers(), timeout=15)
    r.raise_for_status()
    users = r.json()
    assert users, "test admin missing in Clerk"
    return users[0]["id"]


def admin_session_token():
    uid = admin_user_id()
    s = requests.post(f"{CLERK}/sessions", json={"user_id": uid}, headers=_clerk_headers(), timeout=15)
    s.raise_for_status()
    t = requests.post(f"{CLERK}/sessions/{s.json()['id']}/tokens", json={"expires_in_seconds": 3600},
                      headers=_clerk_headers(), timeout=15)
    t.raise_for_status()
    return t.json()["jwt"]


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture(scope="session")
def admin_headers():
    try:
        return {"Authorization": f"Bearer {admin_session_token()}"}
    except Exception as e:
        pytest.skip(f"Admin auth failed: {e}")
