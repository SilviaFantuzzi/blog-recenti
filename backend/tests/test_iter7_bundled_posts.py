# Iteration 7: bundled seed post (Berlin) present via ensure_bundled_posts on startup
import requests
from conftest import BASE_URL

BERLIN = "welcome-to-berlin-a-city-full-of-history"


# Public article listing / detail for bundled Berlin post
class TestBundledBerlin:
    def test_travel_list_has_berlin(self):
        r = requests.get(f"{BASE_URL}/api/articles", params={"category": "travel"}, timeout=20)
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("items", data.get("articles", []))
        b = [a for a in items if a["slug"] == BERLIN]
        assert len(b) == 1, [a["slug"] for a in items]
        assert b[0]["status"] == "published"
        assert b[0]["category"] == "travel"

    def test_detail(self):
        r = requests.get(f"{BASE_URL}/api/articles/{BERLIN}", timeout=20)
        assert r.status_code == 200
        a = r.json()
        assert "_id" not in a
        assert a["location"] == "Berlin, Germany"
        assert abs(a["lat"] - 52.52) < 0.3 and abs(a["lng"] - 13.4) < 0.3
        assert len(a["places"]) == 3, a["places"]
        for p in a["places"]:
            assert p["name"] and isinstance(p["lat"], (int, float)) and isinstance(p["lng"], (int, float))
        assert "raw.githubusercontent.com/SilviaFantuzzi/Berlin-Travel-repo" in a["content"]
        assert a["content"].count("<img") >= 6, a["content"].count("<img")
        assert "instagram.com" in a["content"].lower()
        assert a["cover_image"].endswith("berlin12.jpeg")
        assert a["title"] == "Welcome to Berlin: A City Full of History"

    def test_latest_list_has_berlin(self):
        r = requests.get(f"{BASE_URL}/api/articles", timeout=20)
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("items", data.get("articles", []))
        assert BERLIN in [a["slug"] for a in items][:6]
