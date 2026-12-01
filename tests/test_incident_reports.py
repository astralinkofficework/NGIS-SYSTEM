#!/usr/bin/env python3
"""Comprehensive backend, security, and workflow tests for Incident Reports."""

import io
import json
import os
import pathlib
import struct
import sys
import unittest
import uuid
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import server  # noqa: E402


def _make_png(w=4, h=4):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x17\x6b\x45" * w for _ in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


PNG_1X1 = _make_png()


class IncidentReportsApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.app.config["TESTING"] = True
        cls.client = server.app.test_client()
        cls.teacher_headers = {"Authorization": "Bearer mock-jwt-token-teacher"}
        cls.principal_headers = {"Authorization": "Bearer mock-jwt-token-principal"}
        cls.student_headers = {"Authorization": "Bearer mock-jwt-token-student"}
        cls.super_headers = {"Authorization": "Bearer mock-jwt-token-superadmin"}
        cls.staff_headers = {"Authorization": "Bearer mock-jwt-token-staff"}

    def test_01_unauthenticated_and_student_forbidden(self):
        r = self.client.get("/api/incidents")
        self.assertEqual(r.status_code, 401)

        for hdrs in (self.student_headers, self.staff_headers):
            r_ctx = self.client.get("/api/incidents/context", headers=hdrs)
            self.assertEqual(r_ctx.status_code, 403)
            r_list = self.client.get("/api/incidents", headers=hdrs)
            self.assertEqual(r_list.status_code, 403)
            r_post = self.client.post("/api/incidents", headers=hdrs, json={
                "title": "Blocked test", "category": "other",
                "incident_at": "2026-12-01T10:00", "priority": "normal",
                "description": "Students must never submit or read incident reports.",
            })
            self.assertEqual(r_post.status_code, 403)

    def test_02_context_auto_identifies_teacher_and_principal(self):
        r = self.client.get("/api/incidents/context", headers=self.teacher_headers)
        self.assertEqual(r.status_code, 200)
        data = r.get_json()["data"]
        self.assertEqual(data["actor"]["role"], "teacher")
        self.assertTrue(data["assigned_principal"]["name"])
        self.assertEqual(len(data["categories"]), 9)
        self.assertTrue(data["escalation_recipient"]["id"])

    def test_03_create_attachment_security_and_duplicate_guard(self):
        # Disguised PNG rejected
        r_bad = self.client.post(
            "/api/incidents",
            headers=self.teacher_headers,
            data={
                "title": "Bad file test",
                "category": "safety_security",
                "incident_at": "2026-12-01T09:30",
                "priority": "high",
                "description": "Testing disguised executable uploaded as PNG file.",
                "attachments": (io.BytesIO(b"MZ_FAKE_EXE_NOT_PNG"), "fake.png"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(r_bad.status_code, 400)

        token = "tok-" + uuid.uuid4().hex[:8]
        r_ok = self.client.post(
            "/api/incidents",
            headers=self.teacher_headers,
            data={
                "title": "Science corridor wet floor hazard",
                "category": "facilities_equipment",
                "incident_at": "2026-12-01T09:40",
                "priority": "high",
                "involved_subject": "Building B · Floor 2",
                "description": "Water leak near stairwell creating slip hazard between classes.",
                "submission_token": token,
                "attachments": (io.BytesIO(PNG_1X1), "hazard_photo.png"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(r_ok.status_code, 201, r_ok.get_data(as_text=True))
        created = r_ok.get_json()["data"]
        inc_id = created["id"]
        self.assertEqual(created["status"], "submitted")
        self.assertEqual(len(created["attachments"]), 1)
        att_url = created["attachments"][0]["preview_url"]

        # Duplicate submission with same token rejected
        r_dup = self.client.post(
            "/api/incidents",
            headers=self.teacher_headers,
            json={
                "title": "Science corridor wet floor hazard",
                "category": "facilities_equipment",
                "incident_at": "2026-12-01T09:40",
                "priority": "high",
                "description": "Water leak near stairwell creating slip hazard between classes.",
                "submission_token": token,
            },
        )
        self.assertEqual(r_dup.status_code, 409)

        # Attachment authorized for teacher & principal, forbidden for student & direct static
        self.assertEqual(self.client.get(att_url, headers=self.teacher_headers).status_code, 200)
        self.assertEqual(self.client.get(att_url, headers=self.principal_headers).status_code, 200)
        self.assertEqual(self.client.get(att_url, headers=self.student_headers).status_code, 403)
        self.assertEqual(self.client.get(att_url).status_code, 401)
        self.assertEqual(self.client.get("/.data/incident_storage/x.png").status_code, 403)

        # Student notifications never receive confidential incident notifications
        r_stu_notif = self.client.get("/api/notifications", headers=self.student_headers)
        self.assertEqual(r_stu_notif.status_code, 200)
        for n in r_stu_notif.get_json()["data"]:
            self.assertFalse(n.get("confidential"))

        # Principal sees confidential notification
        r_prn_notif = self.client.get("/api/notifications", headers=self.principal_headers)
        self.assertEqual(r_prn_notif.status_code, 200)
        self.assertTrue(any(n.get("incidentId") == inc_id for n in r_prn_notif.get_json()["data"]))

        # Teacher cannot call Principal workflow endpoints
        self.assertEqual(
            self.client.post(f"/api/incidents/{inc_id}/acknowledge", headers=self.teacher_headers).status_code,
            403,
        )

        # Principal acknowledges -> starts review -> responds -> resolves
        r_ack = self.client.post(f"/api/incidents/{inc_id}/acknowledge", headers=self.principal_headers)
        self.assertEqual(r_ack.status_code, 200)
        self.assertEqual(r_ack.get_json()["data"]["status"], "acknowledged")
        self.assertTrue(r_ack.get_json()["data"]["acknowledged_at"])

        # Undo after Principal acknowledged must be rejected (409)
        r_undo_late = self.client.post(f"/api/incidents/{inc_id}/undo", headers=self.teacher_headers)
        self.assertEqual(r_undo_late.status_code, 409)

        r_rev = self.client.post(f"/api/incidents/{inc_id}/review", headers=self.principal_headers)
        self.assertEqual(r_rev.status_code, 200)
        self.assertEqual(r_rev.get_json()["data"]["status"], "under_review")
        self.assertTrue(r_rev.get_json()["data"]["under_review_at"])

        r_resp = self.client.post(
            f"/api/incidents/{inc_id}/respond",
            headers=self.principal_headers,
            json={"message": "Maintenance team has been assigned to clear and repair the leak."},
        )
        self.assertEqual(r_resp.status_code, 200)
        events = r_resp.get_json()["data"]["events"]
        self.assertTrue(any(e["event_type"] == "response_added" for e in events))

        r_res = self.client.post(
            f"/api/incidents/{inc_id}/resolve",
            headers=self.principal_headers,
            json={"note": "Leak fixed and corridor dry."},
        )
        self.assertEqual(r_res.status_code, 200)
        res_data = r_res.get_json()["data"]
        self.assertEqual(res_data["status"], "resolved")
        self.assertTrue(res_data["resolved_at"])

        # Clean up test record from DB
        from incident_reports_api import _conn
        conn = _conn()
        try:
            conn.execute("DELETE FROM incident_reports WHERE id=?", (inc_id,))
            conn.execute("DELETE FROM incident_notifications WHERE incident_id=?", (inc_id,))
            conn.commit()
        finally:
            conn.close()

    def test_04_undo_within_window_withdraws_and_restores_draft(self):
        r = self.client.post(
            "/api/incidents",
            headers=self.teacher_headers,
            json={
                "title": "Temporary undo test report",
                "category": "academic_concerns",
                "incident_at": "2026-12-01T10:15",
                "priority": "normal",
                "involved_subject": "Grade 11B",
                "description": "Created specifically to verify immediate 5-second undo withdrawal.",
                "submission_token": "undo-" + uuid.uuid4().hex[:8],
            },
        )
        self.assertEqual(r.status_code, 201)
        inc_id = r.get_json()["data"]["id"]

        r_undo = self.client.post(f"/api/incidents/{inc_id}/undo", headers=self.teacher_headers)
        self.assertEqual(r_undo.status_code, 200)
        draft = r_undo.get_json()["data"]["restored_draft"]
        self.assertEqual(draft["title"], "Temporary undo test report")
        self.assertEqual(draft["involved_subject"], "Grade 11B")

        # Withdrawn report no longer appears in list
        r_get = self.client.get(f"/api/incidents/{inc_id}", headers=self.teacher_headers)
        self.assertEqual(r_get.status_code, 404)

    def test_05_alternative_route_for_principal_concern_is_hidden_from_principal(self):
        r = self.client.post(
            "/api/incidents",
            headers=self.teacher_headers,
            json={
                "title": "Confidential escalation to oversight",
                "category": "staff_concerns",
                "incident_at": "2026-12-01T11:00",
                "priority": "high",
                "description": "Escalated report involving campus leadership routed to School Administration.",
                "routing_target": "superadmin",
                "submission_token": "esc-" + uuid.uuid4().hex[:8],
            },
        )
        self.assertEqual(r.status_code, 201)
        esc_id = r.get_json()["data"]["id"]

        # Assigned Principal cannot see or access this escalated report
        self.assertEqual(self.client.get(f"/api/incidents/{esc_id}", headers=self.principal_headers).status_code, 403)
        prn_list = self.client.get("/api/incidents", headers=self.principal_headers).get_json()["data"]
        self.assertFalse(any(x["id"] == esc_id for x in prn_list))

        # Submitting teacher and Super Admin oversight CAN see it
        self.assertEqual(self.client.get(f"/api/incidents/{esc_id}", headers=self.teacher_headers).status_code, 200)
        self.assertEqual(self.client.get(f"/api/incidents/{esc_id}", headers=self.super_headers).status_code, 200)

        # Clean up test records from DB so seeded/real state stays clean
        from incident_reports_api import _conn
        conn = _conn()
        try:
            conn.execute("DELETE FROM incident_reports WHERE id=?", (esc_id,))
            conn.commit()
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
