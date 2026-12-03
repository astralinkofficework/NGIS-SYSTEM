"""Real Flask/SQLite checks; no production records or network sockets required."""
import importlib.util
import ast
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask, jsonify, request
from student_classes import install, MISSING

ROOT = Path(__file__).resolve().parents[1]


class MainClassTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        spec = importlib.util.spec_from_file_location('isolated_academic', ROOT / 'academic_store.py')
        self.store = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.store)
        self.store.DB_PATH = Path(self.temp.name) / 'academic.sqlite3'
        conn = self.store._conn()
        conn.executescript(self.store.SCHEMA)
        conn.execute("ALTER TABLE enrollments ADD department_id TEXT DEFAULT ''")
        conn.execute("ALTER TABLE enrollments ADD grade TEXT DEFAULT ''")
        conn.execute("INSERT INTO academic_years VALUES ('current','2026-27',1,'now')")
        conn.execute("INSERT INTO academic_years VALUES ('previous','2025-26',0,'now')")
        for cid, dept, grade in [('eng', 'english', '11'), ('chn', 'chinese', '1'), ('khm', 'khmer', '12')]:
            conn.execute("INSERT INTO enrollments VALUES ('SID-private',?,'current','active',?,?)", (cid, dept, grade))
        conn.close()
        self.db = {'students': [dict(id='SID-private', name='Student One', campus='Sensok', **{'class': '11B', 'grade': '11'})],
                   'classes': [dict(id='eng', name='Grade 11B', department_id='english'),
                               dict(id='chn', name='Grade 1A', department_id='chinese'),
                               dict(id='khm', name='Grade 12A', department_id='khmer')],
                   'departments': [dict(id=n.lower(), name=n) for n in ('English', 'Chinese', 'Khmer')]}
        self.actors = {r: dict(id=r, role=r, campus='Sensok') for r in ('admin','principal','teacher','parent','student','staff','superadmin')}
        self.actors['student']['id'] = 'SID-private'
        self.actors['other_student'] = dict(id='SID-other', role='student')
        self.actors['other_admin'] = dict(id='admin-depo', role='admin', campus='Depo')
        self.actors['scoped_admin'] = dict(id='english-admin', role='admin', campus='Sensok', department='English')
        self.app = Flask(__name__)
        self.app.testing = True
        self.service = install(self.app, self.store, lambda: self.db,
                               lambda: self.actors.get(request.headers.get('Authorization')),
                               lambda actor, cid: cid == 'eng', lambda actor, sid: actor['id'] == 'parent')
        @self.app.get('/general')
        def unused():
            return jsonify(data=self.db['students'])
        @self.app.get('/api/general')
        def general():
            return jsonify(data=self.db['students'])
        @self.app.get('/api/english')
        def english():
            return jsonify(data=dict(self.db['students'][0], contextClass={'classId':'eng','label':'English — Grade 11B'}))
        @self.app.get('/api/account')
        def account():
            return jsonify(data=dict(person_id='SID-private', person_type='student', name='Student One', assignment='Legacy class'))
        self.client = self.app.test_client()
        self.url = '/api/students/SID-private/main-class'

    def tearDown(self):
        self.temp.cleanup()

    def get(self, role='admin'):
        return self.client.get(self.url, headers={'Authorization':role})

    def put(self, cid='khm', version=0, role='admin', reason='Approved placement'):
        return self.client.put(self.url, headers={'Authorization':role}, json={'classId':cid,'version':version,'reason':reason})

    def test_missing_never_uses_legacy_or_first_enrollment(self):
        data = self.get().json['data']
        self.assertEqual(data['mainClassLabel'], MISSING)
        self.assertIsNone(data['mainClass'])
        self.assertEqual(len(data['additionalClasses']), 3)

    def test_explicit_main_first_others_secondary(self):
        self.assertEqual(self.put().status_code, 200)
        data = self.get('student').json['data']
        self.assertEqual(data['mainClassLabel'], 'Khmer — Grade 12A')
        self.assertEqual(data['classAssignments'][0]['classId'], 'khm')
        self.assertEqual({x['classId'] for x in data['additionalClasses']}, {'eng','chn'})
        self.assertFalse(data['canChangeMainClass'])

    def test_switch_immediately_updates_all_general_surfaces(self):
        self.put()
        self.put('eng', 1)
        for url in ('/api/general', '/api/account'):
            response = self.client.get(url, headers={'Authorization':'principal'})
            data = response.json['data']
            if isinstance(data, list): data = data[0]
            self.assertEqual(data['mainClassLabel'], 'English — Grade 11B')
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertEqual(self.client.get('/api/account', headers={'Authorization':'admin'}).json['data']['assignment'], 'English — Grade 11B')

    def test_english_context_and_original_enrollments_preserved(self):
        before = self.store.query('SELECT * FROM enrollments ORDER BY class_id')
        self.put()
        data = self.client.get('/api/english', headers={'Authorization':'teacher'}).json['data']
        self.assertEqual(data['contextClass']['label'], 'English — Grade 11B')
        self.assertEqual(data['class'], '11B')
        self.assertEqual(data['mainClassLabel'], 'Khmer — Grade 12A')
        self.assertEqual(before, self.store.query('SELECT * FROM enrollments ORDER BY class_id'))

    def test_non_administrators_cannot_change(self):
        for role in ('principal','teacher','parent','student','staff','other_student'):
            with self.subTest(role=role): self.assertEqual(self.put(role=role).status_code,403)
        self.assertIsNone(self.store.one('SELECT * FROM student_main_classes'))

    def test_authentication_cannot_be_supplied_by_actor_header(self):
        self.assertEqual(self.client.get(self.url).status_code,401)
        self.assertEqual(self.client.put(self.url, headers={'X-Actor':'admin'}, json={'classId':'khm','version':0,'reason':'fake'}).status_code,401)

    def test_campus_and_department_scope_enforced(self):
        self.assertEqual(self.get('other_admin').status_code,403)
        self.assertEqual(self.put(role='other_admin').status_code,403)
        self.assertEqual(self.put(role='scoped_admin').status_code,403)
        self.assertEqual(self.put('eng', role='scoped_admin').status_code,200)

    def test_unknown_inactive_and_historical_classes_rejected(self):
        self.assertEqual(self.put('unknown').status_code,400)
        self.store.execute("UPDATE enrollments SET status='inactive' WHERE class_id='eng'")
        self.assertEqual(self.put('eng').status_code,400)
        self.store.execute("UPDATE enrollments SET academic_year_id='previous' WHERE class_id='chn'")
        self.assertEqual(self.put('chn').status_code,400)

    def test_conflicting_changes_rejected_without_extra_audit(self):
        self.put()
        self.assertEqual(self.put('eng').status_code,409)
        self.assertEqual(self.get().json['data']['mainClass']['classId'],'khm')
        self.assertEqual(len(self.store.query('SELECT * FROM audit_events')),1)

    def test_audit_and_reason(self):
        self.assertEqual(self.put(reason='').status_code,400)
        self.put()
        audit = self.store.one('SELECT * FROM audit_events')
        self.assertEqual(audit['actor_id'],'admin')
        self.assertEqual(audit['reason'],'Approved placement')
        self.assertEqual(json.loads(audit['details_json'])['classId'],'khm')

    def test_clear_does_not_choose_another_class(self):
        self.put()
        self.assertEqual(self.put(None,1).status_code,200)
        self.assertEqual(self.get().json['data']['mainClassLabel'], MISSING)
        self.assertEqual(len(self.get().json['data']['additionalClasses']),3)

    def test_inactive_main_is_missing_not_replaced(self):
        self.put()
        self.store.execute("UPDATE enrollments SET status='inactive' WHERE class_id='khm'")
        self.assertEqual(self.get().json['data']['mainClassLabel'],MISSING)

    def test_year_change_never_inherits_a_previous_main(self):
        self.put()
        self.store.transaction([("UPDATE academic_years SET is_current=0",()),("UPDATE academic_years SET is_current=1 WHERE id='previous'",())])
        self.assertEqual(self.get().json['data']['mainClassLabel'],MISSING)

    def test_batch_self_and_scope(self):
        response = self.client.get('/api/student-classes?ids=self,SID-private,SID-other', headers={'Authorization':'student'})
        self.assertEqual(set(response.json['data']), {'self','SID-private'})
        self.assertEqual(response.json['data']['self']['studentKey'],'SID-private')
        response = self.client.get('/api/student-classes?ids=SID-private', headers={'Authorization':'other_student'})
        self.assertEqual(response.json['data'],{})

    def test_bad_payloads_are_actionable(self):
        for data in ([1], {'classId':['khm'],'reason':'reason','version':0}, {'classId':'khm','reason':{},'version':0}):
            self.assertEqual(self.client.put(self.url,headers={'Authorization':'admin'},json=data).status_code,400)

    def test_additive_migration_backs_up_and_never_guesses(self):
        self.assertEqual(len(list(Path(self.temp.name).glob('pre-main-class-*.sqlite3'))),1)
        self.assertIsNone(self.store.one('SELECT * FROM student_main_classes'))
        self.assertEqual(len(self.store.query('SELECT * FROM enrollments')),3)

    def test_removing_enrollment_preserves_revision_and_clears_main(self):
        self.put()
        self.store.execute("DELETE FROM enrollments WHERE class_id='khm'")
        data = self.get().json['data']
        self.assertEqual(data['mainClassLabel'],MISSING)
        self.assertEqual(data['mainClassVersion'],2)
        self.assertEqual(self.put('eng',1).status_code,409)

    def test_audit_failure_rolls_back_assignment(self):
        self.store.execute("CREATE TRIGGER fail_audit BEFORE INSERT ON audit_events BEGIN SELECT RAISE(ABORT,'test audit failure'); END")
        with self.assertLogs(self.app.logger,level='ERROR'):
            response = self.put()
        self.assertEqual(response.status_code,500)
        self.assertNotIn('test audit failure',response.get_data(as_text=True))
        self.assertIsNone(self.store.one('SELECT * FROM student_main_classes'))

    def test_stale_year_cannot_change_current_assignment(self):
        response = self.client.put(self.url, headers={'Authorization':'admin'}, json={
            'classId':'khm','version':0,'reason':'Placement','academicYearId':'previous'})
        self.assertEqual(response.status_code,409)

    def test_configuration_year_alias_preserves_enrollment_keys(self):
        before = self.store.query('SELECT * FROM enrollments ORDER BY class_id')
        self.store.execute('UPDATE academic_years SET is_current=0')
        self.assertEqual(self.store.sync_current_academic_year('SY-2026','2026–2027'),'current')
        self.assertEqual(self.service.year(),'current')
        self.assertEqual(before,self.store.query('SELECT * FROM enrollments ORDER BY class_id'))
        self.assertEqual(self.service.resolve('SID-private')['mainClassLabel'],MISSING)

    def test_new_configured_year_is_inserted_without_moving_records(self):
        self.put()
        before = self.store.query('SELECT * FROM enrollments ORDER BY class_id')
        self.assertEqual(self.store.sync_current_academic_year('SY-2027','2027-2028'),'ay-2027-28')
        self.assertEqual(self.service.year(),'ay-2027-28')
        self.assertEqual(self.service.resolve('SID-private')['mainClassLabel'],MISSING)
        self.assertEqual(before,self.store.query('SELECT * FROM enrollments ORDER BY class_id'))
        self.assertTrue(list(Path(self.temp.name).glob('pre-academic-year-sync-*')))

    def test_invalid_or_duplicate_year_does_not_clear_current_year(self):
        with self.assertRaises(ValueError): self.store.sync_current_academic_year('invalid','unknown')
        self.assertEqual(self.service.year(),'current')
        self.store.execute("INSERT INTO academic_years VALUES ('duplicate','2026-2027',0,'now')")
        with self.assertRaises(ValueError): self.store.sync_current_academic_year('SY-2026','2026-2027')
        self.assertEqual(self.service.year(),'current')

    def test_main_assignment_survives_reopening_database(self):
        self.put()
        restarted = Flask('restarted')
        service = install(restarted,self.store,lambda:self.db,lambda:None,lambda *args:False,lambda *args:False)
        self.assertEqual(service.resolve('SID-private')['mainClassLabel'],'Khmer — Grade 12A')
        self.assertEqual(len(list(Path(self.temp.name).glob('pre-main-class-*'))),1)

    def install_real_handlers(self):
        """Run actual server handler bodies with isolated stores, not server seed writes."""
        names = {'get_students','get_student','admin_students','handle_student_profile','get_teacher_class_students'}
        tree = ast.parse((ROOT / 'server.py').read_text(encoding='utf-8'))
        module = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names], type_ignores=[])
        def require(roles=None):
            user = self.actors.get(request.headers.get('Authorization'))
            if not user: return None, (jsonify(error={'code':'UNAUTHORIZED'}),401)
            if roles and user['role'] not in roles: return None, (jsonify(error={'code':'FORBIDDEN'}),403)
            return user, None
        namespace = dict(app=self.app, DB=self.db, ACADEMIC=self.store, STUDENT_CLASSES=self.service,
                         request=request, jsonify=jsonify, _academic_require=require,
                         _academic_error=lambda code,message,status=400: (jsonify(error={'code':code,'message':message}),status),
                         _teacher_can_class=lambda user,cid: cid == 'eng', _student=self.service.student,
                         _load_json_file=lambda *args: [], STUDENTS_OVERLAY_FILE=str(Path(self.temp.name)/'students.json'))
        exec(compile(module,'server.py','exec'),namespace)

    def test_real_general_routes_use_same_assignment(self):
        self.install_real_handlers()
        self.put()
        for path in ('/api/students','/api/students/SID-private','/api/admin/students','/api/student/profile?student_id=SID-private'):
            with self.subTest(path=path):
                response = self.client.get(path, headers={'Authorization':'admin'})
                self.assertEqual(response.status_code,200,response.json)
                data = response.json.get('data',response.json.get('student'))
                if isinstance(data,list): data = data[0]
                self.assertEqual(data['mainClassLabel'],'Khmer — Grade 12A')
        self.assertEqual(self.client.get('/api/students').status_code,401)
        self.assertEqual(self.client.get('/api/students/SID-private',headers={'Authorization':'other_student'}).status_code,403)

    def test_real_class_roster_uses_actual_english_class(self):
        self.install_real_handlers()
        self.put()
        response = self.client.get('/api/teacher/classes/eng/students',headers={'Authorization':'teacher'})
        self.assertEqual(response.status_code,200,response.json)
        student = response.json['data'][0]
        self.assertEqual(student['class'],'11B')
        self.assertEqual(student['contextClass']['classId'],'eng')
        self.assertEqual(student['mainClassLabel'],'Khmer — Grade 12A')
        self.assertEqual(self.db['students'][0]['class'],'11B')
        self.assertEqual(self.client.get('/api/teacher/classes/khm/students',headers={'Authorization':'teacher'}).status_code,403)

    def test_real_global_search_uses_main_and_name_only(self):
        import search_engine_api
        self.db['students'][0]['email'] = 'student@example.test'
        identity = {'accounts':[dict(id=role,username=role,email=role+'@test',status='active') for role in ('teacher','principal','admin')]}
        permissions = SimpleNamespace(_identity_store=lambda: identity,_store=lambda:{},
            _resolve_access=lambda account,overrides: {'role':account['username'],'portals':{account['username']:'allow'},'pages':[]},PORTAL_BY_CORE_ROLE={})
        module = SimpleNamespace(app=self.app,DB=self.db,
            _academic_user=lambda: dict(self.actors[request.headers['Authorization']],email=request.headers['Authorization']+'@test'))
        self.put()
        with patch.dict('sys.modules',{'roles_permissions_api':permissions}):
            for role in ('teacher','principal','admin'):
                with self.subTest(role=role), self.app.test_request_context('/api/search?q=Student%20One&category=students',headers={'Authorization':role}):
                    data,status = search_engine_api.execute_search(request,module)
                    self.assertEqual(status,200)
                    result = data['top_results'][0]
                    self.assertIn('Main Class: Khmer — Grade 12A',result['meta'])
                    self.assertNotIn('SID-private',result['meta'])
            with self.app.test_request_context('/api/search?q=SID-private&category=students',headers={'Authorization':'admin'}):
                data,status = search_engine_api.execute_search(request,module)
                self.assertEqual(data['top_results'],[])


if __name__ == '__main__':
    unittest.main()
