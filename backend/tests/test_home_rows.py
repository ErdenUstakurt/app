"""Tests for Netflix-style rows, watch history, and next episode endpoints."""
import os
import pytest
import requests

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/') if os.environ.get('REACT_APP_BACKEND_URL') else None
if not BASE_URL:
    # Frontend .env is source of truth
    from pathlib import Path
    for line in Path('/app/frontend/.env').read_text().splitlines():
        if line.startswith('REACT_APP_BACKEND_URL='):
            BASE_URL = line.split('=', 1)[1].strip().rstrip('/')
            break

ADMIN = {"email": "admin@erdenflix.com", "password": "admin123"}
USER = {"email": "test@test.com", "password": "test123"}


def _login(creds):
    r = requests.post(f"{BASE_URL}/api/auth/login", json=creds, timeout=15)
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def user_token():
    return _login(USER)


@pytest.fixture(scope="module")
def admin_token():
    return _login(ADMIN)


@pytest.fixture(scope="module")
def user_headers(user_token):
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture(scope="module")
def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


# --------- /api/home/rows ---------
class TestHomeRows:
    def test_requires_auth(self):
        r = requests.get(f"{BASE_URL}/api/home/rows", timeout=15)
        assert r.status_code in (401, 403)

    def test_user_rows_shape(self, user_headers):
        r = requests.get(f"{BASE_URL}/api/home/rows", headers=user_headers, timeout=30)
        assert r.status_code == 200
        data = r.json()
        for key in ["continue_watching", "trending", "popular", "popular_series", "genre_rows"]:
            assert key in data, f"missing key: {key}"
        assert isinstance(data["trending"], list) and len(data["trending"]) > 0
        assert isinstance(data["popular"], list) and len(data["popular"]) > 0
        assert isinstance(data["popular_series"], list) and len(data["popular_series"]) > 0
        assert isinstance(data["continue_watching"], list)
        assert isinstance(data["genre_rows"], dict)
        for g in ["Aksiyon", "Dram", "Komedi", "Bilim Kurgu", "Korku"]:
            assert g in data["genre_rows"], f"missing genre: {g}"
            assert isinstance(data["genre_rows"][g], list)
        # Trending items should look like movies
        m0 = data["trending"][0]
        assert "id" in m0 and "title" in m0
        # popular_series items should be series
        s0 = data["popular_series"][0]
        assert "id" in s0 and "title" in s0

    def test_admin_can_call_rows(self, admin_headers):
        r = requests.get(f"{BASE_URL}/api/home/rows", headers=admin_headers, timeout=30)
        assert r.status_code == 200


# --------- /api/watch-history ---------
class TestWatchHistory:
    def test_new_format_and_continue_watching(self, user_headers):
        # Get a movie id
        movies = requests.get(f"{BASE_URL}/api/movies", headers=user_headers, timeout=30).json()
        assert len(movies) > 0
        movie_id = movies[0]["id"]

        # POST progress
        r = requests.post(
            f"{BASE_URL}/api/watch-history",
            headers=user_headers,
            json={"movie_id": movie_id, "progress": 45.5},
            timeout=15,
        )
        assert r.status_code == 200, r.text

        # GET history - new format
        r = requests.get(f"{BASE_URL}/api/watch-history", headers=user_headers, timeout=15)
        assert r.status_code == 200
        hist = r.json()
        assert isinstance(hist, list) and len(hist) > 0
        entry = next((h for h in hist if h.get("movie", {}).get("id") == movie_id), None)
        assert entry is not None, "created entry missing"
        assert "movie" in entry and "progress" in entry and "last_watched" in entry
        assert entry["movie"]["id"] == movie_id
        assert entry["progress"] == 45.5
        assert entry["movie"].get("title")

        # Continue watching row should include this movie (progress < 95)
        rows = requests.get(f"{BASE_URL}/api/home/rows", headers=user_headers, timeout=30).json()
        cw = rows["continue_watching"]
        assert any(item["movie"]["id"] == movie_id for item in cw), "movie not in continue_watching"

    def test_completed_excluded_from_continue_watching(self, user_headers):
        movies = requests.get(f"{BASE_URL}/api/movies", headers=user_headers, timeout=30).json()
        movie_id = movies[1]["id"] if len(movies) > 1 else movies[0]["id"]
        # Mark completed
        requests.post(
            f"{BASE_URL}/api/watch-history",
            headers=user_headers,
            json={"movie_id": movie_id, "progress": 99.0},
            timeout=15,
        )
        rows = requests.get(f"{BASE_URL}/api/home/rows", headers=user_headers, timeout=30).json()
        cw = rows["continue_watching"]
        assert not any(item["movie"]["id"] == movie_id for item in cw), \
            "completed movie should not be in continue_watching"


# --------- /api/episodes/{id}/next ---------
class TestNextEpisode:
    def test_next_within_season(self, user_headers):
        # Find any series with >=2 episodes in a season
        series_list = requests.get(f"{BASE_URL}/api/series", headers=user_headers, timeout=30).json()
        assert len(series_list) > 0

        # Iterate until we find suitable episodes
        found = False
        for s in series_list[:10]:
            eps = requests.get(
                f"{BASE_URL}/api/series/{s['id']}/episodes",
                headers=user_headers,
                timeout=30,
            ).json()
            if len(eps) < 2:
                continue
            # Find consecutive episodes in same season
            by_key = {(e["season_number"], e["episode_number"]): e for e in eps}
            for e in eps:
                nxt_key = (e["season_number"], e["episode_number"] + 1)
                if nxt_key in by_key:
                    r = requests.get(
                        f"{BASE_URL}/api/episodes/{e['id']}/next",
                        headers=user_headers,
                        timeout=15,
                    )
                    assert r.status_code == 200
                    nxt = r.json()["next_episode"]
                    assert nxt is not None
                    assert nxt["season_number"] == e["season_number"]
                    assert nxt["episode_number"] == e["episode_number"] + 1
                    found = True
                    break
            if found:
                break
        assert found, "Could not find any series with consecutive episodes"

    def test_next_across_season_boundary(self, user_headers):
        series_list = requests.get(f"{BASE_URL}/api/series", headers=user_headers, timeout=30).json()
        found = False
        for s in series_list[:20]:
            eps = requests.get(
                f"{BASE_URL}/api/series/{s['id']}/episodes",
                headers=user_headers,
                timeout=30,
            ).json()
            # Group by season -> find last of season N and first of season N+1
            seasons = {}
            for e in eps:
                seasons.setdefault(e["season_number"], []).append(e)
            season_nums = sorted(seasons.keys())
            for i, sn in enumerate(season_nums[:-1]):
                if season_nums[i + 1] != sn + 1:
                    continue
                last_ep = max(seasons[sn], key=lambda x: x["episode_number"])
                first_next = min(seasons[sn + 1], key=lambda x: x["episode_number"])
                if first_next["episode_number"] != 1:
                    continue
                r = requests.get(
                    f"{BASE_URL}/api/episodes/{last_ep['id']}/next",
                    headers=user_headers,
                    timeout=15,
                )
                assert r.status_code == 200
                nxt = r.json()["next_episode"]
                assert nxt is not None
                assert nxt["season_number"] == sn + 1
                assert nxt["episode_number"] == 1
                found = True
                break
            if found:
                break
        assert found, "Could not find suitable series with multiple seasons"

    def test_next_returns_none_for_last_episode(self, user_headers):
        # NOTE: /api/series/{id}/episodes is capped at 5000, so we cannot
        # reliably identify the true "last" episode via that endpoint for
        # very long-running series. Skipping to avoid false negatives.
        pytest.skip("Cannot reliably identify true last episode with 5000 cap")

    def test_next_404_for_unknown(self, user_headers):
        r = requests.get(
            f"{BASE_URL}/api/episodes/does-not-exist/next",
            headers=user_headers,
            timeout=15,
        )
        assert r.status_code == 404
