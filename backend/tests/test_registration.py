"""Exercise the registration flow without Redis, SMTP or a worker."""
import unittest
from unittest.mock import Mock, patch
from werkzeug.security import check_password_hash

from app.cache import cache
from app.models import User, db
from app.routes.auth_routes import auth_bp
from test_interview import fixture


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.app, _, _ = fixture()
        self.app.register_blueprint(auth_bp)
        self.client = self.app.test_client()

    def register(self, role):
        email = f"new-{role}@example.org"
        password = "Example1!"
        task = Mock()
        with patch.dict("sys.modules", {"app.tasks": task}):
            response = self.client.post("/api/auth/register", json={
                "email": email, "password": password, "role": role, "name": "Example"
            })
        self.assertEqual(response.status_code, 201)
        with self.app.app_context():
            data = cache.get(f"registration_otp_{email}")
            self.assertNotIn("password", data)
            self.assertTrue(check_password_hash(data["password_hash"], password))
            self.assertIsNone(User.query.filter_by(email=email).first())
        task.send_otp_email_task.delay.assert_called_once_with(email, data["otp"])
        return {"email": email, "otp": data["otp"]}

    def test_registration_and_verification(self):
        for role in ("student", "company"):
            payload = self.register(role)
            endpoint = "/api/auth/verify-email"
            self.assertEqual(self.client.post(endpoint, json={**payload, "otp": "wrong"}).status_code, 400)
            self.assertEqual(self.client.post(endpoint, json=payload).status_code, 200)
            self.assertEqual(self.client.post(endpoint, json=payload).status_code, 400)
            with self.app.app_context():
                user = User.query.filter_by(email=payload["email"]).one()
                self.assertIsNotNone(getattr(user, role))
                self.assertTrue(check_password_hash(user.password_hash, "Example1!"))

    def test_profile_failure_rolls_back_account(self):
        payload = self.register("student")
        with patch.object(db.session, "commit", side_effect=RuntimeError("test")):
            self.assertEqual(self.client.post("/api/auth/verify-email", json=payload).status_code, 500)
        with self.app.app_context():
            self.assertIsNone(User.query.filter_by(email=payload["email"]).first())
