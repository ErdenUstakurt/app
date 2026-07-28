"""Tests for GET /api/admin/episodes/match filename->episode matching endpoint."""
import os
import pytest
import requests


def _load_frontend_env():
    path = "/app/frontend/.env"
    if os.path.exists(path):
        with open(path) as fh:
            for line in fh:
                if line.strip().startswith("REACT_APP_BACKEND_URL="):
                    return line.strip().split("=", 1)[1]
    return ""


BASE_URL = (os.environ.get('REACT_APP_BACKEND_URL') or _load_frontend_env()).rstrip('/')
assert BASE_URL, "REACT_APP_BACKEND_URL not set"
API = f"{BASE_URL}/api"

ADMIN_EMAIL = "admin@erdenflix.com"
ADMIN_PASSWORD = "admin123"
USER_EMAIL = "test@test.com"
USER_PASSWORD = "test123"


@pytest.fixture(scope="module")
def admin_token():
    r = requests.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=10)
    if r.status_code != 200:
        requests.post(f"{API}/admin/create-first-admin", timeout=10)
        r = requests.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=10)
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def user_token():
    r = requests.post(f"{API}/auth/login", json={"email": USER_EMAIL, "password": USER_PASSWORD}, timeout=10)
    if r.status_code != 200:
        requests.post(f"{API}/auth/register", json={
            "name": "Test User", "email": USER_EMAIL, "password": USER_PASSWORD
        }, timeout=10)
        r = requests.post(f"{API}/auth/login", json={"email": USER_EMAIL, "password": USER_PASSWORD}, timeout=10)
    assert r.status_code == 200, r.text
    return r.json()["token"]


def _match(token, filename):
    return requests.get(
        f"{API}/admin/episodes/match",
        params={"filename": filename},
        headers={"Authorization": f"Bearer {token}"} if token else {},
        timeout=15,
    )


# ---- Auth gating ----
class TestAuthGating:
    def test_no_auth_returns_401_or_403(self):
        r = requests.get(f"{API}/admin/episodes/match", params={"filename": "Breaking Bad S01E01.mp4"}, timeout=10)
        assert r.status_code in (401, 403), r.text

    def test_regular_user_returns_403(self, user_token):
        r = _match(user_token, "Breaking Bad S01E01.mp4")
        assert r.status_code == 403, r.text


# ---- Matching logic ----
class TestEpisodeMatching:
    def test_breaking_bad_s01e01_matched(self, admin_token):
        r = _match(admin_token, "Breaking Bad S01E01.mp4")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["matched"] is True, data
        assert data["series_title"].lower() == "breaking bad"
        assert data["season_number"] == 1
        assert data["episode_number"] == 1
        # required response fields
        for key in ["episode_id", "series_id", "episode_title", "already_uploaded", "series_query"]:
            assert key in data, f"Missing '{key}' in {data}"
        assert isinstance(data["already_uploaded"], bool)

    def test_better_call_saul_dotted_with_quality(self, admin_token):
        r = _match(admin_token, "Better.Call.Saul.S02E03.1080p.mp4")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["matched"] is True, data
        assert "better call saul" in data["series_title"].lower()
        assert data["season_number"] == 2
        assert data["episode_number"] == 3
        # quality tag must be stripped from series_query
        assert "1080p" not in data.get("series_query", "").lower()

    def test_friends_1x05_pattern_parsed_even_if_series_missing(self, admin_token):
        r = _match(admin_token, "Friends.1x05.mkv")
        assert r.status_code == 200, r.text
        data = r.json()
        # If Friends not in DB, matched=false but season/episode were parsed
        if not data["matched"]:
            assert data.get("season") == 1
            assert data.get("episode") == 5
            reason = data.get("reason", "")
            assert "Dizi bulunamadı" in reason or "bulunamadı" in reason
        else:
            assert data["season_number"] == 1
            assert data["episode_number"] == 5

    def test_lost_season_episode_verbose_pattern(self, admin_token):
        r = _match(admin_token, "Lost Season 3 Episode 5.mp4")
        assert r.status_code == 200, r.text
        data = r.json()
        # Pattern should be parsed regardless of whether Lost is in DB
        if data["matched"]:
            assert data["season_number"] == 3
            assert data["episode_number"] == 5
        else:
            # Either series not found or episode not found — either way S/E should be present
            assert data.get("season") == 3 or data.get("season_number") == 3
            assert data.get("episode") == 5 or data.get("episode_number") == 5

    def test_no_season_episode_info(self, admin_token):
        r = _match(admin_token, "SomeRandomVideo.mp4")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["matched"] is False
        assert data.get("reason") == "Sezon/bölüm bilgisi bulunamadı"

    def test_response_shape_matched(self, admin_token):
        r = _match(admin_token, "Breaking Bad S01E01.mp4")
        data = r.json()
        expected_keys = {
            "matched", "episode_id", "series_title", "series_id",
            "season_number", "episode_number", "episode_title",
            "already_uploaded", "series_query",
        }
        assert expected_keys.issubset(data.keys()), f"Missing keys: {expected_keys - set(data.keys())}"
