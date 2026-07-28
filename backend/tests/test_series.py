"""Backend tests for Series (TV) feature: list, detail, episodes, favorites, TMDb tv import."""
import os
import pytest
import requests

from pathlib import Path
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent.parent / "frontend" / ".env")
except Exception:
    pass
BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or "").rstrip("/")
assert BASE_URL, "REACT_APP_BACKEND_URL must be set"
API = f"{BASE_URL}/api"

ADMIN = {"email": "admin@erdenflix.com", "password": "admin123"}
USER = {"email": "test@test.com", "password": "test123"}


def _login(creds):
    r = requests.post(f"{API}/auth/login", json=creds, timeout=15)
    if r.status_code == 200:
        return r.json()["token"]
    # try register for test user
    rr = requests.post(f"{API}/auth/register", json={"name": "Test", **creds}, timeout=15)
    assert rr.status_code == 200, rr.text
    return rr.json()["token"]


@pytest.fixture(scope="module")
def admin_token():
    return _login(ADMIN)


@pytest.fixture(scope="module")
def user_token():
    return _login(USER)


def h(t):
    return {"Authorization": f"Bearer {t}"}


# ---------- Status ----------
def test_tmdb_status_includes_series_counts(admin_token):
    r = requests.get(f"{API}/admin/tmdb/status", headers=h(admin_token), timeout=15)
    assert r.status_code == 200
    d = r.json()
    for k in ["total_series", "tmdb_series", "total_episodes"]:
        assert k in d, f"missing key {k}"
    assert d["total_series"] >= 40, f"expected >=40 series, got {d['total_series']}"
    assert d["total_episodes"] >= 1000, f"expected many episodes, got {d['total_episodes']}"


# ---------- Series list ----------
def test_series_list_returns_40_plus(user_token):
    r = requests.get(f"{API}/series", headers=h(user_token), timeout=30)
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert len(data) >= 40, f"expected >=40 series, got {len(data)}"
    s0 = data[0]
    for k in ["id", "title", "genres", "is_favorite"]:
        assert k in s0


def test_series_search(user_token):
    r = requests.get(f"{API}/series?search=a", headers=h(user_token), timeout=30)
    assert r.status_code == 200
    assert len(r.json()) > 0


def test_series_genre_filter(user_token):
    r = requests.get(f"{API}/series?genre=Dram", headers=h(user_token), timeout=30)
    assert r.status_code == 200
    for s in r.json()[:5]:
        assert "Dram" in s["genres"]


# ---------- Series detail + episodes ----------
def test_series_detail_and_episodes_sorted(user_token):
    r = requests.get(f"{API}/series", headers=h(user_token), timeout=30)
    series_list = r.json()
    # pick a series that has episodes
    target = None
    for s in series_list:
        er = requests.get(f"{API}/series/{s['id']}/episodes", headers=h(user_token), timeout=30)
        if er.status_code == 200 and len(er.json()) > 1:
            target = (s, er.json())
            break
    assert target, "No series with episodes found"
    s, eps = target
    # detail
    dr = requests.get(f"{API}/series/{s['id']}", headers=h(user_token), timeout=15)
    assert dr.status_code == 200
    d = dr.json()
    assert d["id"] == s["id"]
    # verify sort by (season_number, episode_number) ascending
    prev = (-1, -1)
    for e in eps:
        cur = (e["season_number"], e["episode_number"])
        assert cur >= prev, f"episodes not sorted: {prev} -> {cur}"
        prev = cur
    # verify episode fields
    e0 = eps[0]
    for k in ["id", "series_id", "season_number", "episode_number", "title"]:
        assert k in e0


def test_series_not_found(user_token):
    r = requests.get(f"{API}/series/nonexistent-id-xyz", headers=h(user_token), timeout=15)
    assert r.status_code == 404


# ---------- Series favorites ----------
def test_series_favorite_add_remove(user_token):
    r = requests.get(f"{API}/series", headers=h(user_token), timeout=30)
    sid = r.json()[0]["id"]

    # add
    a = requests.post(f"{API}/series/{sid}/favorite", headers=h(user_token), timeout=15)
    assert a.status_code == 200

    # verify is_favorite true via detail
    d = requests.get(f"{API}/series/{sid}", headers=h(user_token), timeout=15).json()
    assert d["is_favorite"] is True

    # remove
    rm = requests.delete(f"{API}/series/{sid}/favorite", headers=h(user_token), timeout=15)
    assert rm.status_code == 200

    d2 = requests.get(f"{API}/series/{sid}", headers=h(user_token), timeout=15).json()
    assert d2["is_favorite"] is False


def test_movie_favorites_independent_from_series(user_token):
    """Series favorite endpoint should not affect movie favorites and vice versa."""
    sr = requests.get(f"{API}/series", headers=h(user_token), timeout=30).json()
    sid = sr[0]["id"]
    requests.post(f"{API}/series/{sid}/favorite", headers=h(user_token), timeout=15)

    # movie favorites should not include this series id
    fav = requests.get(f"{API}/favorites", headers=h(user_token), timeout=15)
    assert fav.status_code == 200
    ids = [m["id"] for m in fav.json()]
    assert sid not in ids
    # cleanup
    requests.delete(f"{API}/series/{sid}/favorite", headers=h(user_token), timeout=15)


# ---------- Admin-only TV import ----------
def test_tv_import_requires_admin(user_token):
    r = requests.post(f"{API}/admin/tmdb/import-tv?category=popular&pages=1&fetch_episodes=false",
                      headers=h(user_token), timeout=30)
    assert r.status_code == 403


def test_tv_import_admin_ok(admin_token):
    # fetch_episodes=false to keep test fast; existing series will be duplicates
    r = requests.post(f"{API}/admin/tmdb/import-tv?category=popular&pages=1&fetch_episodes=false",
                      headers=h(admin_token), timeout=120)
    assert r.status_code == 200, r.text
    d = r.json()
    for k in ["imported", "skipped_duplicates", "episodes_added"]:
        assert k in d


def test_tv_import_invalid_category(admin_token):
    r = requests.post(f"{API}/admin/tmdb/import-tv?category=bogus&pages=1",
                      headers=h(admin_token), timeout=30)
    assert r.status_code == 400


# ---------- Regression: movies still ok ----------
def test_movies_still_425_plus(user_token):
    r = requests.get(f"{API}/movies", headers=h(user_token), timeout=30)
    assert r.status_code == 200
    assert len(r.json()) >= 425
