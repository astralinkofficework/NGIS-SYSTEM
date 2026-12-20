import base64
import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server


class AvatarApiSmokeTest(unittest.TestCase):
    def test_student_avatar_upload_and_reset_are_isolated_and_authenticated(self):
        client = server.app.test_client()
        headers = {'Authorization': 'Bearer mock-jwt-token-student'}
        identity_response = client.get('/api/auth/me', headers=headers)
        self.assertEqual(identity_response.status_code, 200)
        authenticated_id = str(identity_response.get_json()['data']['id'])
        forged_id = 'forged-student-target'

        image_buffer = BytesIO()
        Image.new('RGB', (2, 2), (20, 80, 140)).save(image_buffer, format='PNG')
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
                upload = client.post(
                    '/api/student/profile/avatar?student_id=' + forged_id,
                    headers=headers,
                    json={'avatarBase64': 'data:image/png;base64,' + encoded_image},
                )
                self.assertEqual(upload.status_code, 200)
                avatar_url = upload.get_json()['avatarUrl']
                self.assertIn('avatar_' + authenticated_id + '_', avatar_url)

                image_path = Path(temp_dir) / avatar_url.lstrip('/')
                self.assertTrue(image_path.is_file())
                with Image.open(image_path) as saved_image:
                    saved_image.verify()

                uploaded_records = json.loads(overlay_path.read_text(encoding='utf-8'))
                uploaded_student = next(item for item in uploaded_records if item['id'] == authenticated_id)
                untouched_student = next(item for item in uploaded_records if item['id'] == forged_id)
                self.assertEqual(uploaded_student['avatar'], avatar_url)
                self.assertEqual(untouched_student['avatar'], 'before-forged-avatar')

                reset = client.delete(
                    '/api/student/profile/avatar?student_id=' + forged_id,
                    headers=headers,
                )
                self.assertEqual(reset.status_code, 200)
                self.assertTrue(reset.get_json()['success'])

                reset_records = json.loads(overlay_path.read_text(encoding='utf-8'))
                reset_student = next(item for item in reset_records if item['id'] == authenticated_id)
                untouched_student = next(item for item in reset_records if item['id'] == forged_id)
                self.assertEqual(reset_student['avatar'], reset.get_json()['avatarUrl'])
                self.assertEqual(untouched_student['avatar'], 'before-forged-avatar')


if __name__ == '__main__':
    unittest.main()
