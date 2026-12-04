import os
import re

import httpx
import markdown as md

try:
    from backend.notion_sync import provider_token, ConnectorError
except ModuleNotFoundError:
    from notion_sync import provider_token, ConnectorError

API = "https://api.github.com"
FOLDER = "content/articles"


def repo() -> tuple[str, str]:
    return os.environ["GITHUB_REPO"], os.environ.get("GITHUB_BRANCH", "main")


async def _headers() -> dict:
    h = {"Accept": "application/vnd.github+json", "User-Agent": "moonlit-archive"}
    cid = os.environ.get("GITHUB_CONNECTION_ID")
    if cid:
        try:
            h["Authorization"] = f"Bearer {await provider_token(cid)}"
        except ConnectorError:
            pass  # public repo still readable without a token
    return h


async def list_article_files() -> list[dict]:
    name, branch = repo()
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(f"{API}/repos/{name}/git/trees/{branch}?recursive=1", headers=await _headers())
    if r.status_code >= 400:
        raise ConnectorError("provider_error", f"GitHub: {r.status_code} {r.text[:200]}")
    return [t for t in r.json()["tree"] if t["type"] == "blob" and t["path"].startswith(FOLDER + "/") and t["path"].endswith(".md")
            and not t["path"].split("/")[-1].startswith("_")]


async def read_file(path: str) -> str:
    name, branch = repo()
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(f"https://raw.githubusercontent.com/{name}/{branch}/{path}", headers=await _headers())
    r.raise_for_status()
    return r.text


def parse(text: str, path: str) -> tuple[dict, str]:
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip().strip('"').strip("'")
        body = m.group(2)
    name, branch = repo()
    base = f"https://raw.githubusercontent.com/{name}/{branch}/{FOLDER}/"
    # Relative image paths point at files stored next to the articles in the repo.
    body = re.sub(r"!\[([^\]]*)\]\((?!https?://)([^)]+)\)", lambda x: f"![{x.group(1)}]({base}{x.group(2).lstrip('./')})", body)
    cover = meta.get("cover", "")
    if cover and not cover.startswith(("http", "/api/")):
        meta["cover"] = base + cover.lstrip("./")
    html = md.markdown(body, extensions=["extra", "sane_lists"])
    html = re.sub(r"<p>(<img[^>]+>)</p>", r"<figure>\1</figure>", html)
    return meta, html
