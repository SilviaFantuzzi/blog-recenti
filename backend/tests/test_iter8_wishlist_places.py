# Iteration 8: itinerary place photos + travel wishlist API (auth, add, invalid, soft delete)
import requests
import pytest
from conftest import BASE_URL

SLUG = "welcome-to-berlin-a-city-full-of-history"


# Itinerary place photos extracted from image between h3 and Address line
class TestPlacePhotos:
    def test_berlin_places_photos(self):
        r = requests.get(f"{BASE_URL}/api/articles/{SLUG}", timeout=20)
        assert r.status_code == 200
        places = r.json().get("places", [])
        assert len(places) >= 3, places
        assert places[0].get("photo", "") == ""
        for i in (1, 2):
            assert "s3.amazonaws.com" in places[i]["photo"], places[i]
            assert "&amp;" not in places[i]["photo"]
            assert isinstance(places[i]["lat"], float)

    def test_berlin_not_duplicated(self):
        r = requests.get(f"{BASE_URL}/api/articles", params={"category": "travel", "limit": 100}, timeout=20)
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("items", data.get("articles", []))
        assert sum(1 for a in items if a.get("slug", "").startswith("welcome-to-berlin")) == 1

    def test_place_photo_reachable(self):
        p = requests.get(f"{BASE_URL}/api/articles/{SLUG}", timeout=20).json()["places"][1]["photo"]
        assert requests.get(p, timeout=20).status_code == 200


# Wishlist auth
class TestWishlistAuth:
    def test_get_public(self):
        r = requests.get(f"{BASE_URL}/api/travel/wishlist", timeout=20)
        assert r.status_code == 200 and isinstance(r.json(), list)
        assert all("_id" not in w for w in r.json())

    def test_post_requires_admin(self):
        r = requests.post(f"{BASE_URL}/api/travel/wishlist", json={"city": "Kyoto, Japan"}, timeout=20)
        assert r.status_code in (401, 403)

    def test_delete_requires_admin(self):
        r = requests.delete(f"{BASE_URL}/api/travel/wishlist/nonexistent", timeout=20)
        assert r.status_code in (401, 403)


# Wishlist CRUD as admin
class TestWishlistCrud:
    def test_add_and_soft_delete(self, admin_headers):
        r = requests.post(f"{BASE_URL}/api/travel/wishlist", json={"city": "TEST_Kyoto, Japan".replace("TEST_", ""), "note": "TEST_ temples"},
                          headers=admin_headers, timeout=40)
        assert r.status_code == 200, r.text
        w = r.json()
        try:
            assert w["city"] == "Kyoto, Japan" and w["note"] == "TEST_ temples"
            assert 34 < w["lat"] < 36 and 135 < w["lng"] < 136.5
            lst = requests.get(f"{BASE_URL}/api/travel/wishlist", timeout=20).json()
            assert any(x["id"] == w["id"] for x in lst)
        finally:
            d = requests.delete(f"{BASE_URL}/api/travel/wishlist/{w['id']}", headers=admin_headers, timeout=20)
        assert d.status_code == 200 and d.json() == {"ok": True}
        lst = requests.get(f"{BASE_URL}/api/travel/wishlist", timeout=20).json()
        assert not any(x["id"] == w["id"] for x in lst)

    def test_invalid_city(self, admin_headers):
        r = requests.post(f"{BASE_URL}/api/travel/wishlist", json={"city": "zzqqxx"}, headers=admin_headers, timeout=40)
        assert r.status_code == 400
        assert "City not found" in r.json()["detail"]

    def test_validation(self, admin_headers):
        r = requests.post(f"{BASE_URL}/api/travel/wishlist", json={"city": "a"}, headers=admin_headers, timeout=20)
        assert r.status_code == 422
        r = requests.post(f"{BASE_URL}/api/travel/wishlist", json={"city": "Rome", "note": "x" * 201}, headers=admin_headers, timeout=20)
        assert r.status_code == 422

    def test_delete_unknown_404(self, admin_headers):
        r = requests.delete(f"{BASE_URL}/api/travel/wishlist/does-not-exist", headers=admin_headers, timeout=20)
        assert r.status_code == 404
