"""Real Flask handlers with isolated requests; never modify school records."""
import ast
import copy
from datetime import datetime
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from flask import Flask, jsonify, request
import services_policy as policy
import sidebar_nav_engine as nav

ROOT = Path(__file__).resolve().parents[1]


class TeacherServicesTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__, root_path=str(ROOT), static_folder='.', static_url_path='')
        self.app.testing = True
        self.db = {'serviceRequests': [dict(id='SR-test', studentId='historical-teacher', role='teacher',
                    status='open', category='it', type='support', date='2025-01-01', comments=[])]}
        self.before = copy.deepcopy(self.db)
        def actor():
            role = request.headers.get('Authorization', '').removeprefix('Bearer mock-jwt-token-')
            if not role:
                role = request.cookies.get('test_session')
            if role in ('student', 'teacher', 'admin', 'principal', 'staff', 'parent', 'superadmin'):
                return dict(role=role, id='actor-'+role, name='Test User')
        policy.install(self.app, actor)
        names = {'get_service_requests', 'get_service_request', 'create_service_request',
                 'update_service_request', 'delete_service_request'}
        tree = ast.parse((ROOT/'server.py').read_text(encoding='utf-8-sig'))
        nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        self.assertEqual(len(nodes), 5)
        scope = dict(app=self.app, request=request, jsonify=jsonify, datetime=datetime,
                     DB=self.db, _resolve_lf_user=actor, _persist_service_requests=lambda:None)
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'real-service-handlers','exec'),scope)
        self.client = self.app.test_client()

    def headers(self, role):
        return {'Authorization':'Bearer mock-jwt-token-'+role}

    def page_status(self,path,headers=None):
        with self.client.get(path,headers=headers) as response:
            return response.status_code

    def test_teacher_denied_every_method_without_modifying_history(self):
        for method,path in [('GET','/api/service-requests'),('GET','/api/service-requests/SR-test'),
                            ('POST','/api/service-requests'),('PUT','/api/service-requests/SR-test'),
                            ('DELETE','/api/service-requests/SR-test')]:
            response=self.client.open(path,method=method,headers=self.headers('teacher'),json={'role':'admin'})
            self.assertEqual(response.status_code,403,(method,path))
        self.assertEqual(self.db,self.before)

    def test_teacher_cookie_and_query_spoof_cannot_bypass(self):
        self.client.set_cookie('test_session','teacher')
        response=self.client.get('/api/service-requests?role=admin&portal=student')
        self.assertEqual(response.status_code,403)
        self.assertEqual(self.page_status('/pages/student/student-services.html'),403)
        self.assertEqual(self.page_status('/pages/admin/admin-services.html'),403)
        self.assertEqual(self.page_status('/pages/principal/principal-services.html'),403)

    def test_retired_teacher_page_denied_without_session(self):
        self.assertFalse((ROOT/'pages/teacher/teacher-services.html').exists())
        self.assertEqual(self.page_status('/pages/teacher/teacher-services.html'),403)

    def test_shared_reads_and_historical_teacher_requests_preserved(self):
        for role in ('admin','principal','staff','superadmin'):
            response=self.client.get('/api/service-requests',headers=self.headers(role))
            self.assertEqual(response.status_code,200,role)
            self.assertEqual(response.json['data'][0]['id'],'SR-test')
        self.assertEqual(self.client.get('/api/service-requests').status_code,401)
        self.assertEqual(self.db,self.before)

    def test_student_can_read_service_endpoint_with_existing_session(self):
        self.assertEqual(self.client.get('/api/service-requests',headers=self.headers('student')).status_code,200)

    def test_other_portal_create_and_management_work(self):
        payload=dict(category='it',type='support',title='Printer',description='Test fixture')
        response=self.client.post('/api/service-requests',headers=self.headers('student'),json=payload)
        self.assertEqual(response.status_code,201)
        self.assertEqual(response.json['data']['role'],'student')
        self.assertEqual(response.json['data']['studentId'],'actor-student')
        for role in ('admin','principal','staff','superadmin'):
            result=self.client.put('/api/service-requests/SR-test',headers=self.headers(role),json={'status':'resolved'})
            self.assertEqual(result.status_code,200)
            self.assertEqual(result.json['data']['status'],'resolved')

    def test_lost_found_shell_remains_accessible_to_teacher(self):
        self.assertEqual(self.page_status('/pages/teacher/teacher-lost-found.html',headers=self.headers('teacher')),200)

    def test_published_nav_filters_stale_links_without_mutating_other_portals(self):
        config={'groups':[dict(id='campus',links=[
            dict(id='services',label='Services Hub',href='pages/teacher/teacher-services.html'),
            dict(id='lost-found',label='Lost & Found',href='pages/teacher/teacher-lost-found.html')])], 'brand':'Teacher'}
        data={'portals':dict(teacher=config,student=copy.deepcopy(config),admin=copy.deepcopy(config),principal=copy.deepcopy(config))}
        before=copy.deepcopy(data)
        with patch.object(nav,'get_nav_data',return_value=data):
            result=nav.get_all_published()
            self.assertEqual([x['id'] for x in result['teacher']['groups'][0]['links']],['lost-found'])
            for portal in ('student','admin','principal'):
                self.assertEqual(len(result[portal]['groups'][0]['links']),2)
        self.assertEqual(data,before)

    def test_future_nested_service_links_rejected(self):
        config={'groups':[dict(id='campus',links=[dict(id='menu',label='Menu',children=[
            dict(id='old',label='Old link',href='/pages/student/student-services.html?portal=teacher'),
            dict(id='lost-found',label='Lost & Found',href='pages/teacher/teacher-lost-found.html')])])]}
        filtered=policy.teacher_navigation(config)
        self.assertEqual(len(filtered['groups'][0]['links'][0]['children']),1)
        self.assertEqual(filtered['groups'][0]['links'][0]['children'][0]['id'],'lost-found')

if __name__=='__main__':
    unittest.main()
