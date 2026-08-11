# URL Shortener API

## Overview

A simple REST API that creates shortened URLs and redirects users to the original destination. Built with **FastAPI** and **PostgreSQL** 

Submit a long URL → receive a short code → visit the short URL → get redirected.

## Features

- **Shorten URLs** — `POST /shorten` accepts a URL and returns a unique short code.
- **Redirect** — `GET /{short_code}` redirects (HTTP 302) to the original URL.
- **Validation** — Only valid `http://` and `https://` URLs are accepted.
- **Persistent storage** — URL mappings are stored in PostgreSQL.
- **Auto-generated docs** — Interactive Swagger UI at `/docs` and ReDoc at `/redoc`.
- **Docker support** — One command to start both the API and database.

## Technology Stack

| Technology     | Purpose                                |
|----------------|----------------------------------------|
| Python         | Main programming language              |
| FastAPI        | Build the REST API                     |
| PostgreSQL     | Store URL mappings persistently        |
| SQLAlchemy     | Connect Python to PostgreSQL using ORM |
| Pydantic       | Validate requests and responses        |
| Uvicorn        | Run the FastAPI application            |
| Pytest         | Automated API testing                  |
| Docker         | Consistent development environment     |
| Docker Compose | Run API and PostgreSQL together        |

## Why These Technologies?

- **FastAPI** was chosen because it provides automatic request validation (via Pydantic), built-in OpenAPI documentation, and async support — all with minimal boilerplate.
- **PostgreSQL** is a reliable relational database that enforces data integrity through constraints like `UNIQUE` on the short code column.
- **SQLAlchemy 2.x** provides a Pythonic ORM layer, eliminating raw SQL and reducing the risk of SQL injection.
- **Pydantic** validates incoming data at the API boundary so invalid URLs never reach the database.
- **Docker Compose** lets reviewers start the entire stack with a single command, without installing PostgreSQL locally.

## Architecture

```
Client
  │
  ├── POST /shorten  ──→  Validate URL  ──→  Generate short code  ──→  Store in PostgreSQL  ──→  Return short URL
  │
  └── GET /{code}    ──→  Query PostgreSQL  ──→  302 Redirect (or 404)
```

The API is a single FastAPI application that connects directly to PostgreSQL. There are no additional services, queues, or caches.

## Project Structure

```
url-shortener-api/
│
├── app/
│   ├── __init__.py      # Package marker
│   ├── main.py          # FastAPI app, endpoints, startup
│   ├── database.py      # Engine, session factory, get_db dependency
│   ├── models.py        # SQLAlchemy ORM model (URL table)
│   ├── schemas.py       # Pydantic request/response models
│   ├── config.py        # Environment variable configuration
│   └── utils.py         # Short-code generation logic
│
├── tests/
│   ├── __init__.py      # Package marker
│   └── test_api.py      # Pytest API tests
│
├── .env.example         # Example environment variables
├── .gitignore           # Git ignore rules
├── requirements.txt     # Python dependencies
├── Dockerfile           # Container image for the API
├── docker-compose.yml   # Multi-service setup (API + PostgreSQL)
└── README.md            # This file
```

## Prerequisites

- **Docker & Docker Compose** (recommended) — no other dependencies needed.

Or, for local development:

- Python 3.10+
- PostgreSQL 14+ (running and accessible)

## Environment Variables

| Variable       | Description                          | Default                                                |
|----------------|--------------------------------------|--------------------------------------------------------|
| `DATABASE_URL` | PostgreSQL connection string         | `postgresql://postgres:postgres@localhost:5432/urlshortener` |
| `BASE_URL`     | Public base URL for generated links  | `http://localhost:8000`                                |

Copy the example file and adjust if needed:

```bash
cp .env.example .env
```

> **Note:** When running with Docker Compose, environment variables are set in `docker-compose.yml` and you do not need a `.env` file.

## Running with Docker

This is the easiest way — no local Python or PostgreSQL installation required.

```bash
docker compose up --build
```

The API will be available at:

- **API:** http://localhost:8000
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

To stop:

```bash
docker compose down
```

> **Database host:** Inside Docker Compose, the API connects to PostgreSQL using the service name `db` (not `localhost`). This is configured automatically in `docker-compose.yml`.

## Running Locally

1. **Create and activate a virtual environment:**

```bash
python -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows
```

2. **Install dependencies:**

```bash
pip install -r requirements.txt
```

3. **Set up environment variables:**

```bash
cp .env.example .env
```

Edit `.env` if your PostgreSQL credentials or host differ from the defaults.

> **Database host:** When running locally, the API connects to PostgreSQL on `localhost`. Make sure PostgreSQL is running and the `urlshortener` database exists.

4. **Create the database** (if it doesn't exist):

```sql
CREATE DATABASE urlshortener;
```

5. **Start the API:**

```bash
uvicorn app.main:app --reload
```

The API will be available at http://localhost:8000.

## API Documentation

FastAPI automatically generates interactive documentation:

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## API Endpoints

### POST /shorten

Create a shortened URL.

**Request:**

```json
{
  "url": "https://www.example.com/some/long/path"
}
```

**Response (201 Created):**

```json
{
  "short_code": "aB92xK",
  "short_url": "http://localhost:8000/aB92xK"
}
```

### GET /{short_code}

Redirect to the original URL.

**Response:** `302 Found` — redirects to the original URL.

If the short code does not exist:

**Response (404 Not Found):**

```json
{
  "detail": "Short URL not found"
}
```

## Example Requests

**Shorten a URL:**

```bash
curl -X POST "http://localhost:8000/shorten" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.example.com"}'
```

**Example response:**

```json
{
  "short_code": "X7pQ21",
  "short_url": "http://localhost:8000/X7pQ21"
}
```

**Follow the short URL:**

```bash
curl -L http://localhost:8000/X7pQ21
# → Redirects to https://www.example.com
```

Or simply open `http://localhost:8000/X7pQ21` in a browser.

**Test via Swagger UI:**

Open http://localhost:8000/docs in a browser, expand the `POST /shorten` endpoint, click "Try it out", enter a URL, and execute.

## Error Handling

| Scenario              | Status Code | Response Body                                          |
|-----------------------|-------------|--------------------------------------------------------|
| Invalid / missing URL | `422`       | Pydantic validation error details                      |
| Unknown short code    | `404`       | `{"detail": "Short URL not found"}`                    |
| Database error        | `500`       | `{"detail": "An unexpected database error occurred..."}` |

- Internal details (SQL, stack traces, credentials) are never exposed to clients.
- Pydantic handles URL validation before the request reaches the database layer.

## Database Design

The `urls` table stores all shortened URL mappings:

```
urls
├── id            — Integer, primary key, auto-increment
├── original_url  — Text, not null — the destination URL
├── short_code    — String(20), not null, unique, indexed — the short identifier
└── created_at    — DateTime (UTC), not null — when the entry was created
```

- **`id`** is an internal primary key, never exposed in URLs.
- **`original_url`** stores the full destination URL.
- **`short_code`** is the unique identifier used in shortened URLs. It has a `UNIQUE` constraint and a database index for fast lookups.
- **`created_at`** records when the mapping was created (UTC timezone).

Tables are created automatically by SQLAlchemy on application startup.

## Testing

Tests use an **in-memory SQLite** database so they run without a PostgreSQL instance.

**Run the tests:**

```bash
pytest tests/ -v
```

**Test coverage:**

| Test                              | What it verifies                                    |
|-----------------------------------|-----------------------------------------------------|
| `test_shorten_url_returns_201...` | `POST /shorten` returns 201 with `short_code` and `short_url` |
| `test_redirect_resolves...`       | `GET /{code}` returns 302 to the correct original URL |
| `test_unknown_short_code...`      | `GET /doesnotexist` returns 404                     |
| `test_invalid_url_is_rejected`    | Invalid URL returns 422                             |
| `test_missing_url_field...`       | Missing `url` field returns 422                     |
| `test_ftp_url_is_rejected`        | Non-HTTP scheme (ftp) returns 422                   |

## Design Decisions

### Random short codes

Short codes are generated using Python's `secrets` module (cryptographically secure) rather than sequential IDs. This makes URLs unpredictable — users cannot guess other shortened URLs by incrementing a number.

### Collision handling

With a 7-character alphanumeric code there are 62⁷ ≈ 3.5 trillion possible codes, making collisions extremely unlikely. However, the database enforces a `UNIQUE` constraint on `short_code`, and the application retries with a new code if an `IntegrityError` occurs. This guarantees correctness even under concurrent requests.

### Pydantic URL validation

Pydantic's `HttpUrl` type validates the URL format and scheme at the API boundary. Invalid or non-HTTP(S) URLs are rejected with a clear 422 error before any database interaction occurs.

### SQLAlchemy table auto-creation

For this small project, `Base.metadata.create_all()` creates tables on startup. This avoids the complexity of a migration tool like Alembic and makes the project trivial to set up.

### Docker Compose

Docker Compose allows reviewers to start both the API and PostgreSQL with a single command. The PostgreSQL data is stored in a named Docker volume so it persists across container restarts.

## Security Considerations

- **URL scheme validation** — Only `http://` and `https://` URLs are accepted, preventing `javascript:`, `file:`, or other dangerous schemes.
- **Environment variables** — Database credentials are loaded from environment variables, not hardcoded.
- **`.env` excluded from Git** — The `.gitignore` file prevents accidental credential commits.
- **ORM usage** — SQLAlchemy's ORM generates parameterized queries, preventing SQL injection.
- **Secure randomness** — Short codes use `secrets.choice()`, which is backed by a cryptographically secure random number generator.
- **No internal leaks** — Database errors return a generic message without exposing SQL statements, stack traces, or credentials.

## Limitations

These are outside the scope of this assignment:

- **No authentication** — Anyone can create and use shortened URLs.
- **No URL expiration** — Shortened URLs live indefinitely.
- **No analytics** — Click counts and access logs are not tracked.
- **No custom short codes** — Users cannot choose their own short codes.
- **No rate limiting** — The API does not throttle requests.
- **No database migrations** — Tables are created with `create_all()` rather than a migration tool. Schema changes in production would require Alembic or manual SQL.

## Future Improvements

If this project were extended beyond the assignment scope:

- Add URL expiration with a configurable TTL.
- Track click analytics (count, referrer, timestamp).
- Allow users to specify custom short codes.
- Add rate limiting to prevent abuse.
- Introduce Alembic for database schema migrations.
- Add authentication for managing created URLs.

## Assumptions

- The API is intended for development/assessment use, not production traffic.
- PostgreSQL is the only supported database for production; tests use SQLite for convenience.
- The reviewer has Docker installed or a local Python 3.10+ and PostgreSQL environment.

## Author

Tanish Jain
