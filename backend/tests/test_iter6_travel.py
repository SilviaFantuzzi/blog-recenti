# Iteration 6: travel places (geocode), travel photos, Berlin article Instagram link
import requests
import pytest
from conftest import BASE_URL

BERLIN = "welcome-to-berlin-a-city-full-of-history"
created_ids = []


# Public travel endpoints
class TestTravelPublic:
    def test_places_has_berlin(self):
        r = requests.get(f"{BASE_URL}/api/travel/places", timeout=20)
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        b = [p for p in data if p["slug"] == BERLIN]
        assert b, data
        assert abs(b[0]["lat"] - 52.5) < 0.5 and abs(b[0]["lng"] - 13.4) < 0.5
        assert all("_id" not in p for p in data)

    def test_photos_berlin_six(self):
        r = requests.get(f"{BASE_URL}/api/travel/photos", params={"slug": BERLIN}, timeout=20)
        assert r.status_code == 200
        data = r.json()
        assert len(data) == 8, len(data)  # 2 café photos added in iter8
        for p in data:
            assert p["src"] and p["slug"] == BERLIN and "title" in p

    def test_photos_all(self):
        r = requests.get(f"{BASE_URL}/api/travel/photos", timeout=20)
        assert r.status_code == 200 and len(r.json()) >= 6

    def test_photos_non_travel_slug_empty(self):
        arts = requests.get(f"{BASE_URL}/api/articles", params={"category": "books", "limit": 1}, timeout=20).json()["items"]
        if not arts:
            pytest.skip("no book")
        r = requests.get(f"{BASE_URL}/api/travel/photos", params={"slug": arts[0]["slug"]}, timeout=20)
        assert r.status_code == 200 and r.json() == []

    def test_berlin_content_ends_with_instagram(self):
        a = requests.get(f"{BASE_URL}/api/articles/{BERLIN}", timeout=20).json()
        assert "instagram.com/silanarcheth" in a["content"]
        tail = a["content"][-600:]
        assert "instagram.com/silanarcheth" in tail, tail


# Admin travel post with location -> geocoded pin
class TestTravelAdmin:
    def test_create_rome_post_adds_pin(self, admin_headers):
        body = {"title": "TEST_Rome Iter6", "excerpt": "x", "content": "<p>Roma test</p><img src=\"https://images.unsplash.com/photo-1552832230-c0197dd311b5?w=800\" alt=\"TEST colosseum\">",
                "category": "travel", "status": "published", "location": "Rome, Italy"}
        r = requests.post(f"{BASE_URL}/api/articles", json=body, headers=admin_headers, timeout=40)
        assert r.status_code == 200, r.text
        a = r.json()
        created_ids.append(a["id"])
        assert a["location"] == "Rome, Italy"
        assert a["lat"] is not None and abs(a["lat"] - 41.9) < 0.5 and abs(a["lng"] - 12.5) < 0.5
        places = requests.get(f"{BASE_URL}/api/travel/places", timeout=20).json()
        assert any(p["slug"] == a["slug"] for p in places)
        photos = requests.get(f"{BASE_URL}/api/travel/photos", params={"slug": a["slug"]}, timeout=20).json()
        assert len(photos) == 1 and photos[0]["alt"] == "TEST colosseum"

    def test_update_clear_location_removes_pin(self, admin_headers):
        if not created_ids:
            pytest.skip("no post")
        aid = created_ids[0]
        cur = requests.get(f"{BASE_URL}/api/admin/articles/{aid}", headers=admin_headers, timeout=20).json()
        body = {k: cur[k] for k in ["title", "excerpt", "content", "category", "cover_image", "author", "featured", "status"]}
        body["location"] = ""
        r = requests.put(f"{BASE_URL}/api/articles/{aid}", json=body, headers=admin_headers, timeout=40)
        assert r.status_code == 200 and r.json()["lat"] is None
        places = requests.get(f"{BASE_URL}/api/travel/places", timeout=20).json()
        assert not any(p["slug"] == cur["slug"] for p in places)

    def test_bogus_location_no_crash(self, admin_headers):
        body = {"title": "TEST_Bogus Iter6", "content": "<p>x</p>", "category": "travel", "status": "draft",
                "location": "zzqxqzzqq nowhere 99999"}
        r = requests.post(f"{BASE_URL}/api/articles", json=body, headers=admin_headers, timeout=40)
        assert r.status_code == 200, r.text
        created_ids.append(r.json()["id"])
        assert r.json()["lat"] is None

    def test_cleanup(self, admin_headers):
        for aid in list(created_ids):
            r = requests.delete(f"{BASE_URL}/api/articles/{aid}", headers=admin_headers, timeout=20)
            assert r.status_code in (200, 204, 404)
            created_ids.remove(aid)
