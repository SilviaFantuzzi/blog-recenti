# Iteration 3: global search (q across categories/content), post delete hides comments, subscribers list
import uuid
import requests
from conftest import BASE_URL

TOKEN = uuid.uuid4().hex[:8]


# Search: matches title/excerpt/content across all categories
class TestSearch:
    def test_search_seeded_any_category(self):
        r = requests.get(f"{BASE_URL}/api/articles", params={"q": "starlight", "limit": 60})
        assert r.status_code == 200
        d = r.json()
        assert d["total"] >= 1
        assert any("Starlight" in a["title"] for a in d["items"])
        assert all("_id" not in a and "content" not in a for a in d["items"])

    def test_search_no_results(self):
        r = requests.get(f"{BASE_URL}/api/articles", params={"q": "zzqx_nothing_" + TOKEN})
        assert r.status_code == 200
        assert r.json() == {"total": 0, "items": []}

    def test_search_regex_chars_safe(self):
        r = requests.get(f"{BASE_URL}/api/articles", params={"q": "(.*[+"})
        assert r.status_code == 200

    def test_search_content_and_cross_category(self, admin_headers):
        ids = []
        try:
            for cat in ("books", "science"):
                r = requests.post(f"{BASE_URL}/api/articles", headers=admin_headers, json={
                    "title": f"TEST_search {cat} {TOKEN}", "excerpt": "x", "category": cat,
                    "content": f"<p>hidden word moonkiwi{TOKEN} here</p>"})
                assert r.status_code == 200, r.text
                ids.append(r.json()["id"])
            r = requests.get(f"{BASE_URL}/api/articles", params={"q": f"MOONKIWI{TOKEN}"})
            d = r.json()
            assert d["total"] == 2
            assert {a["category"] for a in d["items"]} == {"books", "science"}
        finally:
            for i in ids:
                requests.delete(f"{BASE_URL}/api/articles/{i}", headers=admin_headers)


# Delete post -> comments marked deleted and excluded from admin lists
class TestDeleteCascade:
    def test_delete_post_hides_comments(self, admin_headers):
        r = requests.post(f"{BASE_URL}/api/articles", headers=admin_headers, json={
            "title": f"TEST_cascade {TOKEN}", "excerpt": "x", "category": "books", "content": "<p>c</p>"})
        assert r.status_code == 200
        art = r.json()
        deleted = False
        try:
            c = requests.post(f"{BASE_URL}/api/articles/{art['slug']}/comments", json={"name": "TEST_bot", "text": f"TEST_c {TOKEN}"})
            assert c.status_code == 200
            pend = requests.get(f"{BASE_URL}/api/comments", params={"status": "pending"}, headers=admin_headers).json()
            mine = [x for x in pend if x["article_id"] == art["id"]]
            assert len(mine) == 1
            cid = mine[0]["id"]
            d = requests.delete(f"{BASE_URL}/api/articles/{art['id']}", headers=admin_headers)
            assert d.status_code == 200
            deleted = True
            for st in ("pending", "approved", "rejected"):
                lst = requests.get(f"{BASE_URL}/api/comments", params={"status": st}, headers=admin_headers).json()
                assert not any(x["id"] == cid for x in lst), st
            gone = requests.get(f"{BASE_URL}/api/articles/{art['slug']}")
            assert gone.status_code == 404
            assert requests.delete(f"{BASE_URL}/api/articles/{art['id']}", headers=admin_headers).status_code == 404
        finally:
            if not deleted:
                requests.delete(f"{BASE_URL}/api/articles/{art['id']}", headers=admin_headers)


# Subscribers list (admin only)
class TestSubscribers:
    def test_subscribers_requires_auth(self):
        assert requests.get(f"{BASE_URL}/api/subscribers").status_code in (401, 403)

    def test_subscribers_list(self, admin_headers):
        r = requests.get(f"{BASE_URL}/api/subscribers", headers=admin_headers)
        assert r.status_code == 200
        subs = r.json()
        assert isinstance(subs, list)
        for s in subs:
            assert "email" in s and "_id" not in s
