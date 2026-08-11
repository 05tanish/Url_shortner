"""API tests for the URL Shortener.

Uses an in-memory SQLite database so tests run without a real PostgreSQL
instance.  The FastAPI dependency-injection system swaps in a test session
for every request.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

# In-memory SQLite for fast, isolated tests.
SQLALCHEMY_TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    """Yield a test-scoped database session."""
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    """Create tables before each test and drop them afterwards to ensure
    test isolation."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


# -------------------------------------------------------------------
# Test 1 — Creating a shortened URL
# -------------------------------------------------------------------


def test_shorten_url_returns_201_with_short_code_and_short_url():
    """POST /shorten with a valid URL should return 201 and include both
    short_code and short_url in the response body."""
    response = client.post("/shorten", json={"url": "https://www.example.com/long/path"})

    assert response.status_code == 201

    data = response.json()
    assert "short_code" in data
    assert "short_url" in data
    assert len(data["short_code"]) >= 6
    assert data["short_code"] in data["short_url"]


# -------------------------------------------------------------------
# Test 2 — Redirect resolves to the original URL
# -------------------------------------------------------------------


def test_redirect_resolves_to_original_url():
    """GET /{short_code} should issue a 302 redirect to the original URL
    that was shortened."""
    original_url = "https://www.example.com/redirect-test"
    create_response = client.post("/shorten", json={"url": original_url})
    short_code = create_response.json()["short_code"]

    # follow_redirects=False so we can inspect the 302 response directly.
    redirect_response = client.get(f"/{short_code}", follow_redirects=False)

    assert redirect_response.status_code == 302
    assert redirect_response.headers["location"] == original_url


# -------------------------------------------------------------------
# Test 3 — Unknown short code returns 404
# -------------------------------------------------------------------


def test_unknown_short_code_returns_404():
    """GET with a short code that does not exist should return 404."""
    response = client.get("/doesnotexist", follow_redirects=False)

    assert response.status_code == 404
    assert response.json()["detail"] == "Short URL not found"


# -------------------------------------------------------------------
# Test 4 — Invalid URL is rejected
# -------------------------------------------------------------------


def test_invalid_url_is_rejected():
    """POST /shorten with an invalid URL should return 422."""
    response = client.post("/shorten", json={"url": "not-a-valid-url"})

    assert response.status_code == 422


def test_missing_url_field_is_rejected():
    """POST /shorten with a missing url field should return 422."""
    response = client.post("/shorten", json={})

    assert response.status_code == 422


def test_ftp_url_is_rejected():
    """POST /shorten should reject non-HTTP(S) schemes like ftp://."""
    response = client.post("/shorten", json={"url": "ftp://files.example.com/file"})

    assert response.status_code == 422
