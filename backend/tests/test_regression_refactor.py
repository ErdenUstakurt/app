"""Regression tests after refactor + security fixes (iteration 9).

Covers:
- Auth (login/register/me) still working
- Admin gating via _require_admin (403 for non-admin)
- Filename validation MAX_FILENAME_LEN (400)
- Movie match / Episode match (clean query + unmatched keys)
- Trailer endpoints (source=cache vs tmdb)
- Prefetch endpoint idempotency
- Home rows shape
- Favorites & watch-history smoke
"""
import os
import time
import pytest
import requests

def _load_backend_url():
    v = os.environ.get('REACT_APP_BACKEND_URL')
    if v:
        return v.rstrip('/')
    # Fallback: read from frontend/.env
    path = '/app/frontend/.env'
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                if line.startswith('REACT_APP_BACKEND_URL='):
                    return line.split('=', 1)[1].strip().rstrip('/')
    raise RuntimeError("REACT_APP_BACKEND_URL not set")

BASE_URL = _load_backend_url()
API = f"{BASE_URL}/api"

ADMIN = {"email": "admin@erdenflix.com", "password": "admin123"}
USER = {"email": "test@test.com", "password": "test123"}


@pytest.fixture(scope="module")
def admin_token():
    r = requests.post(f"{API}/auth/login", json=ADMIN, timeout=30)
    assert r.status_code == 200, r.text
    j = r.json()
    return j.get("access_token") or j.get("token")


@pytest.fixture(scope="module")
def user_token():
    r = requests.post(f"{API}/auth/login", json=USER, timeout=30)
    assert r.status_code == 200, r.text
    j = r.json()
    return j.get("access_token") or j.get("token")


def _h(tok):
    return {"Authorization": f"Bearer {tok}"}


# ---------- Auth ----------
class TestAuth:
    def test_login_admin(self, admin_token):
        assert admin_token and len(admin_token) > 10

    def test_login_bad_credentials(self):
        r = requests.post(f"{API}/auth/login", json={"email": "admin@erdenflix.com", "password": "wrong"}, timeout=30)
        assert r.status_code in (400, 401)

    def test_auth_me_admin(self, admin_token):
        r = requests.get(f"{API}/auth/me", headers=_h(admin_token), timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert data["email"] == ADMIN["email"]
        assert data["role"] == "admin"

    def test_auth_me_user(self, user_token):
        r = requests.get(f"{API}/auth/me", headers=_h(user_token), timeout=30)
        assert r.status_code == 200
        assert r.json()["role"] != "admin"

    def test_register_and_login(self):
        email = f"test_reg_{int(time.time())}@example.com"
        r = requests.post(f"{API}/auth/register", json={"email": email, "password": "pass1234", "name": "Reg"}, timeout=30)
        # Registration might return 200 or 201
        assert r.status_code in (200, 201), r.text
        # Login with the new user
        r2 = requests.post(f"{API}/auth/login", json={"email": email, "password": "pass1234"}, timeout=30)
        assert r2.status_code == 200
        j = r2.json()
        assert "access_token" in j or "token" in j


# ---------- Admin gating (_require_admin) ----------
class TestAdminGating:
    endpoints = [
        ("GET", "/admin/movies/match?filename=Matrix.mp4"),
        ("GET", "/admin/episodes/match?filename=Breaking%20Bad%20S01E01.mp4"),
    ]

    def test_no_auth_returns_401_or_403(self):
        for method, ep in self.endpoints:
            r = requests.request(method, f"{API}{ep}", timeout=30)
            assert r.status_code in (401, 403), f"{ep} => {r.status_code}"

    def test_regular_user_returns_403(self, user_token):
        for method, ep in self.endpoints:
            r = requests.request(method, f"{API}{ep}", headers=_h(user_token), timeout=30)
            assert r.status_code == 403, f"{ep} => {r.status_code}"

    def test_admin_returns_200(self, admin_token):
        for method, ep in self.endpoints:
            r = requests.request(method, f"{API}{ep}", headers=_h(admin_token), timeout=30)
            assert r.status_code == 200, f"{ep} => {r.status_code} {r.text[:200]}"


# ---------- Filename validation ----------
class TestFilenameValidation:
    def test_long_filename_movie_match_returns_400(self, admin_token):
        long_name = "A" * 301 + ".mp4"
        r = requests.get(f"{API}/admin/movies/match", params={"filename": long_name}, headers=_h(admin_token), timeout=30)
        assert r.status_code == 400

    def test_long_filename_episode_match_returns_400(self, admin_token):
        long_name = "A" * 301 + " S01E01.mp4"
        r = requests.get(f"{API}/admin/episodes/match", params={"filename": long_name}, headers=_h(admin_token), timeout=30)
        assert r.status_code == 400

    def test_boundary_300_char_allowed(self, admin_token):
        # exactly 300 chars including extension should pass validation (may still be unmatched)
        name = "M" * 296 + ".mp4"
        assert len(name) == 300
        r = requests.get(f"{API}/admin/movies/match", params={"filename": name}, headers=_h(admin_token), timeout=30)
        assert r.status_code == 200


# ---------- Movie match ----------
class TestMovieMatch:
    def test_matrix_matches(self, admin_token):
        r = requests.get(f"{API}/admin/movies/match", params={"filename": "Matrix.mp4"}, headers=_h(admin_token), timeout=30)
        assert r.status_code == 200
        data = r.json()
        # Must have a query cleaned
        assert "query" in data or "matched" in data

    def test_dark_knight_clean_query(self, admin_token):
        r = requests.get(f"{API}/admin/movies/match",
                         params={"filename": "The.Dark.Knight.2008.1080p.mp4"},
                         headers=_h(admin_token), timeout=30)
        assert r.status_code == 200
        data = r.json()
        # Cleaned query should contain "Dark Knight" (article stripped, year and quality removed)
        q = (data.get("query") or data.get("series_query") or "").lower()
        assert "dark knight" in q, f"Query not cleaned: {data}"
        # Year and quality tokens must be gone
        assert "2008" not in q
        assert "1080p" not in q


# ---------- Episode match ----------
class TestEpisodeMatch:
    def test_breaking_bad_s01e01_matches(self, admin_token):
        r = requests.get(f"{API}/admin/episodes/match",
                         params={"filename": "Breaking Bad S01E01.mp4"},
                         headers=_h(admin_token), timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert data.get("matched") is True, data
        assert data.get("season_number") == 1
        assert data.get("episode_number") == 1
        assert data.get("series_title", "").lower().startswith("breaking bad")

    def test_unmatched_uses_season_number_key(self, admin_token):
        # Non-existent series but valid S/E pattern -> unmatched branch
        r = requests.get(f"{API}/admin/episodes/match",
                         params={"filename": "NonExistentXYZShow S05E10.mp4"},
                         headers=_h(admin_token), timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert data.get("matched") is False
        # New key names (bug fix)
        assert data.get("season_number") == 5, f"expected season_number=5, got {data}"
        assert data.get("episode_number") == 10, f"expected episode_number=10, got {data}"
        # Old keys should be absent
        assert "season" not in data or data.get("season") is None
        assert "episode" not in data or data.get("episode") is None

    def test_no_se_pattern(self, admin_token):
        r = requests.get(f"{API}/admin/episodes/match",
                         params={"filename": "SomeRandomVideo.mp4"},
                         headers=_h(admin_token), timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert data.get("matched") is False


# ---------- Trailer endpoints (_fetch_trailer_key helper) ----------
class TestTrailer:
    @pytest.fixture(scope="class")
    def a_movie_id(self, user_token):
        r = requests.get(f"{API}/movies", headers=_h(user_token), timeout=30)
        assert r.status_code == 200
        movies = r.json()
        assert len(movies) > 0, "No movies in DB"
        return movies[0]["id"]

    @pytest.fixture(scope="class")
    def a_series_id(self, user_token):
        r = requests.get(f"{API}/series", headers=_h(user_token), timeout=30)
        assert r.status_code == 200
        series = r.json()
        assert len(series) > 0, "No series in DB"
        return series[0]["id"]

    def test_movie_trailer(self, a_movie_id, user_token):
        r = requests.get(f"{API}/movies/{a_movie_id}/trailer", headers=_h(user_token), timeout=60)
        assert r.status_code == 200
        data = r.json()
        assert "trailer_key" in data or "key" in data
        if "source" in data:
            assert data["source"] in ("cache", "tmdb", None)

    def test_movie_trailer_second_call_cached(self, a_movie_id, user_token):
        requests.get(f"{API}/movies/{a_movie_id}/trailer", headers=_h(user_token), timeout=60)
        r = requests.get(f"{API}/movies/{a_movie_id}/trailer", headers=_h(user_token), timeout=30)
        assert r.status_code == 200
        data = r.json()
        if data.get("trailer_key") or data.get("key"):
            assert data.get("source") in ("cache", None), data

    def test_series_trailer(self, a_series_id, user_token):
        r = requests.get(f"{API}/series/{a_series_id}/trailer", headers=_h(user_token), timeout=60)
        assert r.status_code == 200


# ---------- Prefetch ----------
class TestPrefetch:
    def test_prefetch_non_admin_forbidden(self, user_token):
        r = requests.post(f"{API}/admin/tmdb/prefetch-trailers",
                          headers=_h(user_token), timeout=30)
        assert r.status_code == 403

    def test_prefetch_admin_ok(self, admin_token):
        r = requests.post(f"{API}/admin/tmdb/prefetch-trailers",
                          headers=_h(admin_token), timeout=120)
        assert r.status_code == 200
        data = r.json()
        # Should return summary
        assert isinstance(data, dict)

    def test_prefetch_idempotent(self, admin_token):
        r1 = requests.post(f"{API}/admin/tmdb/prefetch-trailers",
                           headers=_h(admin_token), timeout=120)
        assert r1.status_code == 200
        r2 = requests.post(f"{API}/admin/tmdb/prefetch-trailers",
                           headers=_h(admin_token), timeout=120)
        assert r2.status_code == 200


# ---------- Home rows ----------
class TestHomeRows:
    def test_home_rows_shape(self, user_token):
        r = requests.get(f"{API}/home/rows", headers=_h(user_token), timeout=60)
        assert r.status_code == 200
        data = r.json()
        for key in ("trending", "popular", "popular_series", "genre_rows", "continue_watching"):
            assert key in data, f"Missing key {key} in {list(data.keys())}"
        assert isinstance(data["genre_rows"], (list, dict))


# ---------- Favorites & Watch History smoke ----------
class TestUserData:
    def test_favorites_list(self, user_token):
        r = requests.get(f"{API}/favorites", headers=_h(user_token), timeout=30)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_watch_history_list(self, user_token):
        r = requests.get(f"{API}/watch-history", headers=_h(user_token), timeout=30)
        assert r.status_code == 200
        assert isinstance(r.json(), list)
