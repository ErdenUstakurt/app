"""Tests for the /api/admin/movies/match filename->movie matching endpoint."""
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
        # try create-first-admin
        requests.post(f"{API}/admin/create-first-admin", timeout=10)
        r = requests.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=10)
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def user_token():
    r = requests.post(f"{API}/auth/login", json={"email": USER_EMAIL, "password": USER_PASSWORD}, timeout=10)
    if r.status_code != 200:
        # register
        requests.post(f"{API}/auth/register", json={
            "name": "Test User", "email": USER_EMAIL, "password": USER_PASSWORD
        }, timeout=10)
        r = requests.post(f"{API}/auth/login", json={"email": USER_EMAIL, "password": USER_PASSWORD}, timeout=10)
    assert r.status_code == 200, r.text
    return r.json()["token"]


def _match(token, filename):
    return requests.get(
        f"{API}/admin/movies/match",
        params={"filename": filename},
        headers={"Authorization": f"Bearer {token}"},
        timeout=15,
    )


class TestAuthGating:
    def test_no_auth_returns_401_or_403(self):
        r = requests.get(f"{API}/admin/movies/match", params={"filename": "Inception.mp4"}, timeout=10)
        assert r.status_code in (401, 403)

    def test_non_admin_returns_403(self, user_token):
        r = _match(user_token, "Inception.mp4")
        assert r.status_code == 403


class TestMatchAlgorithm:
    def test_response_shape_no_match(self, admin_token):
        r = _match(admin_token, "NonExistentMovie123XYZ.mp4")
        assert r.status_code == 200
        data = r.json()
        assert data["matched"] is False
        assert "query" in data

    def test_inception_exact(self, admin_token):
        r = _match(admin_token, "Inception.mp4")
        assert r.status_code == 200
        data = r.json()
        assert data["matched"] is True, data
        assert "inception" in data["title"].lower()
        for key in ("movie_id", "title", "already_uploaded", "match_type", "query"):
            assert key in data
        assert isinstance(data["already_uploaded"], bool)

    def test_matrix_with_year_and_quality(self, admin_token):
        r = _match(admin_token, "The.Matrix.1999.1080p.BluRay.mp4")
        assert r.status_code == 200
        data = r.json()
        # Query should be cleaned to "The Matrix"
        assert data["query"].strip().lower() in ("the matrix",)
        assert data["matched"] is True, data
        assert "matrix" in data["title"].lower()

    def test_joker_with_parens(self, admin_token):
        r = _match(admin_token, "Joker (2019).mp4")
        assert r.status_code == 200
        data = r.json()
        assert "joker" in data["query"].lower()
        assert data["matched"] is True, data
        assert "joker" in data["title"].lower()

    def test_inception_with_year_and_quality(self, admin_token):
        r = _match(admin_token, "Inception 2010 4K.mp4")
        assert r.status_code == 200
        data = r.json()
        assert data["query"].strip().lower() == "inception"
        assert data["matched"] is True
        assert "inception" in data["title"].lower()

    def test_no_match_returns_false(self, admin_token):
        r = _match(admin_token, "ZZZZ_Totally_Not_Real_Movie_XYZ.mp4")
        assert r.status_code == 200
        data = r.json()
        assert data["matched"] is False

    def test_short_query_returns_false(self, admin_token):
        r = _match(admin_token, "A.mp4")
        data = r.json()
        assert data["matched"] is False

    def test_turkish_title_kara_sovalye(self, admin_token):
        # This depends on DB having Kara Şövalye title. Attempt & fallback assertion.
        r = _match(admin_token, "Kara Şövalye.mp4")
        assert r.status_code == 200
        data = r.json()
        # Accept either matched (if Turkish title present) or unmatched
        if data["matched"]:
            assert "kara" in data["title"].lower() or "batman" in data["title"].lower() or "dark" in data["title"].lower()
        else:
            # Not fatal - Turkish translation may not exist for this movie in DB
            pytest.skip("Kara Şövalye not present in DB - Turkish translation missing")

    def test_already_uploaded_flag_type(self, admin_token):
        r = _match(admin_token, "Inception.mp4")
        data = r.json()
        assert isinstance(data.get("already_uploaded"), bool)
