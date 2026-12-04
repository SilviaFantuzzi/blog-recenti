import os
import re
from pathlib import Path

from dotenv import load_dotenv
from markdownify import markdownify
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
out = Path("/app/content/articles")
out.mkdir(parents=True, exist_ok=True)


def q(v: str) -> str:
    return '"' + str(v).replace('"', "'").replace("\n", " ").strip() + '"'


for a in db.articles.find({"status": {"$ne": "draft"}}, {"_id": 0}):
    body = markdownify(a["content"], heading_style="ATX", bullets="-").strip()
    body = re.sub(r"\n{3,}", "\n\n", body)
    title = re.sub(r"<[^>]+>", "", a["title"])
    front = [
        "---",
        f"title: {q(title)}",
        f"category: {a['category']}",
        f"status: {a.get('status') or 'published'}",
        f"date: {a['created_at'][:10]}",
        f"author: {q(a.get('author') or 'Moonlit Archive')}",
        f"cover: {a.get('cover_image') or ''}",
        f"excerpt: {q(re.sub(r'<[^>]+>|&[a-z#0-9]+;', ' ', a.get('excerpt') or ''))}",
        f"featured: {'true' if a.get('featured') else 'false'}",
        "---",
        "",
    ]
    (out / f"{a['slug']}.md").write_text("\n".join(front) + body + "\n")
    print("wrote", a["slug"])
