# Cleanup for iteration 5 UI test: deletes only the TEST post + TEST comment created in that run (by id)
import os, sys, asyncio, requests
sys.path.insert(0, "/app/backend/tests")
from conftest import admin_session_token
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
B = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
pid = open("/tmp/pid").read().strip()
slug = open("/tmp/slug").read().strip()
h = {"Authorization": f"Bearer {admin_session_token()}"}

pending = requests.get(f"{B}/api/comments", params={"status": "pending"}, headers=h, timeout=15).json()
mine = [c["id"] for c in pending if c.get("article_slug", c.get("slug")) == slug and c.get("name", "").startswith("TEST_")]
print("my comments", mine, [c.keys() for c in pending[:1]])


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    for cid in mine:
        print("del comment", (await db.comments.delete_one({"id": cid})).deleted_count)

asyncio.run(main())
r = requests.delete(f"{B}/api/articles/{pid}", headers=h, timeout=15)
print("delete post", r.status_code)
print("public get", requests.get(f"{B}/api/articles/{slug}", timeout=15).status_code)
items = requests.get(f"{B}/api/admin/articles", headers=h, timeout=15).json()
print("articles", len(items), "TEST_ left", [a["title"] for a in items if a["title"].startswith("TEST_")])
