"""Tests for TMDb trailer prefetch endpoint and tmdb/status trailers_cached field."""
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    # Fallback to frontend/.env
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip()
                break
BASE_URL = BASE_URL.rstrip("/")

ADMIN_EMAIL = "admin@erdenflix.com"
ADMIN_PASS = "admin123"
USER_EMAIL = "test@test.com"
USER_PASS = "test123"


def _login(email, password):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def admin_token():
    return _login(ADMIN_EMAIL, ADMIN_PASS)


@pytest.fixture(scope="module")
def user_token():
    return _login(USER_EMAIL, USER_PASS)


# ---- /api/admin/tmdb/status ----
class TestTMDbStatus:
    def test_status_returns_trailers_cached(self, admin_token):
        r = requests.get(
            f"{BASE_URL}/api/admin/tmdb/status",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=30,
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert "trailers_cached" in data
        assert isinstance(data["trailers_cached"], int)
        assert data["trailers_cached"] >= 0
        # Sanity - other fields still present
        for key in ("tmdb_configured", "total_movies", "tmdb_imported", "total_series", "tmdb_series"):
            assert key in data

    def test_status_forbidden_for_regular_user(self, user_token):
        r = requests.get(
            f"{BASE_URL}/api/admin/tmdb/status",
            headers={"Authorization": f"Bearer {user_token}"},
            timeout=30,
        )
        assert r.status_code == 403

    def test_status_requires_auth(self):
        r = requests.get(f"{BASE_URL}/api/admin/tmdb/status", timeout=30)
        assert r.status_code in (401, 403)


# ---- /api/admin/tmdb/prefetch-trailers ----
class TestPrefetchTrailers:
    def test_prefetch_forbidden_for_user(self, user_token):
        r = requests.post(
            f"{BASE_URL}/api/admin/tmdb/prefetch-trailers",
            headers={"Authorization": f"Bearer {user_token}"},
            timeout=60,
        )
        assert r.status_code == 403

    def test_prefetch_requires_auth(self):
        r = requests.post(f"{BASE_URL}/api/admin/tmdb/prefetch-trailers", timeout=30)
        assert r.status_code in (401, 403)

    def test_prefetch_returns_expected_shape(self, admin_token):
        # Use small limit for speed - most movies already cached from previous runs
        r = requests.post(
            f"{BASE_URL}/api/admin/tmdb/prefetch-trailers?limit=5",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=180,
        )
        assert r.status_code == 200, r.text
        data = r.json()
        for key in ("movies_processed", "movies_trailer_found", "series_processed", "series_trailer_found"):
            assert key in data, f"missing key: {key}"
            assert isinstance(data[key], int)
        # found <= processed
        assert data["movies_trailer_found"] <= data["movies_processed"]
        assert data["series_trailer_found"] <= data["series_processed"]


# ---- /api/movies/{id}/trailer cache instant ----
class TestTrailerCacheInstant:
    def test_cached_trailer_returns_source_cache_fast(self, user_token):
        # Find a TMDb-backed movie that has trailer_key set (cached)
        r = requests.get(
            f"{BASE_URL}/api/movies",
            headers={"Authorization": f"Bearer {user_token}"},
            timeout=30,
        )
        assert r.status_code == 200
        movies = r.json()
        cached_movie = next((m for m in movies if m.get("tmdb_id") and m.get("trailer_key")), None)
        assert cached_movie is not None, "No cached-trailer movie found; run prefetch first"

        t0 = time.time()
        r = requests.get(
            f"{BASE_URL}/api/movies/{cached_movie['id']}/trailer",
            headers={"Authorization": f"Bearer {user_token}"},
            timeout=15,
        )
        elapsed = time.time() - t0
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("source") == "cache"
        assert data.get("trailer_key") == cached_movie["trailer_key"]
        # Cache hit should be well under 2s (no TMDb call)
        assert elapsed < 3.0, f"Cached trailer too slow: {elapsed:.2f}s"
