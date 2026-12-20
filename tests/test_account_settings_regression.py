import base64
import copy
import json
import sqlite3
import tempfile
from io import BytesIO

from PIL import Image
import unittest
from pathlib import Path
from unittest.mock import patch

import server


ROOT = Path(__file__).resolve().parents[1]


class AccountSettingsSourceRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.account_js = (ROOT / 'assets/js/account-settings.js').read_text(encoding='utf-8')
        cls.navbar_js = (ROOT / 'assets/js/navbar.js').read_text(encoding='utf-8')
        cls.classes_js = (ROOT / 'assets/js/student-classes.js').read_text(encoding='utf-8')
        cls.native_js = (ROOT / 'assets/js/native-ui.js').read_text(encoding='utf-8')
        cls.native_css = (ROOT / 'assets/css/native-ui.css').read_text(encoding='utf-8')

    def test_student_class_host_is_strict_and_never_receives_demo_fallback(self):
        self.assertIn('data-ngis-student-classes-strict="true"', self.account_js)
        self.assertIn('function isStrictNode(node)', self.classes_js)
        self.assertIn('if (isStrictNode(node)) return;', self.classes_js)
        self.assertIn('markStrictNodesUnavailable(nodes);', self.classes_js)
        self.assertIn("if (isStrictNode(node)) markUnavailable(node);", self.classes_js)

    def test_mobile_account_screens_reuse_fullview_with_back_handler(self):
        self.assertIn('function showMobileScreen(view, options)', self.account_js)
        self.assertIn('function returnMobileScreen(view)', self.account_js)
        self.assertIn('onBack: function ()', self.account_js)
        self.assertIn('function openMobileView(section, trigger)', self.account_js)
        self.assertIn('trigger: trigger,', self.account_js)
        self.assertIn('function backSheet(current)', self.native_js)
        self.assertIn('onBack: opts.onBack', self.native_js)
        self.assertIn('current.trigger && current.trigger.isConnected ? current.trigger : current.prevFocus', self.native_js)
        self.assertIn('.ngis-sheet-backdrop--fullscreen .ngis-sheet-panel--fullscreen', self.native_css)

    def test_unsupported_two_factor_control_is_not_rendered(self):
        self.assertNotIn('data-action="manage-2fa"', self.account_js)
        self.assertNotIn('Two-Factor Authentication</span>', self.account_js)

    def test_student_profile_has_two_accessible_sections_and_live_activity_controls(self):
        self.assertIn("var SECTIONS = IS_STUDENT_PROFILE ? ['personal', 'activity']", self.account_js)
        self.assertIn('function ensureActivityLoaded()', self.account_js)
        self.assertIn('function mergeActivityItems(existing, incoming)', self.account_js)
        self.assertIn('data-action="refresh-activity"', self.account_js)
        self.assertIn('data-action="retry-activity"', self.account_js)
        self.assertIn('data-action="load-more-activity"', self.account_js)
        self.assertIn(r"if (!/^\d{4}-\d{2}-\d{2}$/.test(day))", self.account_js)
        self.assertIn("esc(item.title || 'Activity recorded')", self.account_js)
        self.assertIn("esc(item.details || '')", self.account_js)

    def test_navbar_uses_verified_identity_instead_of_static_student_persona(self):
        self.assertIn('fetchIdentityPayload("/api/auth/me", token)', self.navbar_js)
        self.assertIn('fetchIdentityPayload("/api/account/me", token)', self.navbar_js)
        self.assertIn('data-ngis-student-classes-strict="true"', self.navbar_js)
        self.assertNotIn('Seila Chan', self.navbar_js)
        self.assertNotIn('seila.chan@ngis.edu.kh', self.navbar_js)
        self.assertNotIn('getItem("ngis_user")', self.navbar_js)
        self.assertIn('button.disabled = true', self.navbar_js)

    def test_expired_session_clears_shared_profile_state_and_closes_account_menu(self):
        self.assertIn('ngis:session-expired', self.navbar_js)
        self.assertIn('ngis:navbar-identity-unavailable', self.navbar_js)
        self.assertIn('closeAllPanels();', self.navbar_js)
        self.assertIn("window.dispatchEvent(new CustomEvent('ngis:session-expired'", self.account_js)
        self.assertIn("window.addEventListener('ngis:navbar-identity-unavailable'", self.account_js)
        self.assertIn('state.data = null;', self.account_js)
        self.assertIn("window.NGIS_SHEET.close({ force: true, returnFocus: false })", self.account_js)


class AccountSettingsApiRegressionTests(unittest.TestCase):
    def test_student_auth_and_account_api_identity_match_and_ignore_forged_query(self):
        client = server.app.test_client()
        headers = {'Authorization': 'Bearer mock-jwt-token-student'}
        identity = client.get('/api/auth/me', headers=headers)
        account = client.get('/api/account/me?student_id=another-student', headers=headers)
        self.assertEqual(identity.status_code, 200)
        self.assertEqual(account.status_code, 200)
        auth_data = identity.get_json()['data']
        account_data = account.get_json()['data']
        full_name = next(field['value'] for field in account_data['fields'] if field['key'] == 'fullName')
        self.assertEqual(auth_data['role'], 'student')
        self.assertEqual(account_data['role'], 'student')
        self.assertEqual(full_name, ' '.join(filter(None, [auth_data.get('firstName'), auth_data.get('lastName')])) )
        self.assertIn('no-store', account.headers.get('Cache-Control', ''))

    def test_profile_payload_keeps_role_permissions_server_authoritative(self):
        client = server.app.test_client()
        student = client.get('/api/account/me', headers={
            'Authorization': 'Bearer mock-jwt-token-student'
        })
        self.assertEqual(student.status_code, 200)
        student_data = student.get_json()['data']
        self.assertEqual(set(student_data['editableFields']), {'phone', 'address', 'dob', 'gender'})
        self.assertTrue(student_data['canChangePhoto'])
        self.assertFalse(student_data['security']['twoFactorAvailable'])

        teacher = client.get('/api/account/me', headers={
            'Authorization': 'Bearer mock-jwt-token-teacher'
        })
        self.assertEqual(teacher.status_code, 200)
        teacher_data = teacher.get_json()['data']
        self.assertEqual(teacher_data['editableFields'], [])
        self.assertFalse(teacher_data['canChangePhoto'])

        denied_profile = client.post('/api/account/profile', json={'phone': '555-0100'}, headers={
            'Authorization': 'Bearer mock-jwt-token-teacher'
        })
        denied_avatar = client.post('/api/account/avatar', headers={
            'Authorization': 'Bearer mock-jwt-token-teacher'
        })
        self.assertEqual(denied_profile.status_code, 403)
        self.assertEqual(denied_avatar.status_code, 403)

    def test_student_profile_fields_persist_without_touching_project_data(self):
        client = server.app.test_client()
        student_id = '2026-STD-0142'
        isolated_db = copy.deepcopy(server.DB)
        if not any(str(student.get('id')) == student_id for student in isolated_db.get('students', [])):
            isolated_db.setdefault('students', []).append({
                'id': student_id,
                'name': 'Account QA Student',
                'email': 'student@ngis.edu.kh',
                'phone': '',
                'address': '',
                'dob': '',
                'gender': '',
                'campus': 'QA Campus',
                'status': 'active',
            })
        with tempfile.TemporaryDirectory() as temp_dir:
            overlay_path = str(Path(temp_dir) / 'students_overlay.json')
            with patch.object(server, 'DB', isolated_db), patch.object(server, 'STUDENTS_OVERLAY_FILE', overlay_path):
                headers = {'Authorization': 'Bearer mock-jwt-token-student'}
                saved = client.post('/api/account/profile', json={
                    'phone': '555-0142',
                    'address': 'QA address',
                    'dob': '2008-04-05',
                    'gender': 'Other',
                }, headers=headers)
                self.assertEqual(saved.status_code, 200)
                self.assertEqual(saved.get_json()['data']['values']['phone'], '555-0142')

                refreshed = client.get('/api/account/me', headers=headers)
                self.assertEqual(refreshed.status_code, 200)
                values = refreshed.get_json()['data']['values']
                self.assertEqual(values['phone'], '555-0142')
                self.assertEqual(values['address'], 'QA address')
                self.assertEqual(values['dob'], '2008-04-05')
                self.assertEqual(values['gender'], 'Other')
                persisted = json.loads(Path(overlay_path).read_text(encoding='utf-8'))
                saved_record = next(item for item in persisted if str(item.get('id')) == student_id)
                self.assertEqual(saved_record['phone'], '555-0142')

    def test_password_change_updates_only_an_isolated_credential_fixture(self):
        import user_management_api

        client = server.app.test_client()
        account = {
            'id': 'account-qa-student',
            'username': 'account-qa-student',
            'email': 'account-qa-student@example.test',
            'name': 'Account QA Student',
            'password_hash': user_management_api._hash_secret('old-password-123'),
        }
        isolated_store = {'accounts': [account], 'audit_log': []}
        headers = {'Authorization': 'Bearer mock-jwt-token-student'}

        with patch.object(server, '_account_store_entry', return_value=account), \
                patch.object(user_management_api, '_store', return_value=isolated_store), \
                patch.object(user_management_api, '_save_store') as save_store:
            changed = client.post('/api/account/change-password', headers=headers, json={
                'currentPassword': 'old-password-123',
                'newPassword': 'new-password-456',
            })
            self.assertEqual(changed.status_code, 200)
            self.assertTrue(user_management_api._verify_secret(
                'new-password-456', account['password_hash']))
            self.assertFalse(user_management_api._verify_secret(
                'old-password-123', account['password_hash']))
            self.assertFalse(account['must_change_password'])
            save_store.assert_called_once_with(isolated_store)

            rejected = client.post('/api/account/change-password', headers=headers, json={
                'currentPassword': 'old-password-123',
                'newPassword': 'another-password-789',
            })
            self.assertEqual(rejected.status_code, 401)
            self.assertTrue(user_management_api._verify_secret(
                'new-password-456', account['password_hash']))
            save_store.assert_called_once_with(isolated_store)

    def test_account_avatar_upload_validates_and_persists_without_changing_account_identity(self):
        client = server.app.test_client()
        headers = {'Authorization': 'Bearer mock-jwt-token-student'}
        image_buffer = BytesIO()
        Image.new('RGB', (4, 3), (40, 90, 130)).save(image_buffer, format='PNG')
        image_bytes = image_buffer.getvalue()

        with tempfile.TemporaryDirectory() as temp_dir:
            overrides_path = str(Path(temp_dir) / 'account_overrides.json')
            with patch.object(server, 'ROOT', temp_dir), \
                    patch.object(server, 'ACCOUNT_OVERRIDES_FILE', overrides_path):
                uploaded = client.post(
                    '/api/account/avatar',
                    headers=headers,
                    data={'file': (BytesIO(image_bytes), 'profile.png')},
                    content_type='multipart/form-data',
                )
                self.assertEqual(uploaded.status_code, 200)
                avatar_url = uploaded.get_json()['avatarUrl']
                self.assertTrue(avatar_url.startswith('/assets/uploads/avatars/avatar_'))
                saved_path = Path(temp_dir) / avatar_url.lstrip('/')
                self.assertTrue(saved_path.is_file())
                with Image.open(saved_path) as saved_image:
                    saved_image.verify()

                refreshed = client.get('/api/account/me', headers=headers)
                self.assertEqual(refreshed.status_code, 200)
                self.assertEqual(refreshed.get_json()['data']['avatarUrl'], avatar_url)
                persisted = json.loads(Path(overrides_path).read_text(encoding='utf-8'))
                account_record = next(iter(persisted.values()))
                self.assertEqual(account_record['avatarUrl'], avatar_url)

                invalid = client.post(
                    '/api/account/avatar',
                    headers=headers,
                    data={'file': (BytesIO(b'not an image'), 'broken.png')},
                    content_type='multipart/form-data',
                )
                self.assertEqual(invalid.status_code, 400)
                after_invalid = client.get('/api/account/me', headers=headers)
                self.assertEqual(after_invalid.get_json()['data']['avatarUrl'], avatar_url)

    def test_notification_preferences_persist_per_account(self):
        client = server.app.test_client()
        student_headers = {'Authorization': 'Bearer mock-jwt-token-student'}
        with tempfile.TemporaryDirectory() as temp_dir:
            overrides_path = str(Path(temp_dir) / 'account_overrides.json')
            with patch.object(server, 'ACCOUNT_OVERRIDES_FILE', overrides_path):
                saved = client.post('/api/account/preferences', json={
                    'announcements': False,
                    'academicUpdates': True,
                }, headers=student_headers)
                self.assertEqual(saved.status_code, 200)
                self.assertFalse(saved.get_json()['data']['announcements'])

                refreshed = client.get('/api/account/me', headers=student_headers)
                self.assertEqual(refreshed.status_code, 200)
                prefs = refreshed.get_json()['data']['preferences']
                self.assertFalse(prefs['announcements'])
                self.assertTrue(prefs['academicUpdates'])
                self.assertTrue(prefs['assignments'])

    def test_legacy_avatar_upload_uses_authenticated_identity_and_persists_valid_image(self):
        client = server.app.test_client()
        headers = {'Authorization': 'Bearer mock-jwt-token-student'}
        identity_response = client.get('/api/auth/me', headers=headers)
        self.assertEqual(identity_response.status_code, 200)
        authenticated_id = str(identity_response.get_json()['data']['id'])
        forged_id = 'forged-student-target'
        image_buffer = BytesIO()
        Image.new('RGB', (3, 2), (12, 34, 56)).save(image_buffer, format='PNG')
        encoded_image = base64.b64encode(image_buffer.getvalue()).decode('ascii')

        with tempfile.TemporaryDirectory() as temp_dir:
            overlay_path = Path(temp_dir) / 'students_overlay.json'
            overlay_path.write_text(json.dumps([
                {'id': authenticated_id, 'avatar': 'before-authenticated-avatar'},
                {'id': forged_id, 'avatar': 'before-forged-avatar'},
            ]), encoding='utf-8')
            with patch.object(server, 'ROOT', temp_dir), \
                    patch.object(server, 'STUDENTS_OVERLAY_FILE', str(overlay_path)), \
                    patch.object(server.ACADEMIC, 'audit'):
                uploaded = client.post(
                    '/api/student/profile/avatar?student_id=' + forged_id,
                    headers=headers,
                    json={'avatarBase64': 'data:image/png;base64,' + encoded_image},
                )

            self.assertEqual(uploaded.status_code, 200)
            avatar_url = uploaded.get_json()['avatarUrl']
            self.assertIn('avatar_' + authenticated_id + '_', avatar_url)
            image_path = Path(temp_dir) / avatar_url.lstrip('/')
            self.assertTrue(image_path.is_file())
            with Image.open(image_path) as saved_image:
                saved_image.verify()

            persisted = json.loads(overlay_path.read_text(encoding='utf-8'))
            authenticated_student = next(item for item in persisted if item['id'] == authenticated_id)
            forged_student = next(item for item in persisted if item['id'] == forged_id)
            self.assertEqual(authenticated_student['avatar'], avatar_url)
            self.assertEqual(forged_student['avatar'], 'before-forged-avatar')

    def test_legacy_avatar_route_rejects_anonymous_and_non_student_writes(self):
        client = server.app.test_client()
        with tempfile.TemporaryDirectory() as temp_dir, patch.object(server, 'ROOT', temp_dir):
            anonymous_post = client.post(
                '/api/student/profile/avatar?student_id=another-student',
                json={'avatarBase64': 'data:image/png;base64,AA=='},
            )
            anonymous_delete = client.delete('/api/student/profile/avatar?student_id=another-student')
            teacher_post = client.post(
                '/api/student/profile/avatar?student_id=another-student',
                headers={'Authorization': 'Bearer mock-jwt-token-teacher'},
                json={'avatarBase64': 'data:image/png;base64,AA=='},
            )
            teacher_delete = client.delete(
                '/api/student/profile/avatar?student_id=another-student',
                headers={'Authorization': 'Bearer mock-jwt-token-teacher'},
            )

            self.assertEqual(anonymous_post.status_code, 401)
            self.assertEqual(anonymous_delete.status_code, 401)
            self.assertEqual(teacher_post.status_code, 403)
            self.assertEqual(teacher_delete.status_code, 403)
            self.assertFalse((Path(temp_dir) / 'assets').exists())


    def test_student_activity_logs_require_authenticated_self_scope_and_minimize_data(self):
        client = server.app.test_client()
        own_id = '2026-STD-0142'
        other_id = 'other-student-private'

        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / 'activity.sqlite3'
            conn = sqlite3.connect(db_path)
            conn.execute('''CREATE TABLE audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_id TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                action TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                details_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            )''')
            conn.executemany('''INSERT INTO audit_events
                (actor_id, actor_role, action, entity_type, entity_id, reason, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', [
                    (own_id, 'student', 'PROFILE_INFO_UPDATED', 'student_profile', own_id,
                     'private text must not be returned', '{"address":"private address"}', '2026-12-20T10:00:00'),
                    (other_id, 'student', 'FILE_UPLOADED', 'assignment', 'assignment-other',
                     'other student private detail', '{"fileName":"private.pdf"}', '2026-12-20T11:00:00'),
                    ('teacher-private', 'teacher', 'PROFILE_INFO_UPDATED', 'student_profile', own_id,
                     'school staff private detail', '{"note":"private"}', '2026-12-20T12:00:00'),
                ])
            conn.commit()
            conn.close()

            with patch.object(server.ACADEMIC, 'DB_PATH', db_path):
                anonymous = client.get('/api/student/profile/activity-logs?student_id=' + other_id)
                teacher = client.get(
                    '/api/student/profile/activity-logs?student_id=' + other_id,
                    headers={'Authorization': 'Bearer mock-jwt-token-teacher'},
                )
                forged_student_query = client.get(
                    '/api/student/profile/activity-logs?student_id=' + other_id,
                    headers={'Authorization': 'Bearer mock-jwt-token-student'},
                )
                self_request = client.get(
                    '/api/student/profile/activity-logs',
                    headers={'Authorization': 'Bearer mock-jwt-token-student'},
                )

        self.assertEqual(anonymous.status_code, 401)
        self.assertEqual(teacher.status_code, 403)
        self.assertEqual(forged_student_query.status_code, 200)
        payload = forged_student_query.get_json()
        self.assertEqual(payload['total'], 1)
        self.assertEqual([item['action'] for item in payload['logs']], ['PROFILE_INFO_UPDATED'])
        self.assertEqual(payload['logs'][0]['details'], 'Updated personal profile information')
        self.assertNotIn('actor_id', payload['logs'][0])
        self.assertNotIn('extra', payload['logs'][0])
        self.assertEqual(self_request.get_json()['logs'], payload['logs'])
        self.assertIn('no-store', forged_student_query.headers.get('Cache-Control', ''))

    def test_account_avatar_prefers_saved_student_record_photo_over_auth_placeholder(self):
        client = server.app.test_client()
        student_id = '2026-STD-0142'
        with tempfile.TemporaryDirectory() as temp_dir:
            overlay_path = Path(temp_dir) / 'students_overlay.json'
            overrides_path = Path(temp_dir) / 'account_overrides.json'
            overlay_path.write_text(json.dumps([
                {'id': student_id, 'avatar': '/assets/uploads/avatars/legacy-photo.png'}
            ]), encoding='utf-8')
            overrides_path.write_text('{}', encoding='utf-8')
            with patch.object(server, 'STUDENTS_OVERLAY_FILE', str(overlay_path)), \
                    patch.object(server, 'ACCOUNT_OVERRIDES_FILE', str(overrides_path)):
                profile = client.get('/api/account/me', headers={
                    'Authorization': 'Bearer mock-jwt-token-student'
                })
                self.assertEqual(profile.status_code, 200)
                self.assertEqual(profile.get_json()['data']['avatarUrl'],
                                 '/assets/uploads/avatars/legacy-photo.png')

                overrides_path.write_text(json.dumps({
                    'student:' + student_id: {'avatarUrl': '/assets/uploads/avatars/account-photo.png'}
                }), encoding='utf-8')
                account_override = client.get('/api/account/me', headers={
                    'Authorization': 'Bearer mock-jwt-token-student'
                })
                self.assertEqual(account_override.status_code, 200)
                self.assertEqual(account_override.get_json()['data']['avatarUrl'],
                                 '/assets/uploads/avatars/account-photo.png')


if __name__ == '__main__':
    unittest.main()
