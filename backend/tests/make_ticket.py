import os, sys, requests
sys.path.insert(0, "/app/backend/tests")
from conftest import admin_user_id, _clerk_headers
r = requests.post("https://api.clerk.com/v1/sign_in_tokens", json={"user_id": admin_user_id(), "expires_in_seconds": 1800},
                  headers=_clerk_headers(), timeout=15)
r.raise_for_status()
print(r.json()["token"])
