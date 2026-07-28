"""Tests for movie & series trailer endpoints (TMDb YouTube trailer key)."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip().rstrip("/")


@pytest.fixture(scope="module")
def token():
    r = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": "test@test.com", "password": "test123"},
        timeout=15,
    )
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def headers(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def movies(headers):
    r = requests.get(f"{BASE_URL}/api/movies", headers=headers, timeout=15)
    assert r.status_code == 200
    return r.json()


def _pick(movies, has_tmdb):
    for m in movies:
        if has_tmdb and m.get("tmdb_id"):
            return m
        if not has_tmdb and not m.get("tmdb_id"):
            return m
    return None


# --- MovieResponse must include trailer_key field ---
def test_movie_response_has_trailer_key_field(movies):
    assert len(movies) > 0
    # Field must exist on response schema
    assert "trailer_key" in movies[0]


# --- TMDb-backed movie returns youtube key; second call is cached ---
def test_tmdb_movie_trailer_fetch_and_cache(headers, movies):
    m = _pick(movies, has_tmdb=True)
    if not m:
        pytest.skip("No TMDb-backed movie present")
    mid = m["id"]

    # Clear cache first by picking a movie without cached trailer_key if possible
    # Otherwise the first call may return source=cache. We assert either tmdb or cache.
    r1 = requests.get(f"{BASE_URL}/api/movies/{mid}/trailer", headers=headers, timeout=30)
    assert r1.status_code == 200, r1.text
    d1 = r1.json()
    assert "trailer_key" in d1
    assert d1["trailer_key"], f"Expected a YouTube key for TMDb-backed movie, got {d1}"
    assert d1.get("source") in ("tmdb", "cache")

    # Second call should be cached
    r2 = requests.get(f"{BASE_URL}/api/movies/{mid}/trailer", headers=headers, timeout=15)
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["trailer_key"] == d1["trailer_key"]
    assert d2.get("source") == "cache"


# --- Manual movie (no tmdb_id) returns trailer_key null ---
def test_manual_movie_no_trailer(headers, movies):
    m = _pick(movies, has_tmdb=False)
    if not m:
        pytest.skip("No manual (tmdb_id=null) movie present")
    r = requests.get(f"{BASE_URL}/api/movies/{m['id']}/trailer", headers=headers, timeout=15)
    assert r.status_code == 200
    data = r.json()
    assert data.get("trailer_key") is None


# --- Non-existent movie returns 404 ---
def test_movie_trailer_404(headers):
    r = requests.get(f"{BASE_URL}/api/movies/nonexistent-id-xyz/trailer", headers=headers, timeout=15)
    assert r.status_code == 404


# --- Series trailer endpoint mirrors movie behavior ---
def test_series_trailer(headers):
    r = requests.get(f"{BASE_URL}/api/series", headers=headers, timeout=15)
    assert r.status_code == 200
    series_list = r.json()
    if not series_list:
        pytest.skip("No series present")
    s = next((x for x in series_list if x.get("tmdb_id")), None)
    if not s:
        pytest.skip("No TMDb-backed series present")
    r1 = requests.get(f"{BASE_URL}/api/series/{s['id']}/trailer", headers=headers, timeout=30)
    assert r1.status_code == 200, r1.text
    d1 = r1.json()
    assert "trailer_key" in d1
    if d1["trailer_key"]:
        r2 = requests.get(f"{BASE_URL}/api/series/{s['id']}/trailer", headers=headers, timeout=15)
        assert r2.json().get("source") == "cache"


# --- Auth required ---
def test_movie_trailer_requires_auth(movies):
    m = movies[0]
    r = requests.get(f"{BASE_URL}/api/movies/{m['id']}/trailer", timeout=15)
    assert r.status_code in (401, 403)
