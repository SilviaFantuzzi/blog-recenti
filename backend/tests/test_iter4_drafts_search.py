# Iteration 4: HTML-free search, drafts (create/publish/unpublish), admin endpoints auth
import uuid
import pytest
import requests
from conftest import BASE_URL

API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def created():
    ids = []
    yield ids


@pytest.fixture(scope="module", autouse=True)
def cleanup(created, admin_headers):
    yield
    for i in created:
        requests.delete(f"{API}/articles/{i}", headers=admin_headers, timeout=15)


def _mk(h, created, **kw):
    body = {"title": f"TEST_draft {uuid.uuid4().hex[:6]}", "content": "<p>zebrafinch unique words</p>",
            "category": "science", "status": "draft"}
    body.update(kw)
    r = requests.post(f"{API}/articles", json=body, headers=h, timeout=15)
    assert r.status_code == 200, r.text
    d = r.json()
    created.append(d["id"])
    return d


# Search ignores HTML tags
class TestSearch:
    def test_tag_names_not_matched(self):
        for q in ["strong", "src", "img"]:
            r = requests.get(f"{API}/articles", params={"q": q}, timeout=15)
            assert r.status_code == 200
            assert r.json()["total"] == 0, f"{q}: {[i['title'] for i in r.json()['items']]}"

    def test_real_word_matched(self):
        r = requests.get(f"{API}/articles", params={"q": "bulgakov"}, timeout=15)
        assert r.json()["total"] == 1
        assert "content_text" not in r.json()["items"][0]
        assert "content" not in r.json()["items"][0]


# Admin endpoints auth + validation
class TestAdminAuth:
    def test_admin_list_401(self):
        assert requests.get(f"{API}/admin/articles", timeout=15).status_code == 401

    def test_admin_get_401(self):
        assert requests.get(f"{API}/admin/articles/xyz", timeout=15).status_code == 401

    def test_admin_get_404(self, admin_headers):
        assert requests.get(f"{API}/admin/articles/nope-{uuid.uuid4()}", headers=admin_headers, timeout=15).status_code == 404

    def test_invalid_status_400(self, admin_headers):
        r = requests.post(f"{API}/articles", json={"title": "TEST_bad", "content": "x", "category": "books", "status": "secret"},
                          headers=admin_headers, timeout=15)
        assert r.status_code == 400

    def test_invalid_status_put_400(self, admin_headers, created):
        d = _mk(admin_headers, created)
        r = requests.put(f"{API}/articles/{d['id']}", json={"title": d["title"], "content": "x", "category": "books", "status": "secret"},
                         headers=admin_headers, timeout=15)
        assert r.status_code == 400


# Draft lifecycle
class TestDrafts:
    def test_draft_title_only(self, admin_headers, created):
        d = _mk(admin_headers, created, content="")
        assert d["status"] == "draft"

    def test_draft_hidden_everywhere(self, admin_headers, created):
        d = _mk(admin_headers, created)
        slug = d["slug"]
        assert requests.get(f"{API}/articles/{slug}", timeout=15).status_code == 404
        assert requests.get(f"{API}/articles/{slug}/comments", timeout=15).status_code == 404
        assert requests.post(f"{API}/articles/{slug}/comments", json={"name": "TEST", "text": "hi"}, timeout=15).status_code == 404
        assert all(i["id"] != d["id"] for i in requests.get(f"{API}/articles", params={"limit": 100}, timeout=15).json()["items"])
        assert requests.get(f"{API}/articles", params={"q": "zebrafinch"}, timeout=15).json()["total"] == 0
        assert all(i["id"] != d["id"] for i in requests.get(f"{API}/articles", params={"category": "science"}, timeout=15).json()["items"])
        # visible to admin
        lst = requests.get(f"{API}/admin/articles", headers=admin_headers, timeout=15).json()
        row = next(i for i in lst if i["id"] == d["id"])
        assert row["status"] == "draft" and "content" not in row
        full = requests.get(f"{API}/admin/articles/{d['id']}", headers=admin_headers, timeout=15).json()
        assert "zebrafinch" in full["content"]

    def test_publish_then_unpublish(self, admin_headers, created):
        d = _mk(admin_headers, created)
        body = {k: d[k] for k in ["title", "excerpt", "content", "category", "cover_image", "author", "featured"]}
        r = requests.put(f"{API}/articles/{d['id']}", json={**body, "status": "published"}, headers=admin_headers, timeout=15)
        assert r.status_code == 200 and r.json()["status"] == "published"
        assert r.json()["created_at"] >= d["created_at"]
        latest = requests.get(f"{API}/articles", params={"limit": 1}, timeout=15).json()["items"][0]
        assert latest["id"] == d["id"]
        assert requests.get(f"{API}/articles/{d['slug']}", timeout=15).status_code == 200
        assert requests.get(f"{API}/articles", params={"q": "zebrafinch"}, timeout=15).json()["total"] >= 1
        r = requests.put(f"{API}/articles/{d['id']}", json={**body, "status": "draft"}, headers=admin_headers, timeout=15)
        assert r.json()["status"] == "draft"
        assert requests.get(f"{API}/articles/{d['slug']}", timeout=15).status_code == 404

    def test_default_status_published(self, admin_headers, created):
        r = requests.post(f"{API}/articles", json={"title": f"TEST_pub {uuid.uuid4().hex[:6]}", "content": "<p>x</p>", "category": "books"},
                          headers=admin_headers, timeout=15)
        created.append(r.json()["id"])
        assert r.json()["status"] == "published"
        assert requests.get(f"{API}/articles/{r.json()['slug']}", timeout=15).status_code == 200


# Regression: seeded posts public
class TestRegression:
    def test_seeded_public(self):
        items = requests.get(f"{API}/articles", params={"limit": 100}, timeout=15).json()["items"]
        titles = [i["title"] for i in items]
        assert any("Master and Margarita" in t for t in titles)
        assert any("Rainy Afternoon" in t for t in titles)
