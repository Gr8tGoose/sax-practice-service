"""Auth boundary checks for the practice API."""

import os
import unittest


os.environ["SAX_SECRET"] = "isolated-test-secret-not-for-deployment"
os.environ["SAX_JWT_SECRET"] = "isolated-test-jwt-secret-not-for-deployment"
os.environ["SAX_TEST_DATABASE_URI"] = "sqlite://"
os.environ["SAX_JWT_LIFETIME_SECONDS"] = "900"

from sax_practice import create_app  # noqa: E402
from sax_practice.auth.models import User  # noqa: E402
from sax_practice.extensions import db  # noqa: E402
from sax_practice.sessions.models import PracticeSession  # noqa: E402
from datetime import date  # noqa: E402


class AuthFailuresTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app("testing")

    def setUp(self):
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.client = self.app.test_client()
        self.credentials = {
            "username": "auth_audit",
            "password": "DisposableTestPass123!",
        }
        self.assertEqual(
            self.client.post("/auth/register", json=self.credentials).status_code,
            201,
        )

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def test_wrong_password_returns_generic_401_without_token(self):
        user = db.session.scalar(db.select(User).where(User.username == "auth_audit"))
        self.assertNotEqual(user.password_hash, self.credentials["password"])
        self.assertTrue(user.check_password(self.credentials["password"]))
        self.assertFalse(user.check_password("WrongDisposablePass999!"))

        wrong = self.client.post(
            "/auth/login",
            json={"username": "auth_audit", "password": "WrongDisposablePass999!"},
        )
        unknown = self.client.post(
            "/auth/login",
            json={"username": "unknown_audit", "password": "WrongDisposablePass999!"},
        )
        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(wrong.json, unknown.json)
        self.assertNotIn("access_token", wrong.json)

    def test_fake_token_cannot_read_sessions(self):
        denied = self.client.get(
            "/sessions", headers={"Authorization": "Bearer clearly.fake.token"}
        )
        self.assertEqual(denied.status_code, 401)
        self.assertEqual(
            denied.json,
            {"code": "UNAUTHORIZED", "message": "Authentication required."},
        )

        login = self.client.post("/auth/login", json=self.credentials)
        self.assertEqual(login.status_code, 200)
        allowed = self.client.get(
            "/sessions",
            headers={"Authorization": "Bearer " + login.json["access_token"]},
        )
        self.assertEqual(allowed.status_code, 200)

    def test_framework_errors_use_json_envelope(self):
        missing = self.client.get("/definitely_not_real")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json["code"], "NOT_FOUND")
        self.assertIn("message", missing.json)

        wrong_method = self.client.put("/health")
        self.assertEqual(wrong_method.status_code, 405)
        self.assertEqual(wrong_method.json["code"], "METHOD_NOT_ALLOWED")

        isolated_app = create_app("testing")
        isolated_app.config["PROPAGATE_EXCEPTIONS"] = False

        @isolated_app.get("/_test_crash")
        def crash():
            raise RuntimeError("private exception detail")

        failed = isolated_app.test_client().get("/_test_crash")
        self.assertEqual(failed.status_code, 500)
        self.assertEqual(
            failed.json,
            {"code": "INTERNAL_ERROR", "message": "An internal error occurred."},
        )

    def test_sessions_are_created_and_listed_only_for_verified_owner(self):
        second_credentials = {
            "username": "second_audit",
            "password": "AnotherDisposablePass123!",
        }
        self.assertEqual(
            self.client.post("/auth/register", json=second_credentials).status_code,
            201,
        )
        first_token = self.client.post("/auth/login", json=self.credentials).json["access_token"]
        second_token = self.client.post("/auth/login", json=second_credentials).json["access_token"]
        first_headers = {"Authorization": "Bearer " + first_token}
        second_headers = {"Authorization": "Bearer " + second_token}
        second_user = db.session.scalar(db.select(User).where(User.username == "second_audit"))

        created = self.client.post(
            "/sessions",
            json={
                "practice_date": "2026-11-30",
                "minutes": 30,
                "focus": "Long tones",
                "user_id": second_user.id,
            },
            headers=first_headers,
        )
        self.assertEqual(created.status_code, 201)
        self.assertNotEqual(created.json["user_id"], second_user.id)
        self.assertEqual(len(self.client.get("/sessions", headers=first_headers).json["items"]), 1)
        self.assertEqual(self.client.get("/sessions", headers=second_headers).json["items"], [])
        own_detail = self.client.get(f"/sessions/{created.json['id']}", headers=first_headers)
        other_detail = self.client.get(f"/sessions/{created.json['id']}", headers=second_headers)
        missing_detail = self.client.get("/sessions/999999", headers=first_headers)
        self.assertEqual(own_detail.status_code, 200)
        self.assertEqual(other_detail.status_code, 404)
        self.assertEqual(other_detail.json, missing_detail.json)
        updated = self.client.patch(
            f"/sessions/{created.json['id']}",
            json={"focus": "Scales", "minutes": 45},
            headers=first_headers,
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json["focus"], "Scales")
        self.assertEqual(updated.json["minutes"], 45)
        self.assertEqual(
            self.client.patch(
                f"/sessions/{created.json['id']}",
                json={"focus": "Unauthorized edit"},
                headers=second_headers,
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.patch(
                f"/sessions/{created.json['id']}",
                json={"minutes": -1},
                headers=first_headers,
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.get(f"/sessions/{created.json['id']}", headers=first_headers).json["minutes"],
            45,
        )
        self.assertEqual(
            self.client.delete(f"/sessions/{created.json['id']}", headers=second_headers).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(f"/sessions/{created.json['id']}", headers=first_headers).status_code,
            200,
        )
        self.assertEqual(
            self.client.delete(f"/sessions/{created.json['id']}", headers=first_headers).status_code,
            204,
        )
        self.assertEqual(
            self.client.get(f"/sessions/{created.json['id']}", headers=first_headers).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                "/sessions",
                json={"practice_date": "2026-11-30", "minutes": -1, "focus": "Scales"},
                headers=first_headers,
            ).status_code,
            400,
        )

    def test_session_pages_are_bounded_and_owner_filtered(self):
        owner = db.session.scalar(db.select(User).where(User.username == "auth_audit"))
        other = User(username="other_page_owner", password_hash="unused")
        db.session.add(other)
        db.session.flush()
        db.session.add_all([
            PracticeSession(practice_date=date(2026, 11, 30), minutes=number,
                            focus=f"Session {number}", user_id=owner.id)
            for number in range(41)
        ])
        db.session.add(PracticeSession(practice_date=date(2026, 11, 30), minutes=99,
                                       focus="Other owner", user_id=other.id))
        db.session.commit()
        token = self.client.post("/auth/login", json=self.credentials).json["access_token"]
        headers = {"Authorization": "Bearer " + token}

        first = self.client.get("/sessions?page=1&per_page=20", headers=headers)
        last = self.client.get("/sessions?page=3&per_page=20", headers=headers)
        beyond = self.client.get("/sessions?page=4&per_page=20", headers=headers)
        self.assertEqual(first.status_code, 200)
        self.assertEqual((first.json["total"], first.json["pages"], len(first.json["items"])),
                         (41, 3, 20))
        self.assertEqual((last.json["page"], len(last.json["items"])), (3, 1))
        self.assertEqual((beyond.json["total"], beyond.json["items"]), (41, []))
        self.assertEqual(len({item["id"] for item in first.json["items"] + last.json["items"]}),
                         21)
        self.assertEqual(
            self.client.get("/sessions?per_page=0", headers=headers).json["code"],
            "VALIDATION_ERROR",
        )

    def test_summary_requires_auth_and_counts_only_the_owner(self):
        second_credentials = {
            "username": "summary_other",
            "password": "AnotherDisposablePass123!",
        }
        self.assertEqual(self.client.post("/auth/register", json=second_credentials).status_code, 201)
        first_token = self.client.post("/auth/login", json=self.credentials).json["access_token"]
        second_token = self.client.post("/auth/login", json=second_credentials).json["access_token"]
        first_headers = {"Authorization": "Bearer " + first_token}
        second_headers = {"Authorization": "Bearer " + second_token}

        self.assertEqual(self.client.get("/sessions/summary").status_code, 401)
        self.assertEqual(
            self.client.get("/sessions/summary", headers=second_headers).json,
            {"total_sessions": 0, "total_minutes": 0},
        )
        for minutes in (20, 35):
            created = self.client.post(
                "/sessions",
                json={"practice_date": "2026-11-30", "minutes": minutes, "focus": "Long tones"},
                headers=first_headers,
            )
            self.assertEqual(created.status_code, 201)
        self.assertEqual(
            self.client.get("/sessions/summary", headers=first_headers).json,
            {"total_sessions": 2, "total_minutes": 55},
        )
        self.assertEqual(
            self.client.get("/sessions/summary", headers=second_headers).json,
            {"total_sessions": 0, "total_minutes": 0},
        )


if __name__ == "__main__":
    unittest.main()
