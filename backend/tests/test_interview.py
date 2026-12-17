from datetime import datetime
import os
import unittest
from unittest.mock import patch

from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token
from flask_socketio import SocketIO

from app.models import db, User, Student, Company, JobPosition, Application
from app.routes.company_routes import company_bp
from app.routes.student_routes import student_bp
from app.socket_server import register_socket_handlers
from app.cache import cache
from app.mail import mail


def fixture(uri="sqlite://"):
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY="test"*12, SQLALCHEMY_DATABASE_URI=uri,
                      APP_BASE_URL="https://example.org", CACHE_TYPE="SimpleCache",
                      MAIL_DEFAULT_SENDER="test@example.org", MAIL_SUPPRESS_SEND=True)
    db.init_app(app)
    JWTManager(app)
    cache.init_app(app)
    mail.init_app(app)
    app.register_blueprint(company_bp)
    app.register_blueprint(student_bp)
    sio = SocketIO(app, async_mode="threading", async_handlers=False)
    register_socket_handlers(sio)
    with app.app_context():
        db.create_all()
        users = [User(email=f"{i}@example.org", role=r, password_hash="x")
                 for i, r in enumerate(["student", "company", "student"])]
        student = Student(user=users[0], full_name="Student", education="B", branch="CS",
                          cgpa=9, graduation_year=2026, skills="Python", resume_path="test")
        company = Company(user=users[1], approval_status="approved", company_name="Company",
                          industry="IT", location="India")
        job = JobPosition(company=company, title="Developer", description="test", salary_range="10",
                          minimum_cgpa=6, eligible_branch="CS", eligible_year="2026",
                          application_deadline=datetime.now())
        db.session.add_all(users + [Application(job=job, student=student, status="interview",
                                              interview_date=datetime.now())])
        db.session.commit()
        tokens = [create_access_token(identity=str(u.id)) for u in users]
    return app, sio, tokens


class InterviewTests(unittest.TestCase):
    def setUp(self):
        self.app, self.sio, self.tokens = fixture()

    def join(self, index):
        c = self.sio.test_client(self.app, auth={"token": self.tokens[index]})
        c.emit("join_interview", {"room_id": "1", "role": "company"})
        return c, c.get_received()[0]

    @patch.dict(os.environ, TURN_URLS="turn:example.org:3478", TURN_SHARED_SECRET="test")
    def test_pair(self):
        self.assertFalse(self.sio.test_client(self.app).is_connected())
        self.assertEqual(self.join(2)[1]["name"], "room_error")
        a, first = self.join(0)
        self.assertIsNone(first["args"][0]["peer"])
        self.assertTrue(first["args"][0]["iceServers"][0]["credential"])
        b, second = self.join(1)
        aid = second["args"][0]["peer"]
        bid = a.get_received()[0]["args"][0]["sid"]
        duplicate, denied = self.join(0)
        self.assertEqual(denied["name"], "room_error")
        duplicate.emit("webrtc_offer", {"peer": bid, "sdp": {}})
        duplicate.disconnect()
        self.assertFalse(a.get_received() or b.get_received())
        for src, dst, peer, event in [(b,a,aid,"webrtc_offer"), (a,b,bid,"webrtc_answer"),
                                      (a,b,bid,"ice_candidate"), (b,a,aid,"ice_candidate")]:
            src.emit(event, {"peer": peer, "sdp": {}, "candidate": {}})
            self.assertEqual(dst.get_received()[0]["name"], event)
        b.disconnect()
        self.assertEqual(a.get_received()[0]["name"], "peer_disconnected")
        self.assertEqual(self.join(1)[1]["name"], "room_joined")

    def test_reconnect_before_old_disconnect(self):
        a, _ = self.join(0)
        b, _ = self.join(1)
        old = a.get_received()[0]["args"][0]["sid"]
        resumed = self.sio.test_client(self.app, auth={"token": self.tokens[1]})
        resumed.emit("join_interview", {"room_id": "1", "resume": old})
        self.assertEqual(resumed.get_received()[0]["name"], "room_joined")
        self.assertEqual(a.get_received()[0]["name"], "peer_joined")
        b.disconnect()
        self.assertFalse(a.get_received())
        a.emit("webrtc_answer", {"peer": old, "sdp": {}})
        self.assertFalse(resumed.get_received())

    def test_schedule(self):
        with self.app.app_context():
            db.session.get(Application, 1).status = "shortlisted"
            db.session.commit()
        self.assertEqual(self.join(0)[1]["name"], "room_error")
        client = self.app.test_client()
        auth = {"Authorization": "Bearer " + self.tokens[1]}
        with mail.record_messages() as sent:
            resp = client.patch("/api/company/application/1", headers=auth,
                                json={"status":"interview", "interview_date":"2030-01-02T10:30"})
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(len(sent), 2)
            self.assertIn("https://example.org/interview/1", sent[0].body)
            self.assertEqual(self.join(0)[1]["name"], "room_joined")
