import time
import unittest
import server


class StaffApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = server.app.test_client()
        cls.admin_headers = {'Authorization': 'Bearer mock-jwt-token-admin'}
        cls.principal_headers = {'Authorization': 'Bearer mock-jwt-token-principal'}
        cls.teacher_headers = {'Authorization': 'Bearer mock-jwt-token-teacher'}
        cls.staff_headers = {'Authorization': 'Bearer mock-jwt-token-staff'}
        cls.student_headers = {'Authorization': 'Bearer mock-jwt-token-student'}
        cls._run_suffix = str(int(time.time() * 1000))

    def _create_staff(self, headers=None, **overrides):
        payload = {
            'first_name': 'Test', 'last_name': 'User',
            'staff_email': f'test.user.{self._run_suffix}.{overrides.get("email_suffix", "x")}@ngis.edu.kh',
            'position': 'Teacher', 'department': 'Mathematics',
            'campus': 'Tuol Kork', 'employment_status': 'active',
        }
        payload.update(overrides)
        resp = self.client.post(
            '/api/staff/staff', json=payload,
            headers=headers or self.admin_headers,
            content_type='application/json',
        )
        return resp

    def _first_staff_id(self):
        resp = self.client.get('/api/staff/staff?per_page=1', headers=self.admin_headers)
        items = resp.get_json().get('items', [])
        return items[0]['staff_id'] if items else None

    def test_context_available_to_admin(self):
        resp = self.client.get('/api/staff/context', headers=self.admin_headers)
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertIn('data', payload)
        self.assertTrue(payload['data'].get('can_manage'))
        self.assertTrue(payload['data'].get('can_view'))

    def test_directory_available_to_admin(self):
        resp = self.client.get('/api/staff/staff?per_page=1', headers=self.admin_headers)
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertIn('items', payload)
        self.assertIn('meta', payload)

    def test_directory_requires_auth(self):
        resp = self.client.get('/api/staff/staff')
        self.assertEqual(resp.status_code, 401)

    def test_student_cannot_view_staff_directory(self):
        resp = self.client.get('/api/staff/staff', headers=self.student_headers)
        # Student either lacks a resolving actor (401) or is out of scope (403).
        self.assertIn(resp.status_code, (401, 403))

    def test_create_staff_requires_admin(self):
        resp = self.client.post(
            '/api/staff/staff',
            json={'first_name': 'Jane', 'last_name': 'Doe', 'staff_email': 'jane.doe.test@ngis.edu.kh', 'position': 'Teacher'},
            headers=self.teacher_headers,
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 403)

    def test_create_staff_success(self):
        resp = self._create_staff(email_suffix='jane')
        self.assertEqual(resp.status_code, 201)
        payload = resp.get_json()
        self.assertIn('staff_id', payload['data'])

    def test_create_staff_duplicate_email(self):
        self._create_staff(email_suffix='dup1')
        resp = self._create_staff(email_suffix='dup1')
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.get_json()['error']['code'], 'DUPLICATE_EMAIL')

    def test_get_staff_profile(self):
        sid = self._first_staff_id()
        self.assertIsNotNone(sid)
        r2 = self.client.get(f'/api/staff/staff/{sid}', headers=self.admin_headers)
        self.assertEqual(r2.status_code, 200)
        p = r2.get_json()['data']
        self.assertIn('profile', p)
        self.assertEqual(p['profile']['staff_id'], sid)

    def test_update_staff_requires_admin(self):
        sid = self._first_staff_id()
        self.assertIsNotNone(sid)
        resp = self.client.patch(
            f'/api/staff/staff/{sid}',
            json={'admin_remarks': 'test'},
            headers=self.teacher_headers,
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 403)

    def test_update_staff_no_changes_rejected(self):
        sid = self._first_staff_id()
        self.assertIsNotNone(sid)
        resp = self.client.patch(
            f'/api/staff/staff/{sid}',
            json={},
            headers=self.admin_headers,
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)

    def test_archive_and_restore_staff(self):
        resp = self._create_staff(email_suffix='archive')
        self.assertEqual(resp.status_code, 201)
        sid = resp.get_json()['data']['staff_id']

        r2 = self.client.post(f'/api/staff/staff/{sid}/archive', json={}, headers=self.admin_headers, content_type='application/json')
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.get_json()['data']['employment_status'], 'archived')

        r3 = self.client.post(f'/api/staff/staff/{sid}/restore', json={}, headers=self.admin_headers, content_type='application/json')
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(r3.get_json()['data']['employment_status'], 'active')

    def test_archive_requires_admin(self):
        sid = self._first_staff_id()
        self.assertIsNotNone(sid)
        resp = self.client.post(f'/api/staff/staff/{sid}/archive', json={}, headers=self.teacher_headers, content_type='application/json')
        self.assertEqual(resp.status_code, 403)

    def test_add_employment_history_requires_admin(self):
        sid = self._first_staff_id()
        self.assertIsNotNone(sid)
        resp = self.client.post(
            f'/api/staff/staff/{sid}/employment-history',
            json={'position': 'Teacher', 'department': 'Mathematics', 'start_date': '2026-01-01'},
            headers=self.teacher_headers,
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 403)

    def test_audit_log_available_to_admin(self):
        sid = self._first_staff_id()
        self.assertIsNotNone(sid)
        resp = self.client.get(f'/api/staff/staff/{sid}/audit', headers=self.admin_headers)
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertIn('data', payload)

    def test_export_requires_admin(self):
        resp = self.client.get('/api/staff/staff/export', headers=self.teacher_headers)
        self.assertEqual(resp.status_code, 403)


if __name__ == '__main__':
    unittest.main()
