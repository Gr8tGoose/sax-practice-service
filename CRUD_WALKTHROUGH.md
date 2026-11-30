# Practice session CRUD walkthrough

Verified on `unit-3-sessions` on 2026-11-30 against an isolated testing SQLite database on port 5097. Tokens and passwords are omitted.

| Request | Result |
| --- | --- |
| Register User A, then log in | 201, then 200 with Bearer token |
| User A creates a session | 201; session 1, 25 minutes, Long tones |
| User A lists sessions | 200; one owned item with `page`, `pages`, `per_page`, `total` |
| User B lists sessions | 200; empty list and `total: 0` |
| User B gets, patches, or deletes session 1 | Each returns the same 404 `NOT_FOUND` JSON; no mutation |
| Missing or invalid Bearer token | 401 `UNAUTHORIZED` JSON |
| User A patches session 1 | 200; 35 minutes, Scales; subsequent GET confirms persistence |
| User A deletes session 1 | 204, empty body; subsequent GET is 404 and list total is 0 |
| Ordinary user calls `GET /admin/users` | 403 `FORBIDDEN` JSON |
| No token calls `GET /admin/users` | 401 `UNAUTHORIZED` JSON |
| Admin calls `GET /admin/users` | 200 with user list |

The isolated database was populated through the normal register and session routes. A disposable admin account was assigned the admin role in that test database before the admin check. None of the sample credentials or tokens are retained here.
