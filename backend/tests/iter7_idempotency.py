# Iteration 7: manual idempotency check helper. usage: python iter7_idempotency.py <step>
import os, sys, asyncio, json
from dotenv import load_dotenv
load_dotenv('/app/backend/.env')
from motor.motor_asyncio import AsyncIOMotorClient
db = AsyncIOMotorClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
S = "welcome-to-berlin-a-city-full-of-history"
STATE = "/tmp/iter7_state.json"


async def main(step):
    if step == "edit":
        d = await db.articles.find_one({"slug": S}, {"_id": 0, "id": 1, "excerpt": 1})
        json.dump(d, open(STATE, "w"))
        await db.articles.update_one({"id": d["id"]}, {"$set": {"excerpt": "TEST_EDITED excerpt"}})
    elif step == "check":
        docs = await db.articles.find({"slug": S}, {"_id": 0, "id": 1, "excerpt": 1}).to_list(10)
        print("count", len(docs), docs)
        print("berlin titled", await db.articles.count_documents({"title": {"$regex": "Welcome to Berlin"}}))
    elif step == "restore":
        d = json.load(open(STATE))
        await db.articles.update_one({"id": d["id"]}, {"$set": {"excerpt": d["excerpt"], "slug": S}})
    elif step == "rename":
        d = json.load(open(STATE))
        await db.articles.update_one({"id": d["id"]}, {"$set": {"slug": "TEST_renamed-berlin"}})
    elif step == "cleanup_dup":
        d = json.load(open(STATE))
        r = await db.articles.delete_many({"slug": S, "id": {"$ne": d["id"]}})
        print("deleted dup", r.deleted_count)


asyncio.run(main(sys.argv[1]))
