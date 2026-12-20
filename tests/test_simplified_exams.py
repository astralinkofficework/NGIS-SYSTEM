"""Regression tests for the simplified examination scheduling workflow.

Run: python -m unittest tests.test_simplified_exams -v
Uses an isolated copy of the academic SQLite database; production demo data
is never modified.
"""
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from flask import Flask

ROOT = Path(__file__).resolve().parent.parent
import exam_management_api as exams_api  # noqa: E402


class SimplifiedExamsWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.mkdtemp(prefix="ngis-exams-test-")
        cls.db_path = Path(cls._tmp) / "academic.sqlite3"
        source = ROOT / ".data" / "academic.sqlite3"
        shutil.copyfile(source, cls.db_path)
        cls.original_db_path = exams_api.DB_PATH
        exams_api.DB_PATH = cls.db_path
        exams_api.init_exam_schema()

        cls.app = Flask(__name__)
        cls.app.testing = True
        cls.app.register_blueprint(exams_api.exam_bp)
        cls.client = cls.app.test_client()
        # Every caller authenticates with a session token, exactly as the
        # browser pages do (auth.js sends `Authorization: Bearer ...`). The
        # X-Actor value is only a hint the server verifies against the token;
        # a request without a token must be treated as anonymous.
        cls.teacher = {"X-Actor": "teacher@ngis.edu.kh", "Authorization": "Bearer mock-jwt-token-teacher"}
        cls.principal = {"X-Actor": "principal@ngis.edu.kh", "Authorization": "Bearer mock-jwt-token-principal"}
        cls.admin = {"X-Actor": "uyuityu@ngis.edu.kh",  # ordinary ADMIN, not SUPER_ADMIN
                     "Authorization": "Bearer mock-jwt-token-admin"}
        cls.student = {"X-Actor": "student@ngis.edu.kh", "Authorization": "Bearer mock-jwt-token-student"}
        cls.anonymous = {}

    @classmethod
    def tearDownClass(cls):
        exams_api.DB_PATH = cls.original_db_path
        shutil.rmtree(cls._tmp, ignore_errors=True)

    def _payload(self, **overrides):
        payload = {
            "department_id": "dept-eng",
            "subject_id": "subj-eng",
            "class_ids": ["cls-10a"],
            "exam_type": "class_test",
            "exam_date": "2026-12-28",
            "start_time": "08:00",
            "end_time": "09:00",
        }
        payload.update(overrides)
        return payload

    def _create_submitted(self, **overrides):
        response = self.client.post(
            "/api/exams/simple", json=self._payload(submit_for_review=True, **overrides),
            headers=self.teacher,
        )
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()["data"]["id"]

    def test_01_identity_resolution(self):
        data = self.client.get("/api/exams/options", headers=self.teacher).get_json()
        self.assertEqual(data["actor"]["role"], "teacher")
        self.assertEqual(data["actor"]["id"], "TCH-2024-042")
        self.assertTrue(any(t["id"] == "class_test" for t in data["exam_types"]))

    def test_02_teacher_options_are_scoped(self):
        data = self.client.get("/api/exams/options", headers=self.teacher).get_json()
        pairs = {(a["subject_id"], a["class_id"]) for a in data["assignments"]}
        self.assertIn(("subj-eng", "cls-10a"), pairs)
        self.assertNotIn(("subj-chem", "cls-khm-12a"), pairs)
        self.assertTrue(all(c["id"] in {p[1] for p in pairs} for c in data["classes"]))

    def test_03_unassigned_subject_or_class_is_rejected(self):
        response = self.client.post(
            "/api/exams/simple",
            json=self._payload(subject_id="subj-ap-bio", class_ids=["cls-10a"]),
            headers=self.teacher,
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn("assigned to you", response.get_json()["error"])

    def test_04_full_workflow_and_student_visibility(self):
        exam_id = self._create_submitted()
        self.assertEqual(
            self.client.post("/api/exams/simple/" + exam_id + "/publish", json={}, headers=self.principal).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                "/api/exams/simple/" + exam_id + "/review",
                json={"decision": "approve"}, headers=self.principal,
            ).status_code,
            200,
        )
        published = self.client.post(
            "/api/exams/simple/" + exam_id + "/publish", json={}, headers=self.principal
        )
        self.assertEqual(published.status_code, 200, published.get_json())

        student_data = self.client.get("/api/exams/student?portal=student", headers=self.student).get_json()
        self.assertTrue(any(e["id"] == exam_id for e in student_data["exams"]))
        self.assertIn("cls-10a", student_data["enrolled_classes"])
        self.assertTrue(all("score" not in e for e in student_data["exams"]))

    def test_05_student_isolation(self):
        exam_id = self._create_submitted(exam_date="2026-12-29")
        self.client.post(
            "/api/exams/simple/" + exam_id + "/review",
            json={"decision": "approve"}, headers=self.principal,
        )
        self.client.post("/api/exams/simple/" + exam_id + "/publish", json={}, headers=self.principal)
        unrelated = self.client.get(
            "/api/exams/student?student_id=2026-STD-0143", headers=self.principal
        ).get_json()
        self.assertEqual(unrelated["enrolled_classes"], ["cls-11b"])
        self.assertFalse(any(e["id"] == exam_id for e in unrelated["exams"]))

    def test_06_conflict_detection(self):
        first = self._create_submitted(exam_date="2026-12-30", start_time="10:00", end_time="11:00")
        duplicate = self.client.post(
            "/api/exams/simple",
            json=self._payload(exam_date="2026-12-30", start_time="10:30", end_time="11:30"),
            headers=self.teacher,
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertIn("already has", duplicate.get_json()["error"])
        self.assertTrue(first)

    def test_07_admin_has_no_academic_approval_authority(self):
        exam_id = self._create_submitted(exam_date="2026-12-31")
        self.assertEqual(
            self.client.post(
                "/api/exams/simple/" + exam_id + "/review",
                json={"decision": "approve"}, headers=self.admin,
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                "/api/exams/simple/" + exam_id + "/publish", json={}, headers=self.admin
            ).status_code,
            403,
        )

    def test_08_admin_can_correct_schedule_without_approving(self):
        exam_id = self._create_submitted(exam_date="2027-01-04")
        response = self.client.put(
            "/api/exams/simple/" + exam_id,
            json=self._payload(exam_date="2027-01-05", start_time="13:00", end_time="14:00"),
            headers=self.admin,
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        data = self.client.get("/api/exams/simple?portal=admin", headers=self.admin).get_json()
        exam = next(e for e in data["data"] if e["id"] == exam_id)
        self.assertEqual(exam["exam_date"], "2027-01-05")
        self.assertEqual(exam["status"], "submitted")

    def test_09_filters(self):
        exam_id = self._create_submitted(exam_date="2027-02-11")
        by_type = self.client.get(
            "/api/exams/simple?portal=principal&exam_type=class_test", headers=self.principal
        ).get_json()
        by_month = self.client.get(
            "/api/exams/simple?portal=principal&month=2027-02", headers=self.principal
        ).get_json()
        self.assertTrue(any(e["id"] == exam_id for e in by_type["data"]))
        self.assertTrue(any(e["id"] == exam_id for e in by_month["data"]))
        self.assertFalse(any(e["exam_type"] != "class_test" for e in by_type["data"]))
        self.assertTrue(all(e["exam_date"].startswith("2027-02") for e in by_month["data"]))

    def test_10_cancel_removes_from_students(self):
        exam_id = self._create_submitted(exam_date="2027-03-15")
        self.client.post(
            "/api/exams/simple/" + exam_id + "/review",
            json={"decision": "approve"}, headers=self.principal,
        )
        self.client.post("/api/exams/simple/" + exam_id + "/publish", json={}, headers=self.principal)
        self.assertTrue(any(
            e["id"] == exam_id
            for e in self.client.get("/api/exams/student?portal=student", headers=self.student).get_json()["exams"]
        ))
        cancelled = self.client.post(
            "/api/exams/simple/" + exam_id + "/cancel", json={}, headers=self.principal
        )
        self.assertEqual(cancelled.status_code, 200)
        self.assertFalse(any(
            e["id"] == exam_id
            for e in self.client.get("/api/exams/student?portal=student", headers=self.student).get_json()["exams"]
        ))

    def test_11_activity_log_records_workflow(self):
        exam_id = self._create_submitted(exam_date="2027-04-20")
        self.client.post(
            "/api/exams/simple/" + exam_id + "/review",
            json={"decision": "approve"}, headers=self.principal,
        )
        activity = self.client.get(
            "/api/exams/activity?exam_id=" + exam_id, headers=self.admin
        ).get_json()
        actions = [entry["action"] for entry in activity["data"]]
        self.assertIn("create", actions)
        self.assertIn("submit", actions)
        self.assertIn("approve", actions)


    def test_12_department_context_isolation(self):
        """A department hub must never leak exams from other departments."""
        payload = self._payload(
            department_id="dept-khm", subject_id="subj-khm-lit",
            exam_type="monthly", exam_date="2027-05-10",
            start_time="08:00", end_time="09:15", submit_for_review=True,
        )
        created = self.client.post("/api/exams/simple", json=payload, headers=self.principal)
        self.assertEqual(created.status_code, 201, created.get_json())
        exam_id = created.get_json()["data"]["id"]
        self.client.post(
            "/api/exams/simple/" + exam_id + "/review",
            json={"decision": "approve"}, headers=self.principal,
        )
        self.client.post("/api/exams/simple/" + exam_id + "/publish", json={}, headers=self.principal)

        khmer = self.client.get(
            "/api/exams/student?portal=student&dept=khmer", headers=self.student
        ).get_json()
        english = self.client.get(
            "/api/exams/student?portal=student&dept=english", headers=self.student
        ).get_json()
        self.assertTrue(any(e["id"] == exam_id for e in khmer["exams"]))
        self.assertTrue(all(e["department_id"] == "dept-khm" for e in khmer["exams"]))
        self.assertFalse(any(e["id"] == exam_id for e in english["exams"]))
        self.assertTrue(all(e["department_id"] != "dept-khm" for e in english["exams"]))

    def _publish_teacher_exam(self, exam_date):
        exam_id = self._create_submitted(exam_date=exam_date)
        reviewed = self.client.post(
            "/api/exams/simple/" + exam_id + "/review",
            json={"decision": "approve"}, headers=self.principal,
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.get_json())
        published = self.client.post(
            "/api/exams/simple/" + exam_id + "/publish", json={}, headers=self.principal
        )
        self.assertEqual(published.status_code, 200, published.get_json())
        return exam_id

    def _result_count(self, exam_id):
        conn = exams_api._conn()
        try:
            return conn.execute(
                "SELECT COUNT(*) FROM exam_student_results WHERE exam_id=?", (exam_id,)
            ).fetchone()[0]
        finally:
            conn.close()

    def _insert_result_row(self, exam_id, score=None):
        conn = exams_api._conn()
        try:
            conn.execute("""
                INSERT INTO exam_student_results (
                    id, exam_id, student_id, student_name, class_id, class_name,
                    attendance_status, score, max_marks, percentage, letter_grade,
                    gpa_points, teacher_feedback, correction_history_json, is_locked,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'present', ?, 100, NULL, '', 0, '', '[]', 0, ?, ?)
            """, (
                "QA-RESULT-" + exam_id, exam_id, "STU-QA-1", "QA Student",
                "cls-10a", "Grade 10A", score, exams_api._now(), exams_api._now(),
            ))
            conn.commit()
        finally:
            conn.close()

    def test_13_teacher_can_correct_published_schedule_in_place(self):
        exam_id = self._publish_teacher_exam("2028-06-01")
        self._insert_result_row(exam_id)
        before = self.client.get("/api/exams/simple?portal=teacher", headers=self.teacher).get_json()
        exam = next(item for item in before["data"] if item["id"] == exam_id)
        roster_count = self._result_count(exam_id)
        update = self.client.put(
            "/api/exams/simple/" + exam_id,
            json=self._payload(
                title=exam["title"], exam_date="2028-06-02", start_time="10:00", end_time="11:00",
                room_name="Room Schedule QA", instructions="Published schedule correction.",
                subject_id=exam["subject_id"], department_id=exam["department_id"],
                class_ids=exam["class_ids"], exam_type=exam["exam_type"],
            ),
            headers=self.teacher,
        )
        self.assertEqual(update.status_code, 200, update.get_json())
        saved = update.get_json()["data"]
        self.assertEqual(saved["id"], exam_id)
        self.assertEqual(saved["status"], "published")
        self.assertEqual(saved["academic_status"], "approved")
        self.assertEqual(saved["exam_date"], "2028-06-02")
        self.assertTrue(update.get_json()["undoAvailable"])
        self.assertEqual(self._result_count(exam_id), roster_count)
        visible = self.client.get("/api/exams/student", headers=self.student).get_json()["exams"]
        self.assertTrue(any(item["id"] == exam_id and item["exam_date"] == "2028-06-02" for item in visible))

        undone = self.client.post(
            "/api/exams/simple/" + exam_id + "/undo-update", headers=self.teacher
        )
        self.assertEqual(undone.status_code, 200, undone.get_json())
        self.assertEqual(undone.get_json()["data"]["exam_date"], "2028-06-01")
        self.assertEqual(undone.get_json()["data"]["status"], "published")
        self.assertEqual(self._result_count(exam_id), roster_count)

    def test_14_published_edits_reject_identity_changes_and_started_results(self):
        exam_id = self._publish_teacher_exam("2028-06-05")
        self._insert_result_row(exam_id)
        current = next(
            item for item in self.client.get("/api/exams/simple", headers=self.teacher).get_json()["data"]
            if item["id"] == exam_id
        )
        identity_change = self.client.put(
            "/api/exams/simple/" + exam_id,
            json=self._payload(title="Changed assessment identity", exam_date="2028-06-06"),
            headers=self.teacher,
        )
        self.assertEqual(identity_change.status_code, 409, identity_change.get_json())
        after_identity_attempt = self.client.get("/api/exams/simple", headers=self.teacher).get_json()["data"]
        self.assertEqual(next(item for item in after_identity_attempt if item["id"] == exam_id)["exam_date"], current["exam_date"])

        conn = exams_api._conn()
        try:
            conn.execute("UPDATE exam_student_results SET score=84 WHERE exam_id=?", (exam_id,))
            conn.commit()
        finally:
            conn.close()
        blocked = self.client.put(
            "/api/exams/simple/" + exam_id,
            json=self._payload(title=current["title"], exam_date="2028-06-08"),
            headers=self.teacher,
        )
        self.assertEqual(blocked.status_code, 409, blocked.get_json())
        unchanged = self.client.get("/api/exams/simple", headers=self.teacher).get_json()["data"]
        self.assertEqual(next(item for item in unchanged if item["id"] == exam_id)["exam_date"], current["exam_date"])

    def test_15_teacher_can_cancel_future_published_schedule_without_losing_roster(self):
        exam_id = self._publish_teacher_exam("2028-06-12")
        self._insert_result_row(exam_id)
        roster_count = self._result_count(exam_id)
        before = self.client.get("/api/exams/student", headers=self.student).get_json()["exams"]
        self.assertTrue(any(item["id"] == exam_id for item in before))

        cancelled = self.client.post(
            "/api/exams/simple/" + exam_id + "/cancel", json={}, headers=self.teacher
        )
        self.assertEqual(cancelled.status_code, 200, cancelled.get_json())
        after = self.client.get("/api/exams/student", headers=self.student).get_json()["exams"]
        self.assertFalse(any(item["id"] == exam_id for item in after))
        self.assertEqual(self._result_count(exam_id), roster_count)

        restored = self.client.post(
            "/api/exams/simple/" + exam_id + "/undo-cancel", headers=self.teacher
        )
        self.assertEqual(restored.status_code, 200, restored.get_json())
        self.assertEqual(restored.get_json()["data"]["status"], "published")
        self.assertEqual(self._result_count(exam_id), roster_count)

    def test_16_archive_and_undo_preserve_exam_and_result_rows(self):
        created = self.client.post(
            "/api/exams/simple", json=self._payload(exam_date="2028-06-20"), headers=self.teacher
        )
        self.assertEqual(created.status_code, 201, created.get_json())
        exam_id = created.get_json()["data"]["id"]
        self._insert_result_row(exam_id)
        roster_count = self._result_count(exam_id)

        archived = self.client.delete("/api/exams/" + exam_id, headers=self.teacher)
        self.assertEqual(archived.status_code, 200, archived.get_json())
        conn = exams_api._conn()
        try:
            row = conn.execute("SELECT status FROM exams WHERE id=?", (exam_id,)).fetchone()
            self.assertEqual(row["status"], "deleted")
        finally:
            conn.close()
        self.assertEqual(self._result_count(exam_id), roster_count)
        listed = self.client.get("/api/exams/simple", headers=self.teacher).get_json()["data"]
        self.assertFalse(any(item["id"] == exam_id for item in listed))

        undone = self.client.post(
            "/api/exams/simple/" + exam_id + "/undo-delete", headers=self.teacher
        )
        self.assertEqual(undone.status_code, 200, undone.get_json())
        self.assertEqual(undone.get_json()["data"]["status"], "draft")
        self.assertEqual(self._result_count(exam_id), roster_count)

    def test_17_archive_is_blocked_after_marks_are_recorded(self):
        created = self.client.post(
            "/api/exams/simple", json=self._payload(exam_date="2028-06-21"), headers=self.teacher
        )
        self.assertEqual(created.status_code, 201, created.get_json())
        exam_id = created.get_json()["data"]["id"]
        self._insert_result_row(exam_id, score=91)

        archived = self.client.delete("/api/exams/" + exam_id, headers=self.teacher)
        self.assertEqual(archived.status_code, 409, archived.get_json())
        exam = next(
            item for item in self.client.get("/api/exams/simple", headers=self.teacher).get_json()["data"]
            if item["id"] == exam_id
        )
        self.assertEqual(exam["status"], "draft")
        self.assertEqual(self._result_count(exam_id), 1)

    def test_18_weekend_schedules_are_rejected_server_side(self):
        response = self.client.post(
            "/api/exams/simple", json=self._payload(exam_date="2028-06-03"), headers=self.teacher
        )
        self.assertEqual(response.status_code, 400, response.get_json())
        self.assertIn("weekday", response.get_json()["error"].lower())

    def test_19_teacher_cannot_mutate_another_actors_exam(self):
        created = self.client.post(
            "/api/exams/simple", json=self._payload(exam_date="2028-06-22"), headers=self.principal
        )
        self.assertEqual(created.status_code, 201, created.get_json())
        exam_id = created.get_json()["data"]["id"]
        updated = self.client.put(
            "/api/exams/simple/" + exam_id,
            json=self._payload(exam_date="2028-06-23"), headers=self.teacher,
        )
        archived = self.client.delete("/api/exams/" + exam_id, headers=self.teacher)
        cancelled = self.client.post(
            "/api/exams/simple/" + exam_id + "/cancel", json={}, headers=self.teacher
        )
        self.assertEqual(updated.status_code, 403, updated.get_json())
        self.assertEqual(archived.status_code, 403, archived.get_json())
        self.assertEqual(cancelled.status_code, 403, cancelled.get_json())

    def test_20_grade_access_requires_staff_and_teacher_ownership(self):
        created = self.client.post(
            "/api/exams/simple", json=self._payload(exam_date="2028-06-26"), headers=self.principal
        )
        self.assertEqual(created.status_code, 201, created.get_json())
        exam_id = created.get_json()["data"]["id"]
        self._insert_result_row(exam_id)

        anonymous_read = self.client.get("/api/exams/" + exam_id + "/grades")
        student_read = self.client.get("/api/exams/" + exam_id + "/grades", headers=self.student)
        teacher_read = self.client.get("/api/exams/" + exam_id + "/grades", headers=self.teacher)
        teacher_write = self.client.put(
            "/api/exams/" + exam_id + "/grades",
            json={"grades": [{"student_id": "STU-QA-1", "score": 99, "attendance_status": "present"}]},
            headers=self.teacher,
        )

        self.assertEqual(anonymous_read.status_code, 401, anonymous_read.get_json())
        self.assertEqual(student_read.status_code, 403, student_read.get_json())
        self.assertEqual(teacher_read.status_code, 403, teacher_read.get_json())
        self.assertEqual(teacher_write.status_code, 403, teacher_write.get_json())
        conn = exams_api._conn()
        try:
            result = conn.execute(
                "SELECT score FROM exam_student_results WHERE exam_id=? AND student_id=?",
                (exam_id, "STU-QA-1"),
            ).fetchone()
            self.assertIsNone(result["score"])
        finally:
            conn.close()

    def test_21_saved_default_present_attendance_locks_published_schedule(self):
        exam_id = self._publish_teacher_exam("2028-06-28")
        self._insert_result_row(exam_id)
        saved = self.client.put(
            "/api/exams/" + exam_id + "/grades",
            json={"grades": [{
                "student_id": "STU-QA-1", "attendance_status": "present",
                "score": None, "teacher_feedback": "",
            }]},
            headers=self.teacher,
        )
        self.assertEqual(saved.status_code, 200, saved.get_json())
        self.assertEqual(saved.get_json()["result_status"], "draft")

        schedule_edit = self.client.put(
            "/api/exams/simple/" + exam_id,
            json=self._payload(exam_date="2028-06-29"), headers=self.teacher,
        )
        cancellation = self.client.post(
            "/api/exams/simple/" + exam_id + "/cancel", json={}, headers=self.teacher
        )
        self.assertEqual(schedule_edit.status_code, 409, schedule_edit.get_json())
        self.assertEqual(cancellation.status_code, 409, cancellation.get_json())
        current = next(
            item for item in self.client.get("/api/exams/simple", headers=self.teacher).get_json()["data"]
            if item["id"] == exam_id
        )
        self.assertEqual(current["status"], "published")
        self.assertEqual(current["exam_date"], "2028-06-28")
        self.assertEqual(self._result_count(exam_id), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
