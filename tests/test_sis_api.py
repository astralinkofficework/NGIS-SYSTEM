import unittest
import server

class SISApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = server.app.test_client()
        cls.admin_headers = {'Authorization': 'Bearer mock-jwt-token-admin'}
        cls.teacher_headers = {'Authorization': 'Bearer mock-jwt-token-teacher'}
        cls.student_headers = {'Authorization': 'Bearer mock-jwt-token-student'}

    def test_context_available_to_admin(self):
        resp = self.client.get('/api/sis/context', headers=self.admin_headers)
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertIn('data', payload)
        self.assertIn('options', payload['data'])
        self.assertIn('academicYears', payload['data']['options'])

    def test_directory_available_to_admin(self):
        resp = self.client.get('/api/sis/students?per_page=1', headers=self.admin_headers)
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertIn('data', payload)
        self.assertIn('meta', payload)
        self.assertGreaterEqual(len(payload['data']), 1)

    def test_teacher_out_of_scope_for_other_student(self):
        resp = self.client.get('/api/sis/students/DMO-STD-0107', headers=self.teacher_headers)
        self.assertEqual(resp.status_code, 403)
        payload = resp.get_json()
        self.assertEqual(payload['error']['code'], 'STUDENT_OUT_OF_SCOPE')

    def test_student_sees_own_profile_and_masks_restricted_data(self):
        resp = self.client.get('/api/sis/students/2026-STD-0142', headers=self.student_headers)
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertIn('data', payload)
        data = payload['data']
        self.assertEqual(data['student']['id'], '2026-STD-0142')
        # Student self-view masks restricted related data server-side.
        self.assertIsNone(data.get('medical'))
        self.assertEqual(data.get('guardians'), [])

    def test_patch_with_no_changes_is_rejected(self):
        resp = self.client.patch(
            '/api/sis/students/DMO-STD-0107',
            json={'changes': {}, 'reason': 'none', 'version': 0},
            headers=self.admin_headers,
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 400)
        payload = resp.get_json()
        self.assertEqual(payload['error']['code'], 'NO_CHANGES')

    def test_unauthenticated_request_is_rejected(self):
        resp = self.client.get('/api/sis/students/DMO-STD-0107')
        self.assertEqual(resp.status_code, 401)

if __name__ == '__main__':
    unittest.main()
