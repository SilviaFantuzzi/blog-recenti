import asyncio
import hmac
import hashlib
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
from fastapi import FastAPI, APIRouter, Query, Depends, HTTPException, UploadFile, File, Response, Request, BackgroundTasks
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, EmailStr, Field
from pymongo import ASCENDING, DESCENDING, IndexModel, ReturnDocument
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

try:
    from backend.clerk_auth import clerk_router, require_user
    from backend.storage import APP_NAME, init_storage, put_object, get_object
    from backend import notion_sync as ns
    from backend import github_sync as gh
    from backend.email_service import send_email
except ModuleNotFoundError:
    from clerk_auth import clerk_router, require_user
    from storage import APP_NAME, init_storage, put_object, get_object
    import notion_sync as ns
    import github_sync as gh
    from email_service import send_email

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
    "cron_runs": [IndexModel([("run_id", ASCENDING)], name="run_id", unique=True)],
    "geocache": [IndexModel([("q", ASCENDING)], name="q", unique=True)],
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
    location: str = ""


class Article(ArticleIn):
    places: list = []
    lat: Optional[float] = None
    lng: Optional[float] = None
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


async def geocode(location: str) -> dict:
    q = location.strip()
    if not q:
        return {"lat": None, "lng": None}
    cached = await db.geocache.find_one({"q": q.lower()}, {"_id": 0})
    if cached:
        return {"lat": cached["lat"], "lng": cached["lng"]}
    await asyncio.sleep(1)
    try:
        async with ns.httpx.AsyncClient(timeout=15) as client:
            r = await client.get("https://nominatim.openstreetmap.org/search", params={"q": q, "format": "json", "limit": 1},
                                 headers={"User-Agent": "moonlit-archive-blog"})
        hit = (r.json() or [None])[0]
    except Exception:
        return {"lat": None, "lng": None}
    geo = {"lat": float(hit["lat"]), "lng": float(hit["lon"])} if hit else {"lat": None, "lng": None}
    await db.geocache.update_one({"q": q.lower()}, {"$set": {"q": q.lower(), **geo}}, upsert=True)
    return geo


PLACE_RX = re.compile(r"<h3[^>]*>((?:(?!</h3>).)*)</h3>((?:(?!<h[23][ >]).)*?)<p>\s*(?:<em>)?\s*Address:\s*(.*?)(?:</em>)?\s*</p>", re.S | re.I)


async def extract_places(content: str, location: str) -> list:
    places = []
    for name_html, body_html, addr_html in PLACE_RX.findall(content):
        name, addr = plain_text(name_html), plain_text(addr_html)
        img = re.search(r'<img[^>]*src="([^"]+)"', body_html)
        parts = [p.strip() for p in addr.split(",") if p.strip()]
        candidates = [f"{addr}, {location}"] + [f"{p}, {location}" for p in parts if re.search(r"\d", p)] + [f"{p}, {location}" for p in parts]
        geo = {"lat": None, "lng": None}
        for q in dict.fromkeys(candidates):
            geo = await geocode(q)
            if geo["lat"] is not None:
                break
        if geo["lat"] is not None:
            places.append({"name": name, "address": addr, "photo": html.unescape(img.group(1)) if img else "", **geo})
    return places


async def place_fields(content: str, location: str, category: str) -> dict:
    loc = await geocode(location) if category == "travel" else {"lat": None, "lng": None}
    places = await extract_places(content, location) if category == "travel" and location else []
    return {**loc, "places": places}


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
    g = await place_fields(body.content, body.location, body.category)
    art.lat, art.lng, art.places = g["lat"], g["lng"], g["places"]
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
              "content_text": plain_text(body.content), **(await place_fields(body.content, body.location, body.category))}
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


# ---------- Notion sync ----------
CAT_NAMES = {"books": "Books", "cinema": "Cinema", "writing": "The Writing Room", "mind": "Thoughts & Psychology",
             "science": "Scientific Curiosities", "travel": "Travel Journal", "misc": "The Miscellany"}
CAT_BY_NAME = {v.lower(): k for k, v in CAT_NAMES.items()}


class NotionIn(BaseModel):
    site_url: str = ""


def _notion_error(exc: Exception):
    raise HTTPException(status_code=502, detail=f"Notion error: {exc}")


async def _rehost(url: str) -> str:
    source_key = url.split("?")[0]
    known = await db.files.find_one({"source_key": source_key, "is_deleted": False}, {"_id": 0, "storage_path": 1})
    if known:
        return f"/api/files/{known['storage_path']}"
    async with ns.httpx.AsyncClient(timeout=60) as client:
        r = await client.get(url)
    r.raise_for_status()
    ctype = r.headers.get("content-type", "image/jpeg").split(";")[0]
    ext = IMAGE_TYPES.get(ctype, "jpg")
    result = await asyncio.to_thread(put_object, f"{APP_NAME}/uploads/{uuid.uuid4()}.{ext}", r.content, ctype)
    await db.files.insert_one({"id": str(uuid.uuid4()), "storage_path": result["path"], "original_filename": "notion-image", "source_key": source_key,
                               "content_type": ctype, "size": len(r.content), "is_deleted": False,
                               "created_at": datetime.now(timezone.utc).isoformat()})
    return f"/api/files/{result['path']}"


def _abs(url: str, site_url: str) -> str:
    return f"{site_url.rstrip('/')}{url}" if url.startswith("/") else url


def _article_props(a: dict, site_url: str) -> dict:
    props = {
        "Name": {"title": ns._rt(html.unescape(re.sub(r"<[^>]+>", "", a["title"])))},
        "Category": {"select": {"name": CAT_NAMES.get(a["category"], "Books")}},
        "Status": {"select": {"name": "Draft" if a.get("status") == "draft" else "Published"}},
        "Excerpt": {"rich_text": ns._rt(html.unescape(re.sub(r"<[^>]+>", "", a.get("excerpt") or "")))},
        "Author": {"rich_text": ns._rt(a.get("author") or "Moonlit Archive")},
        "Featured": {"checkbox": bool(a.get("featured"))},
    }
    if a.get("cover_image"):
        props["Cover"] = {"url": _abs(a["cover_image"], site_url)}
    return props


async def _export_article(a: dict, database_id: str, site_url: str) -> str:
    blocks = ns.html_to_blocks(a["content"], site_url.rstrip("/"))
    body = {"parent": {"database_id": database_id}, "properties": _article_props(a, site_url), "children": blocks[:100]}
    if a.get("cover_image"):
        body["cover"] = {"type": "external", "external": {"url": _abs(a["cover_image"], site_url)}}
    page = await ns.notion("POST", "/pages", json=body)
    for i in range(100, len(blocks), 100):
        await ns.notion("PATCH", f"/blocks/{page['id']}/children", json={"children": blocks[i:i + 100]})
    await db.articles.update_one({"id": a["id"]}, {"$set": {"notion_page_id": page["id"]}})
    return page["id"]


async def _create_parent_page() -> dict:
    body = {"properties": {"title": {"title": ns._rt("Moonlit Archive ☾ Blog")}}, "icon": {"type": "emoji", "emoji": "🌙"},
            "children": [{"object": "block", "type": "paragraph", "paragraph": {"rich_text": ns._rt(
                "Write and edit your blog posts in the Articles database below. Set Status to Published, then click "
                "'Sync from Notion' in your blog dashboard.")}}]}
    try:
        return await ns.notion("POST", "/pages", json={"parent": {"type": "workspace", "workspace": True}, **body})
    except ns.ConnectorError:
        found = await ns.notion("POST", "/search", json={"filter": {"property": "object", "value": "page"}, "page_size": 50})
        top = next((p for p in found["results"] if p.get("parent", {}).get("type") == "workspace"), None)
        if not top:
            raise
        return await ns.notion("POST", "/pages", json={"parent": {"page_id": top["id"]}, **body})


@api_router.get("/notion/status")
async def notion_status(admin: dict = Depends(require_role("admin"))):
    cfg = await db.settings.find_one({"key": "notion"}, {"_id": 0}) or {}
    return {"available": bool(os.environ.get("NOTION_CONNECTION_ID")), "connected": bool(cfg.get("database_id")),
            "page_url": cfg.get("page_url"), "last_sync": cfg.get("last_sync"), "last_result": cfg.get("last_result")}


@api_router.post("/notion/setup")
async def notion_setup(body: NotionIn, admin: dict = Depends(require_role("admin"))):
    cfg = await db.settings.find_one({"key": "notion"}, {"_id": 0})
    try:
        if not cfg:
            page = await _create_parent_page()
            dbase = await ns.notion("POST", "/databases", json={
                "parent": {"type": "page_id", "page_id": page["id"]}, "is_inline": True,
                "title": ns._rt("Articles"), "icon": {"type": "emoji", "emoji": "✒️"},
                "properties": {
                    "Name": {"title": {}},
                    "Category": {"select": {"options": [{"name": n} for n in CAT_NAMES.values()]}},
                    "Status": {"select": {"options": [{"name": "Published", "color": "green"}, {"name": "Draft", "color": "yellow"}]}},
                    "Excerpt": {"rich_text": {}}, "Author": {"rich_text": {}}, "Cover": {"url": {}}, "Featured": {"checkbox": {}},
                }})
            cfg = {"key": "notion", "database_id": dbase["id"], "page_url": page.get("url")}
            await db.settings.insert_one({**cfg})
        exported = 0
        async for a in db.articles.find({"notion_page_id": {"$exists": False}}, {"_id": 0}):
            await _export_article(a, cfg["database_id"], body.site_url)
            exported += 1
    except ns.ConnectorError as exc:
        _notion_error(exc)
    return {"ok": True, "exported": exported, "page_url": cfg.get("page_url")}


@api_router.post("/notion/sync")
async def notion_sync_now(admin: dict = Depends(require_role("admin"))):
    cfg = await db.settings.find_one({"key": "notion"}, {"_id": 0})
    if not cfg:
        raise HTTPException(status_code=400, detail="Connect Notion first")
    created = updated = skipped = 0
    try:
        rows, cursor = [], None
        while True:
            q = {"page_size": 100, **({"start_cursor": cursor} if cursor else {})}
            data = await ns.notion("POST", f"/databases/{cfg['database_id']}/query", json=q)
            rows += data["results"]
            if not data.get("has_more"):
                break
            cursor = data["next_cursor"]
        for row in rows:
            props = row["properties"]
            title = ns.prop_text(props, "Name")
            if not title or row.get("archived"):
                skipped += 1
                continue
            content = await ns.blocks_to_html(row["id"], _rehost)
            status = "draft" if ns.prop_text(props, "Status").lower() != "published" else "published"
            if status == "published" and not plain_text(content) and "<img" not in content:
                status = "draft"
            cover = ns.prop_text(props, "Cover")
            pc = row.get("cover") or {}
            if pc.get("type") == "file":
                cover = await _rehost(pc["file"]["url"])
            elif pc.get("type") == "external" and not cover:
                cover = pc["external"]["url"]
            existing = await db.articles.find_one({"notion_page_id": row["id"]}, {"_id": 0})
            if existing and existing.get("cover_image") and cover.endswith(existing["cover_image"]):
                cover = existing["cover_image"]
            fields = {"title": title, "excerpt": ns.prop_text(props, "Excerpt"), "content": content,
                      "category": CAT_BY_NAME.get(ns.prop_text(props, "Category").lower(), "misc"),
                      "cover_image": cover, "author": ns.prop_text(props, "Author") or "Moonlit Archive",
                      "featured": bool(ns.prop_text(props, "Featured")), "status": status,
                      "reading_time": reading_time(content), "content_text": plain_text(content),
                      "updated_at": datetime.now(timezone.utc).isoformat()}
            if existing:
                if existing["title"] != title:
                    fields["slug"] = await unique_slug(title, existing["id"])
                if existing.get("status") == "draft" and status == "published":
                    fields["created_at"] = fields["updated_at"]
                await db.articles.update_one({"id": existing["id"]}, {"$set": fields})
                updated += 1
            else:
                await db.articles.insert_one({**fields, "id": str(uuid.uuid4()), "slug": await unique_slug(title),
                                              "created_at": fields["updated_at"], "notion_page_id": row["id"]})
                created += 1
    except ns.ConnectorError as exc:
        _notion_error(exc)
    result = {"created": created, "updated": updated, "skipped": skipped}
    await db.settings.update_one({"key": "notion"}, {"$set": {"last_sync": datetime.now(timezone.utc).isoformat(), "last_result": result}})
    return result


# ---------- GitHub sync ----------
@api_router.get("/github/status")
async def github_status(admin: dict = Depends(require_role("admin"))):
    cfg = await db.settings.find_one({"key": "github"}, {"_id": 0}) or {}
    name, branch = gh.repo()
    return {"repo": name, "branch": branch, "url": f"https://github.com/{name}/tree/{branch}/{gh.FOLDER}",
            "last_sync": cfg.get("last_sync"), "last_result": cfg.get("last_result")}


async def run_github_sync() -> dict:
    created = updated = skipped = 0
    published = []
    files = await gh.list_article_files()
    for f in files:
        meta, content = gh.parse(await gh.read_file(f["path"]), f["path"])
        title = meta.get("title", "").strip()
        if not title:
            skipped += 1
            continue
        status = "draft" if meta.get("status", "published").lower() == "draft" else "published"
        if status == "published" and not plain_text(content) and "<img" not in content:
            status = "draft"
        slug = slugify(meta.get("slug") or f["path"].split("/")[-1][:-3])
        existing = (await db.articles.find_one({"github_path": f["path"]}, {"_id": 0})
                    or await db.articles.find_one({"slug": slug}, {"_id": 0}))
        now = datetime.now(timezone.utc).isoformat()
        cat = meta.get("category", "misc").lower()
        fields = {"title": title, "excerpt": meta.get("excerpt", ""), "content": content,
                  "category": cat if cat in CATEGORIES else CAT_BY_NAME.get(cat, "misc"),
                  "cover_image": meta.get("cover", ""), "author": meta.get("author") or "Moonlit Archive",
                  "featured": meta.get("featured", "").lower() in ("true", "yes"), "status": status,
                  "reading_time": reading_time(content), "content_text": plain_text(content),
                  "github_path": f["path"], "github_sha": f["sha"], "location": meta.get("location", ""),
                  **(await place_fields(content, meta.get("location", ""), cat if cat in CATEGORIES else CAT_BY_NAME.get(cat, "misc")))}
        if existing:
            if existing.get("github_sha") == f["sha"]:
                continue
            fields["updated_at"] = now
            if existing["title"] != title:
                fields["slug"] = await unique_slug(title, existing["id"])
            if existing.get("status") == "draft" and status == "published":
                fields["created_at"] = now
                published.append((title, fields.get("slug", existing["slug"])))
            await db.articles.update_one({"id": existing["id"]}, {"$set": fields})
            updated += 1
        else:
            created_at = meta.get("date") or now
            new_slug = await unique_slug(slug)
            await db.articles.insert_one({**fields, "id": str(uuid.uuid4()), "slug": new_slug,
                                          "created_at": created_at, "updated_at": now})
            created += 1
            if status == "published":
                published.append((title, new_slug))
    result = {"created": created, "updated": updated, "skipped": skipped, "files": len(files), "published": len(published)}
    await db.settings.update_one({"key": "github"}, {"$set": {"key": "github", "last_sync": datetime.now(timezone.utc).isoformat(),
                                                              "last_result": result}}, upsert=True)
    if published:
        await notify_owner_published(published)
    return result


async def notify_owner_published(posts: list) -> None:
    site = os.environ["SITE_URL"].rstrip("/")
    owner = os.environ.get("ADMIN_EMAIL", "").split(",")[0].strip()
    if not owner:
        return
    items = "".join(f'<li style="margin:6px 0"><a href="{site}/post/{html.escape(slug)}" style="color:#5B4A3F">{html.escape(t)}</a></li>'
                    for t, slug in posts)
    body = ('<table role="presentation" width="100%" style="background:#F7F3EE"><tr><td style="padding:32px;'
            'font-family:Georgia,serif;color:#2B2622">'
            '<p style="font-size:22px;margin:0 0 12px">Moonlit Archive &#9790;</p>'
            '<p>Good news! These posts were just published on your blog from GitHub:</p>'
            f'<ul>{items}</ul>'
            f'<p><a href="{site}/admin" style="color:#5B4A3F">Open your dashboard</a></p>'
            '<p style="font-size:12px;color:#8A7F75">Sent by Moonlit Archive to the blog owner.</p>'
            '</td></tr></table>')
    await send_email(to=owner, subject=f"Moonlit Archive: {len(posts)} new post(s) published", html=body)


@api_router.post("/github/sync")
async def github_sync_now(admin: dict = Depends(require_role("admin"))):
    try:
        return await run_github_sync()
    except ns.ConnectorError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


async def _cron_github_sync():
    try:
        await run_github_sync()
    except Exception as exc:
        logging.getLogger(__name__).warning("Scheduled GitHub sync failed: %s", exc)


@api_router.post("/cron/github-sync")
async def cron_github_sync(request: Request, background: BackgroundTasks):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer ") or not hmac.compare_digest(auth[7:], os.environ["WEBHOOK_CRON_SECRET"]):
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        envelope = await request.json()
    except Exception:
        envelope = {}
    if not isinstance(envelope, dict):
        raise HTTPException(status_code=400, detail="Invalid body")
    run_id = request.headers.get("x-webhook-id") or envelope.get("run_id") or str(uuid.uuid4())
    if (await db.cron_runs.update_one({"run_id": run_id}, {"$setOnInsert": {"run_id": run_id, "at": datetime.now(timezone.utc).isoformat()}},
                                      upsert=True)).upserted_id is None:
        return {"ok": True, "duplicate": True}
    background.add_task(_cron_github_sync)
    return {"ok": True}


# ---------- Travel ----------
@api_router.get("/travel/places")
async def travel_places():
    docs = await db.articles.find({**PUBLISHED, "category": "travel", "lat": {"$ne": None}, "lng": {"$ne": None}},
                                  {"_id": 0, "title": 1, "slug": 1, "location": 1, "lat": 1, "lng": 1, "cover_image": 1, "category": 1}).to_list(500)
    return [d for d in docs if d.get("lat") is not None]


@api_router.get("/travel/photos")
async def travel_photos(slug: Optional[str] = None):
    query = {**PUBLISHED, "category": "travel", **({"slug": slug} if slug else {})}
    photos = []
    async for a in db.articles.find(query, {"_id": 0, "slug": 1, "title": 1, "content": 1}).sort("created_at", -1):
        for tag in re.findall(r"<img\b[^>]*>", a["content"]):
            src = re.search(r'src="([^"]+)"', tag)
            alt = re.search(r'alt="([^"]*)"', tag)
            if src:
                photos.append({"src": html.unescape(src.group(1)), "alt": html.unescape(alt.group(1) if alt else ""),
                               "slug": a["slug"], "title": a["title"]})
    return photos


class WishIn(BaseModel):
    city: str = Field(min_length=2, max_length=80)
    note: str = Field(default="", max_length=200)


@api_router.get("/travel/wishlist")
async def wishlist():
    return await db.wishlist.find({"is_deleted": {"$ne": True}}, {"_id": 0}).sort("created_at", 1).to_list(300)


@api_router.post("/travel/wishlist")
async def add_wish(body: WishIn, admin: dict = Depends(require_role("admin"))):
    geo = await geocode(body.city)
    if geo["lat"] is None:
        raise HTTPException(status_code=400, detail="City not found on the map, try 'City, Country'")
    doc = {"id": str(uuid.uuid4()), "city": body.city.strip(), "note": body.note.strip(), **geo,
           "is_deleted": False, "created_at": datetime.now(timezone.utc).isoformat()}
    await db.wishlist.insert_one({**doc})
    return doc


@api_router.delete("/travel/wishlist/{wish_id}")
async def remove_wish(wish_id: str, admin: dict = Depends(require_role("admin"))):
    if (await db.wishlist.update_one({"id": wish_id}, {"$set": {"is_deleted": True}})).matched_count == 0:
        raise HTTPException(status_code=404, detail="Not found")
    return {"ok": True}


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


async def ensure_bundled_posts():
    # Posts shipped with the code (backend/seed_posts) are added once if missing, so they reach every environment.
    for path in sorted((ROOT_DIR / "seed_posts").glob("*.md")):
        slug = path.stem
        gpath = f"{gh.FOLDER}/{path.name}"
        text = path.read_text()
        digest = hashlib.sha1(text.encode()).hexdigest()
        seed = await db.bundled_seeds.find_one({"slug": slug}, {"_id": 0})
        if seed and seed.get("hash") == digest:
            continue
        if seed:
            art = await db.articles.find_one({"slug": slug}, {"_id": 0, "id": 1, "updated_at": 1, "github_sha": 1})
            untouched = art and (art.get("updated_at") == seed.get("updated_at") if seed.get("hash") else not art.get("github_sha"))
            if untouched:
                meta, content = gh.parse(text, gpath)
                upd = {"content": content, "content_text": plain_text(content), "reading_time": reading_time(content),
                       "updated_at": datetime.now(timezone.utc).isoformat(),
                       **(await place_fields(content, meta.get("location", ""), "travel" if meta.get("category") == "travel" else "misc"))}
                await db.articles.update_one({"id": art["id"]}, {"$set": upd})
                await db.bundled_seeds.update_one({"slug": slug}, {"$set": {"hash": digest, "updated_at": upd["updated_at"]}})
            else:
                await db.bundled_seeds.update_one({"slug": slug}, {"$set": {"hash": digest}})
            continue
        if await db.articles.find_one({"$or": [{"slug": slug}, {"github_path": gpath}]}, {"_id": 1}):
            await db.bundled_seeds.update_one({"slug": slug}, {"$set": {"slug": slug}}, upsert=True)
            continue
        meta, content = gh.parse(text, gpath)
        cat = meta.get("category", "misc").lower()
        cat = cat if cat in CATEGORIES else "misc"
        geo = await place_fields(content, meta.get("location", ""), cat)
        now = datetime.now(timezone.utc).isoformat()
        created = f"{meta['date']}T10:00:00+00:00" if meta.get("date") else now
        await db.articles.update_one({"slug": slug}, {"$setOnInsert": {
            "id": str(uuid.uuid4()), "slug": slug, "title": meta.get("title", slug), "excerpt": meta.get("excerpt", ""),
            "content": content, "category": cat, "cover_image": meta.get("cover", ""), "author": meta.get("author") or "Moonlit Archive",
            "featured": meta.get("featured", "").lower() == "true", "status": "published", "location": meta.get("location", ""),
            "created_at": created, "updated_at": now, "reading_time": reading_time(content), "content_text": plain_text(content),
            "github_path": f"{gh.FOLDER}/{path.name}", **geo}}, upsert=True)
        await db.bundled_seeds.update_one({"slug": slug}, {"$set": {"slug": slug, "hash": digest, "updated_at": now}}, upsert=True)
        logging.getLogger(__name__).info("Added bundled post %s", slug)


async def _bundled_posts_task():
    try:
        await ensure_bundled_posts()
    except Exception as exc:
        logging.getLogger(__name__).error("Bundled posts failed: %s", exc)


@app.on_event("startup")
async def startup():
    app.state.index_task = asyncio.create_task(ensure_indexes())
    await seed_articles()
    app.state.bundled_task = asyncio.create_task(_bundled_posts_task())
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
