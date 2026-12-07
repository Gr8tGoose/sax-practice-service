# Saxophone Practice Log

A Flask API for recording saxophone practice sessions. Users register, log in for a Bearer JWT, and manage their own sessions. The API also has a protected user profile and an admin user list.

## Local setup

Use Python 3.14. From the project root:

```sh
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Replace `SAX_SECRET` and `SAX_JWT_SECRET` in `.env` with separate random values. The local development database defaults to `practice-dev.db`. Apply migrations and start the API:

```sh
flask --app run.py db upgrade
python run.py
curl -i http://127.0.0.1:5052/health
```

The health request should return HTTP 200. Development listens on port 5052 unless `SAX_PORT` is set.

## Docker Compose

Docker with the Compose plugin is required. Copy `.env.example` to `.env` and set private values for `SAX_SECRET`, `SAX_JWT_SECRET`, and `POSTGRES_PASSWORD`. Use a random alphanumeric password because Compose inserts it into a PostgreSQL URL. Keep `.env` private and uncommitted. `SAX_ENV` and `SAX_DATABASE_URI` are set for the web container by `compose.yaml`.

```sh
cp .env.example .env
# Edit the three private values in .env.
docker compose up --build -d
docker compose ps
curl -i http://127.0.0.1:5052/health
```

Compose starts PostgreSQL, waits for its healthcheck, applies migrations in the web container, then starts Gunicorn. The named `postgres_data` volume retains database files across `docker compose down` and `docker compose up`. `docker compose down -v` removes that volume and its data. Inspect startup with `docker compose logs web db` and stop with `docker compose down`.

To exercise the API, use a new test username and password of at least 12 characters. Registration returns 201 and login returns a Bearer token. Copy the `access_token` from the login response into `TOKEN`:

```sh
curl -i -X POST http://127.0.0.1:5052/auth/register -H 'Content-Type: application/json' -d '{"username":"compose_tester","password":"replace-this-test-password"}'
curl -i -X POST http://127.0.0.1:5052/auth/login -H 'Content-Type: application/json' -d '{"username":"compose_tester","password":"replace-this-test-password"}'
TOKEN='paste-access-token-here'
curl -i -X POST http://127.0.0.1:5052/sessions -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"practice_date":"2026-11-30","minutes":30,"focus":"long tones"}'
curl -i http://127.0.0.1:5052/sessions -H "Authorization: Bearer $TOKEN"
```

Record the created session ID. Run `docker compose down`, then `docker compose up -d` and log in again for a fresh token. `GET /sessions/<id>` with that token should return the same session. This checks persistence without removing the volume.

Verified on November 30, 2026 with Docker Compose and a disposable clone: PostgreSQL became healthy, all four migrations applied, `/health` returned 200, registration returned 201, login returned 200, session creation returned 201, and the session remained readable after `docker compose down` and `docker compose up -d`.

If startup fails, run `docker compose ps` and `docker compose logs web db --tail=50` first. A web container that exits during startup points to a missing setting or migration error. If the host gets an empty reply, check that Gunicorn binds to `0.0.0.0` inside the container. If `/health` returns a database error, check `SAX_DATABASE_URI` and the `db` service health. Rebuild and repeat the health, write, read, and restart checks after each configuration fix.

## Render deployment

Live API: https://sax-practice-service.onrender.com/health

Verified on November 30, 2026: Render deployed the web service and PostgreSQL database, applied all four migrations, and returned HTTP 200 from the public health endpoint. Live requests also confirmed registration (201), duplicate username rejection (409), login (200), invalid credentials (401), session creation (201), owner read (200), and another user's read blocked (404).

The included `render.yaml` defines a free Docker web service and a free Postgres database. Create a Render Blueprint from this public repository. Render generates separate `SAX_SECRET` and `SAX_JWT_SECRET` values and supplies the database connection string. The app selects the psycopg driver for that connection string, applies migrations on startup, and serves `/health` for Render's health check. Copy the resulting HTTPS service URL and repeat the registration, login, session, and ownership requests above against that URL.

Render's free Postgres database expires after 30 days and has no backups. This setup is suitable for a course demonstration, not long-term data storage.

## API paths

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `POST` | `/auth/register` | Create a user |
| `POST` | `/auth/login` | Obtain a Bearer JWT |
| `GET`, `PATCH` | `/users/me` | Read or update the current profile |
| `GET`, `POST` | `/sessions` | List or create the current user's sessions |
| `GET` | `/sessions/summary` | Count the current user's sessions and total practice minutes |
| `GET`, `PATCH`, `DELETE` | `/sessions/<id>` | Read, update, or delete an owned session |
| `GET` | `/admin/users` | Admin-only user list |

Pass the JWT as `Authorization: Bearer <token>` on protected requests.

## Configuration and migrations

`run.py` loads the ignored local `.env` file. `.env.example` contains placeholders only. `SAX_ENV` chooses `development`, `testing`, or `production`. `SAX_DATABASE_URI` overrides the development database and is required in production. `SAX_TEST_DATABASE_URI` can point tests to an isolated database. `SAX_JWT_LIFETIME_SECONDS` sets the token lifetime.

After a model change, generate a revision with `flask --app run.py db migrate -m "Describe model change"`, inspect it, and apply it with `flask --app run.py db upgrade`. Commit the reviewed revision with the code change.

## Authentication and ownership

`require_auth` in `sax_practice/auth/decorators.py` checks the Bearer header, verifies the JWT signature and expiry, requires the `sub` and `exp` claims, and stores the verified subject as `g.user_id`. Missing, invalid, or expired credentials return 401. This is authentication: it establishes who made the request.

The session detail, update, and delete routes in `sax_practice/sessions/__init__.py` compare `PracticeSession.user_id` with `g.user_id` before returning or changing a record. This is authorization: it decides whether that authenticated user may access the record. Both a missing session and another user's session return 404, so the API does not disclose whether someone else's record exists. The admin route separately checks the authenticated user's role and returns 403 when it is not `admin`.

Login and registration do not currently have an application rate limiter. Repeated invalid logins return 401, and invalid registration input returns 400; do not claim a 429 response without adding and testing a limiter.

## Database configuration

`ProductionConfig` reads `SAX_DATABASE_URI` from the environment and passes it through `database_uri()`. The helper converts a provider URL beginning with `postgresql://` to `postgresql+psycopg://` for the psycopg driver. The application factory loads the selected configuration before initializing SQLAlchemy. Keeping the address in configuration lets the same code run against different databases without committing credentials.

In Docker Compose, `compose.yaml` supplies `postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}`; `db` is the database container's service name. On Render, `render.yaml` supplies `SAX_DATABASE_URI` from the managed PostgreSQL service. Its concrete value is provided at runtime and is not committed to the repository.
