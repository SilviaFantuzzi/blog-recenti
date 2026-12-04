# Iteration 8: bundled post auto-update helper. usage: python iter8_autoupdate.py backup|check|admin_edit|restore
import os, sys, asyncio, json, shutil
from dotenv import load_dotenv
load_dotenv('/app/backend/.env')
from motor.motor_asyncio import AsyncIOMotorClient
db = AsyncIOMotorClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
S = "welcome-to-berlin-a-city-full-of-history"
MD = f"/app/backend/seed_posts/{S}.md"
BK = "/tmp/iter8_backup.json"


async def main(step):
    if step == "backup":
        art = await db.articles.find_one({"slug": S}, {"_id": 0})
        seed = await db.bundled_seeds.find_one({"slug": S}, {"_id": 0})
        json.dump({"art": art, "seed": seed}, open(BK, "w"))
        shutil.copy(MD, "/tmp/iter8_seed.md")
    elif step == "check":
        docs = await db.articles.find({"slug": S}, {"_id": 0, "updated_at": 1, "content": 1}).to_list(10)
        print("count", len(docs), [(d["updated_at"], "TESTMARK" in d["content"], "TESTMARK2" in d["content"]) for d in docs])
        print("seed", await db.bundled_seeds.find_one({"slug": S}, {"_id": 0}))
    elif step == "admin_edit":
        await db.articles.update_one({"slug": S}, {"$set": {"updated_at": "2026-12-05T00:00:00+00:00"}})
    elif step == "restore":
        b = json.load(open(BK))
        shutil.copy("/tmp/iter8_seed.md", MD)
        await db.articles.replace_one({"id": b["art"]["id"]}, b["art"])
        await db.bundled_seeds.replace_one({"slug": S}, b["seed"])


asyncio.run(main(sys.argv[1]))
