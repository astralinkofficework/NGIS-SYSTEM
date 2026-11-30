#!/usr/bin/env python3
"""Permanent architecture regression guard:
1. Confirms complete removal of the Attendance system (DB, APIs, HTML pages, icons, configs).
2. Verifies core academic & portal endpoints stay healthy (HTTP 200).
3. Verifies Global 24x24 thin outlined SVG icons (stroke-width="1.5") and AGENTS.md standards.
"""
import json
import pathlib
import sqlite3
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import server  # noqa: E402


class PermanentArchitectureGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.app.config['TESTING'] = True
        cls.client = server.app.test_client()
        cls.admin_token = cls._login('admin@ngis.edu.kh')
        cls.teacher_token = cls._login('teacher@ngis.edu.kh')
        cls.student_token = cls._login('student@ngis.edu.kh')
        cls.principal_token = cls._login('principal@ngis.edu.kh')

    @classmethod
    def _login(cls, email):
        res = cls.client.post('/api/auth/login', json={'email': email, 'password': 'password123'})
        assert res.status_code == 200, res.get_json()
        return res.get_json()['data']['token']

    def test_database_has_no_attendance_tables_or_indexes(self):
        db_path = ROOT / '.data' / 'academic.sqlite3'
        self.assertTrue(db_path.exists())
        conn = sqlite3.connect(str(db_path))
        try:
            chk = conn.execute('PRAGMA integrity_check').fetchone()[0]
            self.assertEqual(chk, 'ok')
            objs = [
                r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE lower(name) LIKE '%attendance%'"
                ).fetchall()
            ]
            self.assertEqual(objs, [])
        finally:
            conn.close()

    def test_retired_attendance_apis_return_410(self):
        endpoints = [
            ('GET', '/api/academic/attendance', self.student_token),
            ('POST', '/api/academic/attendance', self.teacher_token),
            ('GET', '/api/academic/attendance-by-class', self.student_token),
            ('GET', '/api/academic/attendance-by-day', self.student_token),
            ('POST', '/api/academic/admin/override-attendance', self.admin_token),
            ('GET', '/api/attendance', self.principal_token),
            ('GET', '/api/principal/attendance-by-day', self.principal_token),
            ('POST', '/api/principal/attendance/correct', self.principal_token),
            ('GET', '/api/teacher-mgmt/attendance', self.admin_token),
            ('GET', '/api/student-mgmt/absence-stats', self.admin_token),
        ]
        for method, path, tok in endpoints:
            res = self.client.open(path, method=method, headers={'Authorization': f'Bearer {tok}'})
            self.assertEqual(res.status_code, 410, f'Expected 410 for {method} {path}, got {res.status_code}')
            body = res.get_json()
            self.assertEqual(body['error']['code'], 'RESOURCE_RETIRED')

    def test_deleted_attendance_pages_return_404(self):
        removed = [
            '/pages/admin/admin-attendance.html',
            '/pages/admin/admin-absence-stats.html',
            '/pages/principal/principal-attendance.html',
            '/pages/teacher/teacher-attendance.html',
            '/pages/teacher/js/attendance.js',
            '/pages/student/student-attendance.html',
        ]
        for url in removed:
            res = self.client.get(url)
            self.assertEqual(res.status_code, 404, f'Expected 404 for {url}, got {res.status_code}')

    def test_core_non_attendance_apis_healthy(self):
        checks = [
            ('/api/academic/report-cards/details?studentId=2026-STD-0142', self.student_token),
            ('/api/teacher/classes', self.teacher_token),
            ('/api/student/dashboard', self.student_token),
            ('/api/student/profile', self.student_token),
            ('/api/admin/stats', self.admin_token),
            ('/api/principal/stats', self.principal_token),
            ('/api/roles-mgmt/roles', self.admin_token),
            ('/api/search?q=math', self.student_token),
        ]
        for path, tok in checks:
            res = self.client.get(path, headers={'Authorization': f'Bearer {tok}'})
            self.assertEqual(res.status_code, 200, f'Expected 200 for {path}, got {res.status_code}: {res.get_data(as_text=True)[:180]}')

    def test_sidebar_and_roles_have_zero_attendance_items(self):
        nav = json.loads((ROOT / 'data' / 'sidebar_nav.json').read_text(encoding='utf-8'))
        serialized = json.dumps(nav).lower()
        self.assertNotIn('attendance', serialized)
        self.assertNotIn('absence', serialized)

    def test_icon_engine_uses_thin_24x24_outlined_svgs_and_agents_codifies_standards(self):
        icons_js = (ROOT / 'assets' / 'js' / 'action-icons.js').read_text(encoding='utf-8')
        self.assertIn('viewBox="0 0 24 24"', icons_js)
        self.assertIn('stroke-width="1.5"', icons_js)
        for required_key in ('help:', 'timetable:', 'notebook:', 'departments:', 'lostFound:', 'megaphone:'):
            self.assertIn(required_key, icons_js)
        self.assertNotIn('attendance:', icons_js)

        design_css = (ROOT / 'assets' / 'css' / 'design-system.css').read_text(encoding='utf-8')
        self.assertNotIn('stroke-width: 0 !important;', design_css)
        bottom_css = (ROOT / 'assets' / 'css' / 'bottom-nav.css').read_text(encoding='utf-8')
        self.assertIn('fill: none !important;', bottom_css)

        agents = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
        self.assertIn('stroke-width="1.5"', agents)
        self.assertIn('Feather Icons / Tabler Icons', agents)
        self.assertIn('Mobile Back Navigation System', agents)
        self.assertIn('All fields are required unless marked optional.', agents)
        self.assertIn('Attendance Module Permanently Removed', agents)
        self.assertIn('Unified Page Header, Vertical Alignment & Mandatory Divider', agents)

    def test_teacher_portal_title_alignment_standards(self):
        tp_css = (ROOT / 'assets' / 'css' / 'teacher-portal.css').read_text(encoding='utf-8')
        self.assertIn('align-items: center;', tp_css)
        self.assertIn('margin: 0 !important;', tp_css)
        self.assertIn('body[data-role="teacher"] .tp-title-row', tp_css)
        self.assertIn('body[data-role="teacher"] .tp-title-icon', tp_css)
        self.assertIn('.tp-title-row > h1.tp-page-title', tp_css)
        ds_css = (ROOT / 'assets' / 'css' / 'design-system.css').read_text(encoding='utf-8')
        self.assertIn(':not(.tp-page-title):not(.exw-page-title)', ds_css)

    def test_centralized_status_badge_system_and_agents_rules(self):
        sb_css = (ROOT / 'assets' / 'css' / 'status-badges.css').read_text(encoding='utf-8')
        for token in ('#176B45', '#C62828', '#967000', '#FFFFFF', '9999px', '.status-success', '.status-error', '.status-pending'):
            self.assertIn(token, sb_css)

        ns_js = (ROOT / 'assets' / 'js' / 'ngis-status.js').read_text(encoding='utf-8')
        for token in ('submitted_awaiting_review: "pending"', 'needs_correction: "pending"', 'unpublished: "pending"', 'graded: "success"', 'missing: "error"', 'overdue: "error"', 'normalizeDom'):
            self.assertIn(token, ns_js)

        layout_js = (ROOT / 'assets' / 'js' / 'layout.js').read_text(encoding='utf-8')
        self.assertIn('assets/css/status-badges.css', layout_js)
        self.assertIn('window.NGIS_STATUS.normalizeDom', layout_js)

        agents = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
        self.assertIn('Status Badge Design & Semantic Color Standard', agents)
        self.assertIn('#967000', agents)
        self.assertIn('#C62828', agents)


if __name__ == '__main__':
    unittest.main()
