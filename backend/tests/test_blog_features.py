# Moonlit Archive iteration 2: upload, comments moderation, science category, article CRUD
import io
import struct
import zlib
import uuid
import pytest
import requests
from conftest import BASE_URL

API = f"{BASE_URL}/api"


def tiny_png():
    raw = b"\x00\xff\x00\x00"
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


# --- Public: science category + comments
class TestPublic:
    def test_science_category_has_starlight(self):
        r = requests.get(f"{API}/articles", params={"category": "science"})
        assert r.status_code == 200
        titles = [a["title"] for a in r.json()["items"]]
        assert any("Starlight" in t for t in titles), titles

    def test_rainy_has_anna_approved(self):
        r = requests.get(f"{API}/articles/notes-from-a-rainy-afternoon/comments")
        assert r.status_code == 200
        data = r.json()
        assert any(c["name"].startswith("Anna") for c in data)
        assert all("status" not in c and "_id" not in c for c in data)

    def test_comment_unknown_slug_404(self):
        r = requests.post(f"{API}/articles/no-such-slug-xyz/comments", json={"name": "TEST_x", "text": "hi"})
        assert r.status_code == 404

    def test_comment_validation_422(self):
        r = requests.post(f"{API}/articles/notes-from-a-rainy-afternoon/comments", json={"name": "", "text": ""})
        assert r.status_code == 422


# --- Auth guards
class TestGuards:
    def test_upload_401(self):
        r = requests.post(f"{API}/upload", files={"file": ("a.png", tiny_png(), "image/png")})
        assert r.status_code == 401

    def test_comments_list_401(self):
        assert requests.get(f"{API}/comments").status_code == 401

    def test_comment_patch_401(self):
        assert requests.patch(f"{API}/comments/abc", json={"status": "approved"}).status_code == 401


# --- Admin: upload
class TestUpload:
    def test_upload_non_image_400(self, admin_headers):
        r = requests.post(f"{API}/upload", headers=admin_headers, files={"file": ("a.txt", b"hello", "text/plain")})
        assert r.status_code == 400

    def test_upload_png_and_serve(self, admin_headers):
        r = requests.post(f"{API}/upload", headers=admin_headers, files={"file": ("TEST_a.png", tiny_png(), "image/png")})
        assert r.status_code == 200, r.text
        url = r.json()["url"]
        assert url.startswith("/api/files/")
        g = requests.get(f"{BASE_URL}{url}")
        assert g.status_code == 200
        assert g.headers["content-type"].startswith("image/png")
        assert g.content[:8] == b"\x89PNG\r\n\x1a\n"

    def test_unknown_file_404(self):
        assert requests.get(f"{API}/files/moonlit-archive/uploads/nope.png").status_code == 404


# --- Admin: article CRUD (science) + comment moderation
class TestCrudAndModeration:
    state = {}

    def test_1_create_science_post(self, admin_headers):
        title = f"TEST_Science {uuid.uuid4().hex[:6]}"
        r = requests.post(f"{API}/articles", headers=admin_headers, json={
            "title": title, "excerpt": "x", "content": "<p><strong>bold</strong></p><h2>H</h2>", "category": "science"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["category"] == "science" and d["title"] == title
        self.state.update(id=d["id"], slug=d["slug"])
        g = requests.get(f"{API}/articles/{d['slug']}")
        assert g.status_code == 200 and "<strong>bold</strong>" in g.json()["content"]

    def test_2_invalid_category_400(self, admin_headers):
        r = requests.post(f"{API}/articles", headers=admin_headers,
                          json={"title": "TEST_bad", "content": "<p>x</p>", "category": "nope"})
        assert r.status_code == 400

    def test_3_comment_pending_then_approve(self, admin_headers):
        slug = self.state["slug"]
        r = requests.post(f"{API}/articles/{slug}/comments", json={"name": "TEST_Reader", "text": "TEST_hello"})
        assert r.status_code == 200 and r.json()["status"] == "pending"
        assert requests.get(f"{API}/articles/{slug}/comments").json() == []
        pend = requests.get(f"{API}/comments", headers=admin_headers, params={"status": "pending"}).json()
        mine = [c for c in pend if c["article_slug"] == slug]
        assert len(mine) == 1
        cid = mine[0]["id"]
        self.state["cid"] = cid
        p = requests.patch(f"{API}/comments/{cid}", headers=admin_headers, json={"status": "approved"})
        assert p.status_code == 200
        pub = requests.get(f"{API}/articles/{slug}/comments").json()
        assert [c["id"] for c in pub] == [cid]

    def test_4_reject_hides(self, admin_headers):
        slug, cid = self.state["slug"], self.state["cid"]
        p = requests.patch(f"{API}/comments/{cid}", headers=admin_headers, json={"status": "rejected"})
        assert p.status_code == 200
        assert requests.get(f"{API}/articles/{slug}/comments").json() == []

    def test_5_patch_invalid_and_missing(self, admin_headers):
        assert requests.patch(f"{API}/comments/{self.state['cid']}", headers=admin_headers,
                              json={"status": "weird"}).status_code == 400
        assert requests.patch(f"{API}/comments/does-not-exist", headers=admin_headers,
                              json={"status": "approved"}).status_code == 404

    def test_6_update_and_delete(self, admin_headers):
        aid = self.state["id"]
        u = requests.put(f"{API}/articles/{aid}", headers=admin_headers, json={
            "title": "TEST_Science updated " + uuid.uuid4().hex[:4], "content": "<p>new</p>", "category": "science"})
        assert u.status_code == 200
        new_slug = u.json()["slug"]
        assert requests.get(f"{API}/articles/{new_slug}").json()["content"] == "<p>new</p>"
        d = requests.delete(f"{API}/articles/{aid}", headers=admin_headers)
        assert d.status_code == 200
        assert requests.get(f"{API}/articles/{new_slug}").status_code == 404
