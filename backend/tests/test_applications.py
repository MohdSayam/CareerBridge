"""Retried submissions must not create a second application or turn into HTTP 500."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from sqlalchemy.exc import IntegrityError

from test_interview import fixture
from app.models import Application, JobPosition, db


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app, _, tokens = fixture("sqlite:///" + str(Path(tmp.name) / "jobs.db"))
        self.headers = {"Authorization": "Bearer " + tokens[0]}
        self.company_token = tokens[1]
        with self.app.app_context():
            Application.query.delete()
            job = db.session.get(JobPosition, 1)
            job.status = "approved"
            job.application_deadline = datetime.now() + timedelta(days=1)
            db.session.commit()

    def submit(self):
        return self.app.test_client().post("/api/student/job/1/apply", headers=self.headers)

    def test_concurrent_submissions(self):
        barrier = Barrier(2)

        def submit_together():
            barrier.wait(timeout=5)
            return self.submit().status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(submit_together) for _ in range(2)]
            self.assertEqual(sorted(r.result() for r in requests), [201, 400])
        with self.app.app_context():
            self.assertEqual(Application.query.count(), 1)
        self.assertEqual(self.submit().get_json()["message"], "You have already applied")

    def test_other_database_errors_are_not_reported_as_duplicates(self):
        with patch.object(db.session, "commit", side_effect=IntegrityError("", {}, Exception())):
            with self.assertRaises(IntegrityError):
                self.submit()

    def test_job_cache_keeps_student_access_check(self):
        other = {"Authorization": "Bearer " + self.company_token}
        client = self.app.test_client()
        for endpoint in ("jobs", "jobs/search?search=Developer"):
            path = "/api/student/" + endpoint
            self.assertEqual(client.get(path, headers=self.headers).status_code, 200)
            self.assertEqual(client.get(path, headers=other).status_code, 403)
