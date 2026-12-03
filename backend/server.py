import asyncio
import os
import re
import html
import logging
import uuid
from contextlib import suppress
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, APIRouter, Query, Depends, HTTPException, UploadFile, File, Response
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, EmailStr, Field
from pymongo import ASCENDING, DESCENDING, IndexModel, ReturnDocument
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

try:
    from backend.clerk_auth import clerk_router, require_user
    from backend.storage import APP_NAME, init_storage, put_object, get_object
except ModuleNotFoundError:
    from clerk_auth import clerk_router, require_user
    from storage import APP_NAME, init_storage, put_object, get_object

client = AsyncIOMotorClient(os.environ['MONGO_URL'])
db = client[os.environ['DB_NAME']]

INDEXES: dict[str, list[IndexModel]] = {
    "articles": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("slug", ASCENDING)], name="slug", unique=True),
        IndexModel([("category", ASCENDING), ("created_at", DESCENDING)], name="cat_created"),
        IndexModel([("created_at", DESCENDING)], name="created_desc"),
    ],
    "subscribers": [IndexModel([("email", ASCENDING)], name="email", unique=True)],
    "users": [IndexModel([("user_id", ASCENDING)], name="user_id", unique=True)],
    "files": [IndexModel([("storage_path", ASCENDING)], name="storage_path", unique=True)],
    "comments": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("article_id", ASCENDING), ("status", ASCENDING), ("created_at", ASCENDING)], name="article_status"),
        IndexModel([("status", ASCENDING), ("created_at", DESCENDING)], name="status_created"),
    ],
}

IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/webp": "webp"}
MAX_UPLOAD = 8 * 1024 * 1024

CATEGORIES = ["books", "cinema", "writing", "mind", "science", "travel", "misc"]


async def ensure_indexes() -> None:
    for collection, models in INDEXES.items():
        for model in models:
            try:
                await db[collection].create_indexes([model])
            except Exception as exc:
                logging.getLogger(__name__).error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ---------- Roles ----------
ROLES = ["admin", "member"]
DEFAULT_ROLE = "member"
RETIRED_ROLES = {}
RANK = {r: len(ROLES) - i for i, r in enumerate(ROLES)}
ENV = "live" if os.environ.get("CLERK_PUBLISHABLE_KEY", "").startswith("pk_live_") else "preview"
IN_ENV = {"env": {"$in": [ENV, None]}}


def effective_role(role) -> str:
    role = RETIRED_ROLES.get(role, role)
    return role if role in ROLES else DEFAULT_ROLE


def _is_admin_email(user_id: str) -> bool:
    admins = {e.strip().lower() for e in os.environ.get("ADMIN_EMAIL", "").split(",") if e.strip()}
    r = requests.get(f"https://api.clerk.com/v1/users/{user_id}", timeout=10,
                     headers={"Authorization": f"Bearer {os.environ['CLERK_SECRET_KEY']}", "User-Agent": "emergent-app"})
    r.raise_for_status()
    return any(e["email_address"].lower() in admins and (e.get("verification") or {}).get("status") == "verified"
               for e in r.json()["email_addresses"])


async def current_member(user: dict = Depends(require_user)) -> dict:
    uid = user["user_id"]
    member = await db.users.find_one({"user_id": uid}, {"_id": 0})
    if member is None or not member.get("role"):
        role = "admin" if await asyncio.to_thread(_is_admin_email, uid) else DEFAULT_ROLE
        await db.users.update_one({"user_id": uid, "role": {"$in": [None, ""]}}, {"$set": {"role": role}})
        member = await db.users.find_one_and_update({"user_id": uid}, {"$setOnInsert": {"user_id": uid, "role": role}},
                                                    upsert=True, projection={"_id": 0}, return_document=ReturnDocument.AFTER)
    if member.get("env") != ENV:
        await db.users.update_one({"user_id": uid}, {"$set": {"env": ENV}})
    return {**member, "env": ENV, "role": effective_role(member["role"])}


def require_role(*roles: str):
    async def check(member: dict = Depends(current_member)) -> dict:
        if member["role"] not in roles:
            raise HTTPException(status_code=403, detail="Not allowed")
        return member
    return check

# ---------- Models ----------
class ArticleIn(BaseModel):
    title: str
    excerpt: str = ""
    content: str
    category: str
    cover_image: str = ""
    author: str = "Moonlit Archive"
    featured: bool = False
    status: str = "published"


class Article(ArticleIn):
    id: str
    slug: str
    created_at: str
    updated_at: str
    reading_time: int = 1

    @classmethod
    def from_mongo(cls, doc: dict) -> "Article":
        doc = {k: v for k, v in doc.items() if k != "_id"}
        return cls(**doc)


class SubscribeIn(BaseModel):
    email: EmailStr


class RoleIn(BaseModel):
    role: str


class CommentIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    text: str = Field(min_length=1, max_length=2000)


class CommentStatusIn(BaseModel):
    status: str


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", html.unescape(text).lower()).strip("-")
    return s[:80] or uuid.uuid4().hex[:8]


def plain_text(content: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", content))).strip()


def reading_time(content: str) -> int:
    words = len(plain_text(content).split())
    return max(1, round(words / 200))


PUBLISHED = {"status": {"$in": ["published", None]}}
LIST_FIELDS = {"_id": 0, "content": 0, "content_text": 0}


async def unique_slug(title: str, exclude_id: Optional[str] = None) -> str:
    base = slugify(title)
    slug, n = base, 2
    while await db.articles.find_one({"slug": slug, "id": {"$ne": exclude_id}}, {"_id": 1}):
        slug, n = f"{base}-{n}", n + 1
    return slug


def validate_category(cat: str):
    if cat not in CATEGORIES:
        raise HTTPException(status_code=400, detail="Invalid category")


def validate_status(status: str, content: str = ""):
    if status not in ("published", "draft"):
        raise HTTPException(status_code=400, detail="Invalid status")
    if status == "published" and not plain_text(content) and "<img" not in content:
        raise HTTPException(status_code=400, detail="Write some content before publishing")

# ---------- Public routes ----------
@api_router.get("/")
async def root():
    return {"message": "Moonlit Archive API"}


@api_router.get("/articles")
async def list_articles(category: Optional[str] = None, q: Optional[str] = None,
                        limit: int = Query(30, ge=1, le=100), skip: int = Query(0, ge=0)):
    query: dict = {**PUBLISHED}
    if category:
        query["category"] = category
    if q:
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        query["$or"] = [{"title": rx}, {"excerpt": rx}, {"content_text": rx}]
    total = await db.articles.count_documents(query)
    docs = await db.articles.find(query, LIST_FIELDS).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    return {"total": total, "items": docs}


@api_router.get("/articles/{slug}", response_model=Article)
async def get_article(slug: str):
    doc = await db.articles.find_one({"slug": slug, **PUBLISHED}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Article not found")
    return Article.from_mongo(doc)


@api_router.post("/subscribe")
async def subscribe(body: SubscribeIn):
    await db.subscribers.update_one({"email": body.email.lower()},
                                    {"$setOnInsert": {"email": body.email.lower(), "created_at": datetime.now(timezone.utc).isoformat()}},
                                    upsert=True)
    return {"ok": True}

@api_router.get("/files/{path:path}")
async def get_file(path: str):
    record = await db.files.find_one({"storage_path": path, "is_deleted": False}, {"_id": 0})
    if not record:
        raise HTTPException(status_code=404, detail="File not found")
    data, _ = await asyncio.to_thread(get_object, path)
    return Response(content=data, media_type=record["content_type"], headers={"Cache-Control": "public, max-age=31536000"})


@api_router.get("/articles/{slug}/comments")
async def article_comments(slug: str):
    art = await db.articles.find_one({"slug": slug, **PUBLISHED}, {"_id": 0, "id": 1})
    if not art:
        raise HTTPException(status_code=404, detail="Article not found")
    return await db.comments.find({"article_id": art["id"], "status": "approved"},
                                  {"_id": 0, "id": 1, "name": 1, "text": 1, "created_at": 1}).sort("created_at", 1).to_list(500)


@api_router.post("/articles/{slug}/comments")
async def add_comment(slug: str, body: CommentIn):
    art = await db.articles.find_one({"slug": slug, **PUBLISHED}, {"_id": 0, "id": 1, "title": 1})
    if not art:
        raise HTTPException(status_code=404, detail="Article not found")
    doc = {"id": str(uuid.uuid4()), "article_id": art["id"], "article_slug": slug, "article_title": art["title"],
           "name": body.name.strip(), "text": body.text.strip(), "status": "pending",
           "created_at": datetime.now(timezone.utc).isoformat()}
    await db.comments.insert_one(doc)
    return {"ok": True, "status": "pending"}

# ---------- Auth/admin routes ----------
@api_router.post("/upload")
async def upload_image(file: UploadFile = File(...), admin: dict = Depends(require_role("admin"))):
    ext = IMAGE_TYPES.get(file.content_type or "")
    if not ext:
        raise HTTPException(status_code=400, detail="Only JPG, PNG, GIF or WEBP images")
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(status_code=400, detail="Image too large (max 8 MB)")
    result = await asyncio.to_thread(put_object, f"{APP_NAME}/uploads/{uuid.uuid4()}.{ext}", data, file.content_type)
    await db.files.insert_one({"id": str(uuid.uuid4()), "storage_path": result["path"], "original_filename": file.filename,
                               "content_type": file.content_type, "size": result.get("size", len(data)), "is_deleted": False,
                               "created_at": datetime.now(timezone.utc).isoformat()})
    return {"url": f"/api/files/{result['path']}"}


@api_router.get("/comments")
async def list_comments(status: str = "pending", admin: dict = Depends(require_role("admin"))):
    return await db.comments.find({"status": status}, {"_id": 0}).sort("created_at", -1).to_list(500)


@api_router.patch("/comments/{comment_id}")
async def set_comment_status(comment_id: str, body: CommentStatusIn, admin: dict = Depends(require_role("admin"))):
    if body.status not in ("approved", "rejected", "pending"):
        raise HTTPException(status_code=400, detail="Invalid status")
    if (await db.comments.update_one({"id": comment_id, "status": {"$ne": "deleted"}}, {"$set": {"status": body.status}})).matched_count == 0:
        raise HTTPException(status_code=404, detail="Not found")
    return {"ok": True}


@api_router.get("/me")
async def me(member: dict = Depends(current_member)):
    return {"user_id": member["user_id"], "role": member["role"]}


@api_router.get("/admin/articles")
async def admin_list_articles(admin: dict = Depends(require_role("admin"))):
    return await db.articles.find({}, LIST_FIELDS).sort("created_at", -1).to_list(1000)


@api_router.get("/admin/articles/{article_id}", response_model=Article)
async def admin_get_article(article_id: str, admin: dict = Depends(require_role("admin"))):
    doc = await db.articles.find_one({"id": article_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
    return Article.from_mongo(doc)


@api_router.post("/articles", response_model=Article)
async def create_article(body: ArticleIn, admin: dict = Depends(require_role("admin"))):
    validate_category(body.category)
    validate_status(body.status, body.content)
    now = datetime.now(timezone.utc).isoformat()
    art = Article(**body.model_dump(), id=str(uuid.uuid4()), slug=await unique_slug(body.title),
                  created_at=now, updated_at=now, reading_time=reading_time(body.content))
    await db.articles.insert_one({**art.model_dump(), "content_text": plain_text(body.content)})
    return art


@api_router.put("/articles/{article_id}", response_model=Article)
async def update_article(article_id: str, body: ArticleIn, admin: dict = Depends(require_role("admin"))):
    validate_category(body.category)
    validate_status(body.status, body.content)
    existing = await db.articles.find_one({"id": article_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Not found")
    now = datetime.now(timezone.utc).isoformat()
    update = {**body.model_dump(), "updated_at": now, "reading_time": reading_time(body.content),
              "content_text": plain_text(body.content)}
    if existing.get("status") == "draft" and body.status == "published":
        update["created_at"] = now
    if body.title != existing["title"]:
        update["slug"] = await unique_slug(body.title, article_id)
    doc = await db.articles.find_one_and_update({"id": article_id}, {"$set": update},
                                                projection={"_id": 0}, return_document=ReturnDocument.AFTER)
    return Article.from_mongo(doc)


@api_router.delete("/articles/{article_id}")
async def delete_article(article_id: str, admin: dict = Depends(require_role("admin"))):
    if (await db.articles.count_documents({"id": article_id}) == 0):
        raise HTTPException(status_code=404, detail="Not found")
    await db.articles.delete_one({"id": article_id})
    await db.comments.update_many({"article_id": article_id}, {"$set": {"status": "deleted"}})
    return {"ok": True}


@api_router.get("/subscribers")
async def list_subscribers(admin: dict = Depends(require_role("admin"))):
    return await db.subscribers.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)


@api_router.get("/users")
async def list_users(admin: dict = Depends(require_role("admin"))):
    people = await db.users.find(IN_ENV, {"_id": 0}).to_list(1000)
    return {"roles": [r for r in ROLES if RANK[r] <= RANK[admin["role"]]],
            "users": [{**p, "role": effective_role(p.get("role"))} for p in people]}


@api_router.patch("/users/{user_id}/role")
async def set_role(user_id: str, body: RoleIn, admin: dict = Depends(require_role("admin"))):
    if body.role not in ROLES or RANK[body.role] > RANK[admin["role"]]:
        raise HTTPException(status_code=403, detail="Not allowed")
    target = await db.users.find_one({"user_id": user_id, **IN_ENV}, {"_id": 0})
    if target is None:
        raise HTTPException(status_code=404, detail="Not found")
    if (effective_role(target.get("role")) == "admin" and body.role != "admin"
            and await db.users.count_documents({"role": "admin", **IN_ENV}) <= 1):
        raise HTTPException(status_code=409, detail="Keep at least one admin")
    await db.users.update_one({"user_id": user_id}, {"$set": {"role": body.role}})
    return {"user_id": user_id, "role": body.role}

# ---------- Seed ----------
WP = "https://moonlitarchive.wordpress.com/wp-content/uploads/2026/11"
MASTER_COVER = "https://customer-assets-gfyr7b9c.emergentagent.net/job_blog-recenti--12nsacfj/artifacts/0bbb51b07279ac9a_il%20maestro%20e%20margherita.jpg"
WP_HOST = "moonlitarchive.wordpress.com"
WP_FIGURE = re.compile(r"<figure[^>]*>(?:(?!</figure>).)*" + re.escape(WP_HOST) + r"(?:(?!</figure>).)*</figure>", re.S)


async def fix_dead_wp_images():
    # The old WordPress media is gone (HTTP 410): swap covers and drop dead inline figures.
    async for d in db.articles.find({"$or": [{"cover_image": {"$regex": re.escape(WP_HOST)}}, {"content": {"$regex": re.escape(WP_HOST)}}]}, {"_id": 0}):
        content = WP_FIGURE.sub("", d["content"])
        cover = d["cover_image"]
        if WP_HOST in cover:
            cover = MASTER_COVER if "master" in d["slug"] else ""
        await db.articles.update_one({"id": d["id"]}, {"$set": {"cover_image": cover, "content": content, "content_text": plain_text(content)}})


SEED = [
    {
        "title": "The Master and Margarita: A Journey Between Magic, Faith and Madness",
        "excerpt": "Some books are read, others are experienced. Mikhail Bulgakov's The Master and Margarita belongs to the latter: a mysterious, whimsical and deeply human novel.",
        "content_file": "seed_master_margarita.html",
        "category": "books", "cover_image": MASTER_COVER, "featured": True,
        "created_at": "2026-11-18T14:25:50+00:00",
    },
    {
        "title": "Why Some Films Stay With Us Long After the Credits Roll",
        "excerpt": "A quiet reflection on the scenes, soundtracks and silences that keep living in our memory long after the screen goes dark.",
        "content": "<p>There are films we watch, and films that watch us back. Long after the last scene fades, a single image or a line of dialogue keeps returning, like a melody we can't stop humming.</p><h2>The power of a single frame</h2><p>Cinema has a unique way of turning light, music and silence into emotion. Sometimes it is not the plot that stays with us, but a colour, a glance, the rhythm of a scene.</p><p>In this archive I will collect those moments: the frames that changed the way I see stories.</p>",
        "category": "cinema", "cover_image": "https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=1200&q=80",
        "created_at": "2026-11-12T10:00:00+00:00",
    },
    {
        "title": "Notes From a Rainy Afternoon",
        "excerpt": "Fragments, half-finished sentences and little thoughts written by the window while the city slowly turned grey.",
        "content": "<p>The rain started just after lunch. I made tea, opened a notebook, and let the words come without forcing them.</p><p>Writing, for me, is a way of collecting moments before they disappear. A smell, a sound, the way the light falls on a page.</p><p>These are the notes I gathered that afternoon: imperfect, honest, and a little bit sleepy.</p>",
        "category": "writing", "cover_image": "https://images.unsplash.com/photo-1455390582262-044cdead277a?w=1200&q=80",
        "created_at": "2026-11-08T09:00:00+00:00",
    },
    {
        "title": "The Quiet Psychology of Nostalgia",
        "excerpt": "Why do we long for places and moments we can never return to? A small exploration of nostalgia and the human mind.",
        "content": "<p>Nostalgia is a strange feeling: sweet and painful at the same time. Psychologists describe it as a self-relevant, social emotion that helps us find meaning and continuity in our lives.</p><h2>Memory as a shelter</h2><p>When the present feels uncertain, the mind often turns to the past, building a shelter made of familiar songs, smells and faces.</p><p>Perhaps nostalgia is not about going back, but about remembering who we are.</p>",
        "category": "mind", "cover_image": "https://images.unsplash.com/photo-1506126613408-eca07ce68773?w=1200&q=80",
        "created_at": "2026-11-03T18:00:00+00:00",
    },
]


async def seed_articles():
    await fix_dead_wp_images()
    if await db.articles.count_documents({}) > 0:
        return
    for s in SEED:
        s = dict(s)
        content = WP_FIGURE.sub("", (ROOT_DIR / s.pop("content_file")).read_text()) if "content_file" in s else s.pop("content")
        art = Article(title=s["title"], excerpt=s["excerpt"], content=content, category=s["category"],
                      cover_image=s["cover_image"], featured=s.get("featured", False), id=str(uuid.uuid4()),
                      slug=slugify(s["title"]), created_at=s["created_at"], updated_at=s["created_at"],
                      reading_time=reading_time(content))
        await db.articles.insert_one(art.model_dump())


app.include_router(api_router)
app.include_router(clerk_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')


@app.on_event("startup")
async def startup():
    app.state.index_task = asyncio.create_task(ensure_indexes())
    await seed_articles()
    article_ids = await db.articles.distinct("id")
    async for d in db.articles.find({"content_text": {"$exists": False}}, {"_id": 0, "id": 1, "content": 1}):
        await db.articles.update_one({"id": d["id"]}, {"$set": {"content_text": plain_text(d["content"])}})
    await db.comments.update_many({"article_id": {"$nin": article_ids}, "status": {"$ne": "deleted"}}, {"$set": {"status": "deleted"}})
    for old, new in RETIRED_ROLES.items():
        await db.users.update_many({"role": old}, {"$set": {"role": new}})
    try:
        await asyncio.to_thread(init_storage)
    except Exception as exc:
        logging.getLogger(__name__).error("Storage init failed: %s", exc)


@app.on_event("shutdown")
async def shutdown_db_client():
    app.state.index_task.cancel()
    with suppress(asyncio.CancelledError):
        await app.state.index_task
    client.close()
