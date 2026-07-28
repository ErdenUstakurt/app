"""Backend tests for TMDb Import feature and core ErdenFlix APIs."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://film-series-portal-7.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

ADMIN_EMAIL = "admin@erdenflix.com"
ADMIN_PASS = "admin123"
USER_EMAIL = "test@test.com"
USER_PASS = "test123"


@pytest.fixture(scope="module")
def admin_token():
    r = requests.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS}, timeout=15)
    assert r.status_code == 200, f"Admin login failed: {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def user_token():
    r = requests.post(f"{API}/auth/login", json={"email": USER_EMAIL, "password": USER_PASS}, timeout=15)
    if r.status_code != 200:
        # register
        rr = requests.post(f"{API}/auth/register", json={"name": "Test", "email": USER_EMAIL, "password": USER_PASS}, timeout=15)
        assert rr.status_code == 200, rr.text
        return rr.json()["token"]
    return r.json()["token"]


def h(token):
    return {"Authorization": f"Bearer {token}"}


# ---------- TMDb Status ----------
def test_tmdb_status_configured(admin_token):
    r = requests.get(f"{API}/admin/tmdb/status", headers=h(admin_token), timeout=15)
    assert r.status_code == 200
    data = r.json()
    assert data["tmdb_configured"] is True
    assert data["total_movies"] >= 425, f"Expected 425+ movies, got {data['total_movies']}"
    assert data["tmdb_imported"] >= 1


def test_tmdb_status_requires_admin(user_token):
    r = requests.get(f"{API}/admin/tmdb/status", headers=h(user_token), timeout=15)
    assert r.status_code == 403


# ---------- TMDb Import ----------
def test_tmdb_import_popular_duplicates(admin_token):
    r = requests.post(f"{API}/admin/tmdb/import?category=popular&pages=1", headers=h(admin_token), timeout=60)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "imported" in data and "skipped_duplicates" in data
    # Since 425 imported already, expect most/all duplicates
    assert data["skipped_duplicates"] > 0


def test_tmdb_import_invalid_category(admin_token):
    r = requests.post(f"{API}/admin/tmdb/import?category=invalid&pages=1", headers=h(admin_token), timeout=30)
    assert r.status_code == 400


def test_tmdb_import_requires_admin(user_token):
    r = requests.post(f"{API}/admin/tmdb/import?category=popular&pages=1", headers=h(user_token), timeout=30)
    assert r.status_code == 403


def test_tmdb_import_by_genre(admin_token):
    r = requests.post(f"{API}/admin/tmdb/import-by-genre?genre_id=28&pages=1", headers=h(admin_token), timeout=60)
    assert r.status_code == 200
    data = r.json()
    assert "imported" in data


# ---------- Movies list ----------
def test_movies_list_has_425_plus(user_token):
    r = requests.get(f"{API}/movies", headers=h(user_token), timeout=30)
    assert r.status_code == 200
    movies = r.json()
    assert len(movies) >= 425, f"Expected >=425 movies, got {len(movies)}"


def test_movies_search(user_token):
    r = requests.get(f"{API}/movies?search=a", headers=h(user_token), timeout=30)
    assert r.status_code == 200
    assert len(r.json()) > 0


def test_movies_genre_filter(user_token):
    r = requests.get(f"{API}/movies?genre=Aksiyon", headers=h(user_token), timeout=30)
    assert r.status_code == 200
    movies = r.json()
    assert len(movies) > 0
    for m in movies[:5]:
        assert "Aksiyon" in m["genres"]


def test_movie_detail_from_tmdb(user_token):
    r = requests.get(f"{API}/movies", headers=h(user_token), timeout=30)
    tmdb_movies = [m for m in r.json() if m.get("tmdb_id")]
    assert len(tmdb_movies) >= 1
    mid = tmdb_movies[0]["id"]
    rr = requests.get(f"{API}/movies/{mid}", headers=h(user_token), timeout=15)
    assert rr.status_code == 200
    d = rr.json()
    assert d["poster_url"]
    assert d["overview"]


# ---------- Manual movie create ----------
def test_manual_movie_create(admin_token):
    payload = {
        "title": "TEST_manual_movie",
        "overview": "manual test",
        "genres": ["Aksiyon"],
        "release_date": "2024-01-01",
        "rating": 8.0,
        "duration": 120,
        "cast": ["Tester"],
        "poster_url": "https://example.com/p.jpg",
        "backdrop_url": "https://example.com/b.jpg",
    }
    r = requests.post(f"{API}/movies", json=payload, headers=h(admin_token), timeout=15)
    assert r.status_code == 200, r.text
    created = r.json()
    assert created["title"] == "TEST_manual_movie"
    assert created["video_path"] is None
    # verify GET
    g = requests.get(f"{API}/movies/{created['id']}", headers=h(admin_token), timeout=15)
    assert g.status_code == 200
    assert g.json()["title"] == "TEST_manual_movie"
