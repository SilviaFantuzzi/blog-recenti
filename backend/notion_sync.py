import html
import os
import re
import time
import uuid
from datetime import datetime
from html.parser import HTMLParser

import httpx

CONNECTORS_BASE = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
NOTION = "https://api.notion.com/v1"
_tokens: dict[str, tuple[str, float]] = {}


class ConnectorError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


async def provider_token(connection_id: str, fresh: bool = False) -> str:
    token, expires = _tokens.get(connection_id, ("", 0.0))
    if token and not fresh and time.time() < expires - 60:
        return token
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(CONNECTORS_BASE.rstrip("/") + "/connectors/v2/access-token",
                              headers={"Authorization": f"Bearer {os.environ['EMERGENT_LLM_KEY']}"},
                              json={"connection_id": connection_id})
    body = r.json()
    if r.status_code != 200:
        raise ConnectorError(body.get("code", "provider_error"), body.get("message", r.text))
    _tokens[connection_id] = (body["access_token"], _expiry(body.get("expires_at")))
    return body["access_token"]


def _expiry(expires_at):
    try:
        return datetime.fromisoformat(expires_at.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return time.time() + 300


async def notion(method: str, path: str, **kwargs) -> dict:
    cid = os.environ["NOTION_CONNECTION_ID"]
    for fresh in (False, True):
        token = await provider_token(cid, fresh=fresh)
        async with httpx.AsyncClient(timeout=40) as client:
            r = await client.request(method, NOTION + path, headers={"Authorization": f"Bearer {token}", "Notion-Version": "2022-06-28"}, **kwargs)
        if r.status_code != 401:
            break
    if r.status_code >= 400:
        raise ConnectorError("provider_error", r.text[:500])
    return r.json()


# ---------- HTML -> Notion blocks ----------
def _rt(text: str, bold=False, italic=False, underline=False, strike=False, link=None) -> list:
    out = []
    for i in range(0, len(text), 1900):
        t = {"type": "text", "text": {"content": text[i:i + 1900]},
             "annotations": {"bold": bold, "italic": italic, "underline": underline, "strikethrough": strike}}
        if link and link.startswith("http"):
            t["text"]["link"] = {"url": link}
        out.append(t)
    return out


class _ToBlocks(HTMLParser):
    BLOCK = {"p": "paragraph", "h1": "heading_2", "h2": "heading_2", "h3": "heading_3", "h4": "heading_3", "blockquote": "quote"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.rich, self.kind, self.fmt, self.link, self.list_kind = [], [], None, [], None, None

    def _flush(self):
        if self.rich and any(r["text"]["content"].strip() for r in self.rich):
            kind = self.kind or "paragraph"
            self.blocks.append({"object": "block", "type": kind, kind: {"rich_text": self.rich[:90]}})
        self.rich = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.BLOCK:
            self._flush(); self.kind = self.BLOCK[tag]
        elif tag in ("ul", "ol"):
            self._flush(); self.list_kind = "bulleted_list_item" if tag == "ul" else "numbered_list_item"
        elif tag == "li":
            self._flush(); self.kind = self.list_kind or "bulleted_list_item"
        elif tag in ("strong", "b", "em", "i", "u", "s"):
            self.fmt.append(tag)
        elif tag == "a":
            self.link = a.get("href")
        elif tag == "br":
            self.rich += _rt("\n")
        elif tag == "img" and a.get("src", "").startswith("http"):
            self._flush()
            self.blocks.append({"object": "block", "type": "image", "image": {"type": "external", "external": {"url": a["src"]}}})

    def handle_endtag(self, tag):
        if tag in self.BLOCK or tag == "li":
            self._flush(); self.kind = None
        elif tag in ("ul", "ol"):
            self.list_kind = None
        elif tag in ("strong", "b", "em", "i", "u", "s") and tag in self.fmt:
            self.fmt.remove(tag)
        elif tag == "a":
            self.link = None

    def handle_data(self, data):
        if not data.strip() and not self.rich:
            return
        f = self.fmt
        self.rich += _rt(data, bold=bool({"strong", "b"} & set(f)), italic=bool({"em", "i"} & set(f)),
                         underline="u" in f, strike="s" in f, link=self.link)


def html_to_blocks(content: str, base_url: str) -> list:
    content = re.sub(r'src="/api/', f'src="{base_url}/api/', content)
    p = _ToBlocks()
    p.feed(content)
    p._flush()
    return p.blocks


# ---------- Notion blocks -> HTML ----------
def rich_to_html(rich: list) -> str:
    out = ""
    for r in rich:
        t = html.escape(r.get("plain_text", "")).replace("\n", "<br/>")
        a = r.get("annotations", {})
        if a.get("bold"): t = f"<strong>{t}</strong>"
        if a.get("italic"): t = f"<em>{t}</em>"
        if a.get("underline"): t = f"<u>{t}</u>"
        if a.get("strikethrough"): t = f"<s>{t}</s>"
        if r.get("href"): t = f'<a href="{html.escape(r["href"])}">{t}</a>'
        out += t
    return out


async def blocks_to_html(page_id: str, rehost) -> str:
    blocks, cursor = [], None
    while True:
        q = "?page_size=100" + (f"&start_cursor={cursor}" if cursor else "")
        data = await notion("GET", f"/blocks/{page_id}/children{q}")
        blocks += data["results"]
        if not data.get("has_more"):
            break
        cursor = data["next_cursor"]
    parts, open_list = [], None
    tags = {"paragraph": "p", "heading_1": "h2", "heading_2": "h2", "heading_3": "h3", "quote": "blockquote", "callout": "blockquote"}
    for b in blocks:
        t = b["type"]
        list_tag = {"bulleted_list_item": "ul", "numbered_list_item": "ol"}.get(t)
        if open_list and open_list != list_tag:
            parts.append(f"</{open_list}>"); open_list = None
        if list_tag:
            if not open_list:
                parts.append(f"<{list_tag}>"); open_list = list_tag
            parts.append(f"<li>{rich_to_html(b[t]['rich_text'])}</li>")
        elif t in tags:
            inner = rich_to_html(b[t]["rich_text"])
            if inner or t != "paragraph":
                parts.append(f"<{tags[t]}>{inner}</{tags[t]}>")
        elif t == "image":
            img = b["image"]
            url = img["external"]["url"] if img["type"] == "external" else await rehost(img["file"]["url"])
            cap = rich_to_html(img.get("caption", []))
            parts.append(f'<figure><img src="{html.escape(url)}" alt=""/>' + (f"<figcaption>{cap}</figcaption>" if cap else "") + "</figure>")
        elif t == "divider":
            parts.append("<hr/>")
    if open_list:
        parts.append(f"</{open_list}>")
    return "".join(parts)


def prop_text(props: dict, name: str) -> str:
    p = props.get(name) or {}
    if p.get("type") in ("title", "rich_text"):
        return "".join(r.get("plain_text", "") for r in p[p["type"]]).strip()
    if p.get("type") == "select":
        return (p["select"] or {}).get("name", "")
    if p.get("type") == "url":
        return p["url"] or ""
    if p.get("type") == "checkbox":
        return "yes" if p["checkbox"] else ""
    return ""


def new_id() -> str:
    return str(uuid.uuid4())
