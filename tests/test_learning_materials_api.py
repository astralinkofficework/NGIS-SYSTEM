"""Isolated integration tests: real multipart uploads and private storage, no live data."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from flask import Flask, request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lesson_management_api import install


class LearningMaterialsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = {'lessons': [], 'classes': [{'id': 'a', 'name': 'Grade 10A', 'campus': 'Sensok', 'department': 'English'}, {'id': 'b', 'name': 'Grade 11B', 'campus': 'Depo'}],
                   'teachers': [{'id': 't', 'subjects': ['Math']}], 'students': [{'id': 's', 'class': '10A'}, {'id': 'other-student', 'class': '11B'}]}
        self.users = {'teacher': {'id': 't', 'role': 'teacher'}, 'other': {'id': 'other', 'role': 'teacher'},
                      'student': {'id': 's', 'role': 'student'}, 'outsider': {'id': 'other-student', 'role': 'student'},
                      'wrong-campus': {'id': 's', 'role': 'student', 'campus': 'Depo'},
                      'principal': {'id': 'p', 'role': 'principal'}, 'admin': {'id': 'admin', 'role': 'admin'}}
        self.app = self.make_app()
        self.client = self.app.test_client()

    def make_app(self):
        app = Flask(__name__)
        install(app, self.db, lambda: self.users.get(request.headers.get('X-Test-User')),
                lambda u, c: u['role'] in ('admin', 'principal') or c == 'a', self.temp.name)
        return app

    def tearDown(self):
        self.temp.cleanup()

    def call(self, method, path='/api/lessons', role='teacher', **kw):
        return self.client.open(path, method=method, headers={'X-Test-User': role}, **kw)

    def data(self, names=('first.pdf', 'second.pdf')):
        return {'title': 'Limits', 'classId': 'a', 'subjectId': 'Math', 'fileType': 'pdf', 'keepFiles': '[]',
                'files': [(io.BytesIO(b'%PDF-1.4\n test lesson'), n) for n in names]}

    def create(self):
        res = self.call('POST', data=self.data())
        self.assertEqual(res.status_code, 201, res.json)
        return res.json['data']

    def test_multiple_files_persist_and_download(self):
        record = self.create()
        self.assertEqual(len(record['files']), 2)
        self.assertNotIn('stored', record['files'][0])
        response = self.call('GET', record['files'][1]['url'])
        self.assertEqual(response.data, b'%PDF-1.4\n test lesson')
        response.close()
        restarted = self.make_app().test_client()
        res = restarted.get('/api/lessons', headers={'X-Test-User': 'teacher'})
        self.assertEqual(res.json['data'][0]['files'], record['files'])

    def test_edit_keeps_and_replaces_all_files(self):
        record = self.create()
        data = self.data(('replacement.pdf',))
        data.update(title='Edited Limits', keepFiles=json.dumps([record['files'][1]['id']]))
        updated = self.call('PUT', '/api/lessons/' + str(record['id']), data=data)
        self.assertEqual(updated.status_code, 200, updated.json)
        self.assertEqual([f['name'] for f in updated.json['data']['files']], ['second.pdf', 'replacement.pdf'])
        self.assertEqual(self.call('GET', record['files'][0]['url']).status_code, 404)

    def test_delete_removes_record_and_stored_files(self):
        record = self.create()
        self.assertEqual(self.call('DELETE', '/api/lessons/' + str(record['id'])).status_code, 200)
        self.assertEqual(self.call('GET', record['files'][0]['url']).status_code, 404)
        self.assertEqual(list((Path(self.temp.name) / '.data/lesson_storage').glob('*.pdf')), [])

    def test_auth_required(self):
        self.assertEqual(self.call('GET', role='unknown').status_code, 401)
        self.assertEqual(self.call('POST', role='unknown', data=self.data()).status_code, 401)

    def test_students_cannot_write(self):
        self.assertEqual(self.call('POST', role='student', data=self.data()).status_code, 403)

    def test_ownership_enforced(self):
        record = self.create()
        self.assertEqual(self.call('DELETE', '/api/lessons/' + str(record['id']), role='other').status_code, 404)
        self.assertEqual(self.call('PUT', '/api/lessons/' + str(record['id']), role='other', data=self.data()).status_code, 404)

    def test_class_and_subject_validation(self):
        data = self.data(); data['classId'] = 'b'
        self.assertEqual(self.call('POST', data=data).status_code, 403)
        data = self.data(); data['subjectId'] = 'Unauthorized subject'
        self.assertEqual(self.call('POST', data=data).status_code, 403)

    def test_private_student_access_and_verified_views(self):
        record = self.create()
        self.assertEqual(self.call('GET', record['files'][0]['url'], role='outsider').status_code, 404)
        self.assertEqual(self.call('GET', record['files'][0]['url'], role='wrong-campus').status_code, 404)
        response = self.call('GET', record['files'][0]['url'], role='student')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Cache-Control'], 'private, no-store')
        response.close()
        self.assertEqual(self.call('GET').json['data'][0]['views'], 1)

    def test_invalid_signature_is_atomic(self):
        data = self.data(('good.pdf',)); data['files'].append((io.BytesIO(b'not a PDF'), 'bad.pdf'))
        self.assertEqual(self.call('POST', data=data).status_code, 400)
        self.assertEqual(self.call('GET').json['data'], [])
        self.assertEqual(list((Path(self.temp.name) / '.data/lesson_storage').glob('*.pdf')), [])

    def test_no_metadata_only_uploads(self):
        self.assertEqual(self.call('POST', json={'title': 'Fake', 'classId': 'a', 'subjectId': 'Math', 'fileType': 'pdf', 'fileName': 'fake.pdf'}).status_code, 400)

    def test_reject_forged_attachment(self):
        record = self.create(); data = self.data()
        data['keepFiles'] = '["unowned-file"]'
        self.assertEqual(self.call('PUT', '/api/lessons/' + str(record['id']), data=data).status_code, 400)

    def test_filters_return_real_records(self):
        self.create()
        self.assertEqual(len(self.call('GET', '/api/lessons?q=limits&classId=a').json['data']), 1)
        self.assertEqual(self.call('GET', '/api/lessons?q=absent').json['data'], [])

    def test_context_uses_assigned_classes_and_subjects(self):
        result = self.call('GET', '/api/lessons/context').json['data']
        self.assertEqual([c['id'] for c in result['classes']], ['a'])
        self.assertEqual(result['classes'][0]['subjects'], ['Math'])

    def test_same_class_name_does_not_grant_other_department_access(self):
        self.db['classes'].append({'id': 'khmer-a', 'name': 'Grade 10A', 'department': 'Khmer'})
        data = self.data(); data['classId'] = 'khmer-a'
        self.assertEqual(self.call('POST', data=data).status_code, 403)

    def test_profile_campus_restriction_is_enforced(self):
        self.db['teachers'][0]['campus'] = 'Depo'
        self.assertEqual(self.call('POST', data=self.data()).status_code, 403)

    def test_admin_can_upload_image_material_with_actual_payload(self):
        data = self.data(())
        data.update(fileType='image', description='Image resource', files=[(io.BytesIO(b'\x89PNG\r\n\x1a\nimage-payload'), 'lesson.png')])
        result = self.call('POST', role='admin', data=data)
        self.assertEqual(result.status_code, 201, result.json)
        self.assertEqual(result.json['data']['description'], 'Image resource')


if __name__ == '__main__':
    unittest.main()
