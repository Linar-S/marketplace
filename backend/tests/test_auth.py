from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select

from app.core.config import settings
from app.core.security import verify_password
from app.models.user import User
from tests.base import DEFAULT_PASSWORD, ApiTestCase


class RegisterTests(ApiTestCase):
    async def test_register_creates_user_and_returns_token(self) -> None:
        body, _ = await self.register_user(email="Ivan@Example.COM")

        self.assertEqual(body["token_type"], "bearer")
        self.assertTrue(body["access_token"])

        async with self.Session() as session:
            user = (
                await session.execute(select(User).where(User.email == "ivan@example.com"))
            ).scalar_one()

        self.assertEqual(user.full_name, "Иван Иванов")
        self.assertTrue(user.is_active)
        self.assertNotEqual(user.hashed_password, DEFAULT_PASSWORD)
        self.assertTrue(verify_password(DEFAULT_PASSWORD, user.hashed_password))

    async def test_register_token_belongs_to_created_user(self) -> None:
        body, email = await self.register_user()

        response = await self.client.get("/api/v1/auth/me", headers=self.bearer(body["access_token"]))
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["email"], email.lower())

    async def test_duplicate_email_returns_conflict(self) -> None:
        _, email = await self.register_user(email="dup@example.com")

        response = await self.client.post(
            "/api/v1/auth/register",
            json={"email": email.upper(), "password": DEFAULT_PASSWORD, "full_name": "Duplicate"},
        )

        self.assertEqual(response.status_code, 409)
        self.assertIn("already exists", response.json()["detail"])

    async def test_invalid_payloads_return_422(self) -> None:
        cases = [
            {"email": "not-an-email", "password": DEFAULT_PASSWORD, "full_name": "Name"},
            {"email": "short@example.com", "password": "1234567", "full_name": "Name"},
            {"email": "long@example.com", "password": "x" * 73, "full_name": "Name"},
            # 40 Cyrillic characters are 80 UTF-8 bytes: still <=72 characters,
            # but bcrypt cannot hash them.
            {"email": "utf8@example.com", "password": "пароль" * 8, "full_name": "Name"},
            {"email": "empty@example.com", "password": DEFAULT_PASSWORD, "full_name": ""},
        ]

        for payload in cases:
            with self.subTest(payload=payload):
                response = await self.client.post("/api/v1/auth/register", json=payload)
                self.assertEqual(response.status_code, 422, response.text)


class LoginTests(ApiTestCase):
    async def test_login_returns_access_token_for_existing_user(self) -> None:
        _, email = await self.register_user()

        response = await self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": DEFAULT_PASSWORD},
        )

        self.assertEqual(response.status_code, 200, response.text)
        token = response.json()["access_token"]
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        async with self.Session() as session:
            user = (await session.execute(select(User).where(User.email == email))).scalar_one()
        self.assertEqual(payload["sub"], str(user.id))

    async def test_login_is_case_insensitive_for_email(self) -> None:
        _, email = await self.register_user(email="Mixed@Example.com")

        response = await self.client.post(
            "/api/v1/auth/login",
            json={"email": email.lower(), "password": DEFAULT_PASSWORD},
        )

        self.assertEqual(response.status_code, 200, response.text)

    async def test_wrong_password_returns_401(self) -> None:
        _, email = await self.register_user()

        response = await self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "wrong-password"},
        )

        self.assertEqual(response.status_code, 401)
        self.assertIn("Invalid email or password", response.json()["detail"])

    async def test_unknown_email_returns_401(self) -> None:
        response = await self.client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": DEFAULT_PASSWORD},
        )

        self.assertEqual(response.status_code, 401)

    async def test_inactive_user_cannot_login(self) -> None:
        body, email = await self.register_user()
        async with self.Session() as session:
            user = (
                await session.execute(select(User).where(User.email == email))
            ).scalar_one()
            user.is_active = False
            await session.commit()

        response = await self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": DEFAULT_PASSWORD},
        )
        self.assertEqual(response.status_code, 403)

        me = await self.client.get("/api/v1/auth/me", headers=self.bearer(body["access_token"]))
        self.assertEqual(me.status_code, 401)


class MeTests(ApiTestCase):
    async def test_me_without_token_returns_401(self) -> None:
        response = await self.client.get("/api/v1/auth/me")
        self.assertEqual(response.status_code, 401)

    async def test_me_returns_public_profile_only(self) -> None:
        headers = await self.auth_headers()

        response = await self.client.get("/api/v1/auth/me", headers=headers)

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(set(response.json()), {"id", "email", "full_name"})

    async def test_me_rejects_malformed_token(self) -> None:
        response = await self.client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer not-a-jwt"},
        )
        self.assertEqual(response.status_code, 401)

    async def test_me_rejects_expired_token(self) -> None:
        headers = await self.auth_headers()
        me = await self.client.get("/api/v1/auth/me", headers=headers)
        user_id = me.json()["id"]

        expired = jwt.encode(
            {
                "sub": str(user_id),
                "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
            },
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )

        response = await self.client.get("/api/v1/auth/me", headers=self.bearer(expired))
        self.assertEqual(response.status_code, 401)

    async def test_me_rejects_token_for_missing_user(self) -> None:
        token = jwt.encode(
            {
                "sub": "999999",
                "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
            },
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )

        response = await self.client.get("/api/v1/auth/me", headers=self.bearer(token))
        self.assertEqual(response.status_code, 401)
