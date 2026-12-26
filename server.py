


import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend'))
import json
import re
import time
import urllib.parse
import sqlite3

import uuid

import base64

from datetime import datetime

from flask import Flask, request, jsonify, send_from_directory, abort, redirect

from flask_cors import CORS

import academic_store as ACADEMIC

# Import timetable API blueprint
from timetable_api import timetable_bp
from school_configuration_api import school_config_bp
from admin_operations_api import admin_operations_bp
from dashboard_cms_api import cms_bp
from sidebar_nav_api import nav_bp
import exam_management_api
from exam_management_api import exam_bp, init_exam_schema
from notebook_api import notebook_bp, init_notebook_schema
from bulk_reports_api import bulk_reports_bp
from incident_reports_api import incident_bp, init_incident_schema

app = Flask(__name__, static_folder='.', static_url_path='')

from services_policy import install as _install_services_policy
_install_services_policy(app, lambda: _academic_user())


@app.before_request
def _block_protected_static_files():
    req_path = urllib.parse.unquote(request.path or '').replace('\\', '/').lower()
    if '/assets/uploads/transcripts' in req_path or req_path.startswith('/data/transcripts.json') or req_path.startswith('/data/lost_found.json') or req_path.startswith('/data/account_overrides.json') or '/.data/' in req_path or req_path.startswith('/.data') or '/backend/' in req_path or req_path.startswith('/backend') or '/notebook_storage' in req_path or '/incident_storage' in req_path:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Direct access to protected academic report, incident attachment, or private notebook files is prohibited. Use authenticated document endpoints.'}}), 403


import threading
_IDEMPOTENCY_LOCK = threading.Lock()
_IDEMPOTENCY_CACHE = {}  # (method, path, key) -> {'ts': float, 'status': int, 'body': bytes, 'ctype': str}
_IDEMPOTENCY_INFLIGHT = set()


@app.before_request
def _idempotency_guard():
    if request.method != 'POST':
        return None
    idem_key = (request.headers.get('X-Idempotency-Key') or '').strip()
    if not idem_key:
        return None
    cache_key = (request.method, request.path, idem_key)
    now = time.time()
    with _IDEMPOTENCY_LOCK:
        stale = [k for k, v in _IDEMPOTENCY_CACHE.items() if now - v['ts'] > 30.0]
        for k in stale:
            _IDEMPOTENCY_CACHE.pop(k, None)
        if cache_key in _IDEMPOTENCY_CACHE:
            hit = _IDEMPOTENCY_CACHE[cache_key]
            return app.response_class(hit['body'], status=hit['status'], content_type=hit['ctype'])
        if cache_key in _IDEMPOTENCY_INFLIGHT:
            return jsonify({'error': {'code': 'DUPLICATE_REQUEST', 'message': 'This request is already being processed.'}}), 409
        _IDEMPOTENCY_INFLIGHT.add(cache_key)
    request._ngis_idem_key = cache_key
    return None


@app.after_request
def _idempotency_store(response):
    cache_key = getattr(request, '_ngis_idem_key', None)
    if cache_key is not None:
        with _IDEMPOTENCY_LOCK:
            _IDEMPOTENCY_INFLIGHT.discard(cache_key)
            if response.status_code < 500:
                if len(_IDEMPOTENCY_CACHE) >= 256:
                    oldest = min(_IDEMPOTENCY_CACHE.items(), key=lambda kv: kv[1]['ts'])[0]
                    _IDEMPOTENCY_CACHE.pop(oldest, None)
                _IDEMPOTENCY_CACHE[cache_key] = {
                    'ts': time.time(),
                    'status': response.status_code,
                    'body': response.get_data(),
                    'ctype': response.content_type or 'application/json',
                }
    return response
# Icon / asset updates must reach the browser immediately during development:
# never let the dev server hand out long-lived static caches.
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
CORS(app)

# Register blueprints
app.register_blueprint(timetable_bp)
app.register_blueprint(school_config_bp)
app.register_blueprint(admin_operations_bp)
app.register_blueprint(cms_bp)
app.register_blueprint(nav_bp)
app.register_blueprint(exam_bp)
app.register_blueprint(notebook_bp)
app.register_blueprint(bulk_reports_bp)
app.register_blueprint(incident_bp)
init_exam_schema()
init_notebook_schema()
init_incident_schema()

# Security & Access Control Center: /api/security blueprint + app-wide hooks
# (rate limiting, IP-restriction enforcement, restriction expiry sweep,
#  401/403 failure instrumentation). See security_api.py.
try:
    import security_api
    security_api.install(app)
except Exception as _sec_exc:
    print(f'security center unavailable: {_sec_exc}')



PORT = int(os.environ.get('PORT', 3000))

ROOT = os.path.dirname(os.path.abspath(__file__))

# ── Performance & Observability Switches (Rules 11, 22, 23, 29) ──
ENABLE_CACHE = os.environ.get('ENABLE_CACHE', 'true').lower() == 'true'
ENABLE_REQUEST_TRACING = os.environ.get('ENABLE_REQUEST_TRACING', 'true').lower() == 'true'
ENABLE_STATELESS_SESSIONS = os.environ.get('ENABLE_STATELESS_SESSIONS', 'true').lower() == 'true'

@app.before_request
def record_start_time():
    request._start_time = time.perf_counter()


@app.before_request
def enforce_page_access():
    """Server-side direct-URL gate for User Access & Visibility Control.

    Hiding a sidebar link is never the security boundary: every HTML page
    request is checked against the same resolver that produces the sidebar
    filter. Anonymous demo browsing is intentionally unaffected; an explicit
    identity (X-Actor header or ngis_actor cookie) activates enforcement.
    """
    path = (request.path or '').lower()
    if '/pages/' not in path or not path.endswith('.html'):
        return None
    if path.endswith(('access-denied.html', '404.html', 'onboarding.html', 'index.html')):
        return None
    # The browser writes ngis_actor with encodeURIComponent(); Werkzeug leaves
    # cookie values URL-encoded, so decode before resolving the account.
    actor = (request.headers.get('X-Actor')
             or urllib.parse.unquote(request.cookies.get('ngis_actor') or '')
             or '').strip().lower()
    if not actor:
        return None
    try:
        import roles_permissions_api as rp
        idstore = rp._identity_store()
        account = rp._account_by_username(actor, idstore)
        if not account:
            return None
        store = rp._store()
        doc = rp._resolve_access(account, (store.get('user_overrides') or {}).get(actor, {}))
        filename = path.rsplit('/', 1)[-1]
        portal_dir = path.split('/pages/', 1)[-1].split('/')[0] if '/pages/' in path else ''
        candidates = [p for p in doc['pages'] if p['file'].lower() == filename]
        # Nav ids and sometimes filenames repeat between portals; resolve the
        # page that belongs to the directory actually being requested.
        page = next((p for p in candidates if p['portal'] == portal_dir), None)
        if page is None and portal_dir == 'shared' and candidates:
            # A shared page is a role-agnostic shell registered by many
            # portals. Judge it by the viewer's OWN portal rule so an explicit
            # page deny still binds — never by an arbitrary portal that merely
            # happens to register the same filename first.
            home = rp.PORTAL_BY_CORE_ROLE.get(doc.get('role', ''), '')
            page = next((p for p in candidates if p['portal'] == home), None)
        if page is None and candidates:
            page = candidates[0]
        if page and not page['allowed']:
            # A page under /pages/shared/ is a role-agnostic shell. A portal that
            # merely registers the same filename in its nav (the student portal
            # owns departments.html) must not deny the shared page for other
            # roles. An explicit page-level deny still blocks it.
            if not (portal_dir == 'shared' and page['source'] == 'portal_denied'):
                attempted = request.full_path.rstrip('?')
                return redirect('/pages/shared/access-denied.html?attempted=' +
                                urllib.parse.quote(attempted, safe='') +
                                '&reason=access_denied', code=302)
    except Exception:
        return None
    return None

# ── Security & Performance headers ─────────────────────────────
@app.after_request
def add_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'

    # Static asset caching vs dynamic code/API no-cache
    path = request.path.lower()
    if path == '/api/student/profile/activity-logs' or path.startswith('/api/account/'):
        response.headers['Cache-Control'] = 'private, no-store, max-age=0'
        response.headers['Pragma'] = 'no-cache'
    elif any(path.endswith(ext) for ext in ('.png', '.jpg', '.jpeg', '.svg', '.woff', '.woff2', '.ico')):
        response.headers['Cache-Control'] = 'public, max-age=86400'
    else:
        response.headers['Cache-Control'] = 'no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'

    # OpenTelemetry-style request duration header (Rule 23)
    if ENABLE_REQUEST_TRACING and hasattr(request, '_start_time'):
        elapsed_ms = round((time.perf_counter() - request._start_time) * 1000, 2)
        response.headers['X-Response-Time-Ms'] = str(elapsed_ms)

    return response



# ── In-memory data store (replaces DB until backend is wired) ──

DB = {

    # Undo-safe pending grade operations (Telegram-style Undo window).
    'pending_grade_ops': [],

    # ── News ──

    'news': [

        {

            'id': 1, 'title': 'School Sports Day 2026 — All Teams Ready',

            'message': 'Annual sports day is confirmed for July 20. All students must register by July 15.',

            'image': None, 'audience': 'all', 'priority': 'normal',

            'date': '2026-07-04', 'category': 'events', 'pinned': False, 'views': 142, 'published': True

        },

        {

            'id': 2, 'title': 'Mid-Term Exam Schedule Released',

            'message': 'The official mid-term examination timetable for Semester 2, AY 2025-26 has been published.',

            'image': None, 'audience': 'all', 'priority': 'urgent',

            'date': '2026-07-03', 'category': 'exams', 'pinned': True, 'views': 389, 'published': True

        },

        {

            'id': 3, 'title': 'New Library Resources Available',

            'message': 'The digital library has been updated with 200+ new reference materials across all subjects.',

            'image': None, 'audience': 'students', 'priority': 'normal',

            'date': '2026-07-02', 'category': 'academic', 'pinned': False, 'views': 97, 'published': True

        },

        {

            'id': 4, 'title': 'Parent-Teacher Meeting — July 12',

            'message': 'All parents are invited to attend the progress review meeting. Booking required.',

            'image': None, 'audience': 'parents', 'priority': 'normal',

            'date': '2026-07-01', 'category': 'events', 'pinned': False, 'views': 201, 'published': True

        },

        {

            'id': 5, 'title': 'School Closed — National Holiday July 25',

            'message': 'The school will be closed on July 25, 2026 in observance of the national holiday.',

            'image': None, 'audience': 'all', 'priority': 'urgent',

            'date': '2026-06-30', 'category': 'urgent', 'pinned': True, 'views': 512, 'published': True

        },

    ],



    # ── Notifications ──

    'notifications': [

        {'id': 1, 'userId': '2026-STD-0142', 'type': 'assignment', 'title': 'New Assignment: Mathematics Ch.8', 'message': 'Mr. Sophea posted a new assignment due July 10.', 'read': False, 'date': '2026-07-06'},

        {'id': 2, 'userId': '2026-STD-0142', 'type': 'exam',       'title': 'Exam Tomorrow: Physics Mid-Term', 'message': 'Your Physics mid-term exam is scheduled for tomorrow at 8:00 AM.', 'read': False, 'date': '2026-07-05'},

        {'id': 3, 'userId': '2026-STD-0142', 'type': 'grade',      'title': 'Grade Released: Chemistry Practical', 'message': 'Your Chemistry practical assessment result is now available. Score: 88%.', 'read': False, 'date': '2026-07-04'},

        {'id': 4, 'userId': '2026-STD-0142', 'type': 'general',    'title': 'Academic Achievement: Top 5% GPA', 'message': 'Congratulations! You have achieved top 5% GPA in Grade 10 for Semester 1.', 'read': True,  'date': '2026-07-03'},

        {'id': 5, 'userId': '2026-STD-0142', 'type': 'club',       'title': 'Robotics Club: Meeting Tomorrow 3PM', 'message': 'Reminder: Robotics Club weekly session is tomorrow after school.', 'read': True,  'date': '2026-07-02'},

    ],



    # ── Students ──

    'students': [

        # Grade 10A (Homeroom & Adv Math)

        {'id': '2026-STD-0142', 'name': 'Nrinphouneta Hok', 'gender': 'M', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.87, 'status': 'active', 'parentEmail': 'parent@ngis.edu.kh', 'parentName': 'Chan Dara Vuth', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0144', 'name': 'Sophea Chan',      'gender': 'F', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.55, 'status': 'active', 'parentEmail': 's.chan.parent@ngis.edu.kh', 'parentName': 'Sophea Sok', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0145', 'name': 'Virak Heng',        'gender': 'M', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.65, 'status': 'active', 'parentEmail': 'v.heng@example.com', 'parentName': 'Heng Piseth', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0148', 'name': 'Kosal Rith Mony',  'gender': 'M', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.72, 'status': 'active', 'parentEmail': 'parent@ngis.edu.kh', 'parentName': 'Chan Dara Vuth', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0151', 'name': 'Sreylin Vuth',     'gender': 'F', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.92, 'status': 'active', 'parentEmail': 's.vuth@example.com', 'parentName': 'Vuth Samnang', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0155', 'name': 'Heng Piseth',       'gender': 'M', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.45, 'status': 'active', 'parentEmail': 'h.piseth@example.com', 'parentName': 'Piseth Chea', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0160', 'name': 'Emily Jenkins',     'gender': 'F', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.98, 'status': 'active', 'parentEmail': 'teacher@ngis.edu.kh', 'parentName': 'Dr. Sarah Jenkins', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0162', 'name': 'Kevin Jenkins',     'gender': 'M', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.78, 'status': 'active', 'parentEmail': 'teacher@ngis.edu.kh', 'parentName': 'Dr. Sarah Jenkins', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0168', 'name': 'Linda Chea',        'gender': 'F', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.84, 'status': 'active', 'parentEmail': 'l.chea@example.com', 'parentName': 'Chea Vatanak', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0171', 'name': 'Vicheka Meas',      'gender': 'M', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.68, 'status': 'active', 'parentEmail': 'v.meas@example.com', 'parentName': 'Meas Sarin', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0174', 'name': 'Dara Panha',        'gender': 'M', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.35, 'status': 'active', 'parentEmail': 'd.panha@example.com', 'parentName': 'Panha Sovann', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0177', 'name': 'Bormey Sen',        'gender': 'F', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.89, 'status': 'active', 'parentEmail': 'b.sen@example.com', 'parentName': 'Sen Rithy', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0182', 'name': 'Kimleng Seng',      'gender': 'M', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.62, 'status': 'active', 'parentEmail': 'k.seng@example.com', 'parentName': 'Seng Dara', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0185', 'name': 'Nathalie Pich',     'gender': 'F', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.91, 'status': 'active', 'parentEmail': 'n.pich@example.com', 'parentName': 'Pich Moly', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0189', 'name': 'Rithy Kong',        'gender': 'M', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.52, 'status': 'active', 'parentEmail': 'r.kong@example.com', 'parentName': 'Kong Bunthoeun', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0193', 'name': 'Thida Bun',         'gender': 'F', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.86, 'status': 'active', 'parentEmail': 't.bun@example.com', 'parentName': 'Bun Phearith', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0199', 'name': 'Sarath Om',         'gender': 'M', 'grade': 'Grade 10', 'class': '10A', 'gpa': 3.70, 'status': 'active', 'parentEmail': 's.om@example.com', 'parentName': 'Om Vanny', 'advisor': 'Dr. Sarah Jenkins'},



        # Grade 11B (Physics CP)

        {'id': '2026-STD-0143', 'name': 'Kosal Rith Mony',  'gender': 'M', 'grade': 'Grade 11', 'class': '11B', 'gpa': 3.72, 'status': 'active', 'parentEmail': 'parent@ngis.edu.kh', 'parentName': 'Chan Dara Vuth', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0146', 'name': 'Sreymom Vuth',     'gender': 'F', 'grade': 'Grade 11', 'class': '11B', 'gpa': 3.82, 'status': 'active', 'parentEmail': 's.vuth@example.com', 'parentName': 'Vuth Samnang', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0152', 'name': 'Chenda Sam',       'gender': 'F', 'grade': 'Grade 11', 'class': '11B', 'gpa': 3.65, 'status': 'active', 'parentEmail': 'c.sam@example.com', 'parentName': 'Sam Bopha', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0158', 'name': 'Sovannary Keo',    'gender': 'F', 'grade': 'Grade 11', 'class': '11B', 'gpa': 3.88, 'status': 'active', 'parentEmail': 's.keo@example.com', 'parentName': 'Keo Pheakdey', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0164', 'name': 'Bopha Devi',        'gender': 'F', 'grade': 'Grade 11', 'class': '11B', 'gpa': 3.95, 'status': 'active', 'parentEmail': 'b.devi@example.com', 'parentName': 'Devi Rath', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0170', 'name': 'Rathana Sok',      'gender': 'M', 'grade': 'Grade 11', 'class': '11B', 'gpa': 3.58, 'status': 'active', 'parentEmail': 'r.sok@example.com', 'parentName': 'Sok Chanthou', 'advisor': 'Dr. Sarah Jenkins'},



        # Grade 11C (AP Calculus BC)

        {'id': '2026-STD-0147', 'name': 'Kimheak Chheng',   'gender': 'M', 'grade': 'Grade 11', 'class': '11C', 'gpa': 3.88, 'status': 'active', 'parentEmail': 'k.chheng@example.com', 'parentName': 'Chheng Kim', 'advisor': 'Muthukumaran Pakkirisamy'},

        {'id': '2026-STD-0149', 'name': 'Prak Piseth',       'gender': 'M', 'grade': 'Grade 11', 'class': '11C', 'gpa': 3.42, 'status': 'active', 'parentEmail': 'p.piseth@example.com', 'parentName': 'Piseth Chea', 'advisor': 'Muthukumaran Pakkirisamy'},

        {'id': '2026-STD-0153', 'name': 'Maly Ros',          'gender': 'F', 'grade': 'Grade 11', 'class': '11C', 'gpa': 3.79, 'status': 'active', 'parentEmail': 'm.ros@example.com', 'parentName': 'Ros Saroeun', 'advisor': 'Dr. Sarah Jenkins'},

        {'id': '2026-STD-0159', 'name': 'Chantrea Seng',    'gender': 'F', 'grade': 'Grade 11', 'class': '11C', 'gpa': 3.91, 'status': 'active', 'parentEmail': 'c.seng@example.com', 'parentName': 'Seng Visal', 'advisor': 'Dr. Sarah Jenkins'},

    ],



    # ── Clubs ──

    'clubs': [

        {'id': 1, 'name': 'Robotics Club',      'description': 'Build and program robots for competitions.', 'supervisor': 'Mr. Ratanak Som',  'members': 24, 'schedule': 'Every Thursday 3-5 PM', 'capacity': 30, 'icon': 'precision_manufacturing'},

        {'id': 2, 'name': 'Debate Society',     'description': 'Develop critical thinking and public speaking.', 'supervisor': 'Ms. Nary Chan',   'members': 18, 'schedule': 'Every Tuesday 3-4:30 PM', 'capacity': 25, 'icon': 'record_voice_over'},

        {'id': 3, 'name': 'Photography Club',   'description': 'Learn photography and visual storytelling.', 'supervisor': 'Mr. Dara Vin',    'members': 15, 'schedule': 'Every Friday 3-5 PM', 'capacity': 20, 'icon': 'camera_alt'},

        {'id': 4, 'name': 'Math Olympiad',      'description': 'Prepare for national mathematics competitions.', 'supervisor': 'Mr. Chea Sophea', 'members': 12, 'schedule': 'Every Wednesday 3-4 PM', 'capacity': 15, 'icon': 'calculate'},

        {'id': 5, 'name': 'Green Earth Club',   'description': 'Environmental awareness and sustainability.', 'supervisor': 'Ms. Bopha Keo',   'members': 30, 'schedule': 'Every Monday 3-4 PM',  'capacity': 35, 'icon': 'eco'},

        {'id': 6, 'name': 'Drama & Arts Club',  'description': 'Perform, create, and express through art.', 'supervisor': 'Ms. Sreymom Lim',  'members': 22, 'schedule': 'Every Friday 2-4 PM',  'capacity': 30, 'icon': 'theater_comedy'},

    ],



    # ── Competitions ──

    'competitions': [

        {'id': 1, 'name': 'National Math Olympiad 2026',       'type': 'academic', 'deadline': '2026-07-20', 'date': '2026-08-10', 'eligibility': 'Grade 10-12', 'teamSize': 1, 'status': 'open',   'registered': False},

        {'id': 2, 'name': 'ASEAN Robotics Championship',       'type': 'stem',     'deadline': '2026-07-15', 'date': '2026-08-25', 'eligibility': 'Grade 9-12',  'teamSize': 3, 'status': 'open',   'registered': True},

        {'id': 3, 'name': 'Inter-School Debate Tournament',    'type': 'academic', 'deadline': '2026-07-10', 'date': '2026-07-28', 'eligibility': 'Grade 10-12', 'teamSize': 2, 'status': 'closed', 'registered': False},

        {'id': 4, 'name': 'Photography Exhibition 2026',       'type': 'arts',     'deadline': '2026-07-25', 'date': '2026-08-15', 'eligibility': 'All Grades',  'teamSize': 1, 'status': 'open',   'registered': False},

        {'id': 5, 'name': 'National Science Fair',             'type': 'stem',     'deadline': '2026-08-01', 'date': '2026-08-30', 'eligibility': 'Grade 9-12',  'teamSize': 4, 'status': 'open',   'registered': False},

    ],





    # ── Feedback ──

    'feedback': [],



    # ── Service Requests ──

    'serviceRequests': [

        {'id': 'SR-1001', 'studentId': '2026-STD-0142', 'studentName': 'Nrinphouneta Hok', 'category': 'document', 'type': 'certificate', 'title': 'Academic Merit Certificate', 'description': 'Requesting certificate for Semester 1.', 'status': 'completed', 'priority': 'normal', 'campus': 'Sensok', 'assignee': 'Admin Office', 'date': '2026-06-28', 'updatedAt': '2026-06-30', 'comments': [{'by': 'Admin', 'text': 'Approved and generated.', 'date': '2026-06-30'}]},

        {'id': 'SR-1002', 'studentId': '2026-STD-0142', 'studentName': 'Nrinphouneta Hok', 'category': 'academic', 'type': 'class_change', 'title': 'Math Advanced Placement', 'description': 'Request to move to Math AP class for S2.', 'status': 'in_progress', 'priority': 'high', 'campus': 'Sensok', 'assignee': 'Mr. Chea Sophea', 'date': '2026-07-05', 'updatedAt': '2026-07-05', 'comments': []},

        {'id': 'SR-1003', 'studentId': '2026-STD-0143', 'studentName': 'Kosal Rith Mony', 'category': 'administration', 'type': 'status_change', 'title': 'Address Update', 'description': 'Change of residential address.', 'status': 'pending', 'priority': 'normal', 'campus': 'Sensok', 'assignee': '', 'date': '2026-07-06', 'updatedAt': '2026-07-06', 'comments': []},

        {'id': 'SR-1004', 'studentId': '2026-STD-0144', 'studentName': 'Sophea Chan', 'category': 'support', 'type': 'counselor', 'title': 'Counselor Appointment', 'description': 'Need guidance on subject selection.', 'status': 'open', 'priority': 'normal', 'campus': 'TK', 'assignee': '', 'date': '2026-07-06', 'updatedAt': '2026-07-06', 'comments': []},

        {'id': 'SR-1005', 'studentId': '2026-STD-0142', 'studentName': 'Nrinphouneta Hok', 'category': 'document', 'type': 'transcript', 'title': 'Official Transcript', 'description': 'Need transcript for university application.', 'status': 'open', 'priority': 'urgent', 'campus': 'Sensok', 'assignee': '', 'date': '2026-07-07', 'updatedAt': '2026-07-07', 'comments': []},

    ],



    # ── Team Projects ──

    'projects': [

        {

            'id': 1, 'title': 'Physics Group Lab Report — Wave Interference',

            'subject': 'Physics', 'teacher': 'Mr. Dara Vin', 'deadline': '2026-07-14',

            'members': ['Nrinphouneta Hok', 'Kosal Mony', 'Sophea Chan', 'Virak Heng'],

            'tasks': [

                {'id': 't1', 'title': 'Set up experiment apparatus', 'status': 'done',        'assignee': 'Kosal Mony'},

                {'id': 't2', 'title': 'Record wave frequency data',  'status': 'in-progress', 'assignee': 'Nrinphouneta Hok'},

                {'id': 't3', 'title': 'Analyze results',             'status': 'todo',        'assignee': 'Sophea Chan'},

                {'id': 't4', 'title': 'Write final report',          'status': 'todo',        'assignee': 'Virak Heng'},

            ]

        }

    ],



    # ── Teachers ──

    'teachers': [

        {

            'id': 'TCH-2024-042',

            'name': 'Dr. Sarah Jenkins',

            'email': 'teacher@ngis.edu.kh',

            'phone': '+855 12 888 999',

            'department': 'Mathematics',

            'subjects': ['Advanced Mathematics', 'Calculus I', 'AP Biology', 'Pre-AP Chemistry'],

            'classes': ['10A', '11B', '11C'],

            'homeroom': '10A',

            'status': 'active',

            'avatar': 'https://images.pexels.com/photos/1181686/pexels-photo-1181686.jpeg?auto=compress&cs=tinysrgb&w=80'

        },

        {

            'id': 'TCH-2024-015',

            'name': 'Dr. Pov Sophea',

            'email': 'p.sophea@ngis.edu.kh',

            'phone': '+855 12 777 666',

            'department': 'Science',

            'subjects': ['Physics & Lab'],

            'classes': ['10A', '10B'],

            'homeroom': '10B',

            'status': 'active',

            'avatar': 'https://images.pexels.com/photos/3769021/pexels-photo-3769021.jpeg?auto=compress&cs=tinysrgb&w=80'

        },

        {

            'id': 'TCH-2024-023',

            'name': 'Ms. Rin Lina',

            'email': 'r.lina@ngis.edu.kh',

            'phone': '+855 11 555 444',

            'department': 'English',

            'subjects': ['English Literature'],

            'classes': ['9A', '10A'],

            'homeroom': '9A',

            'status': 'active',

            'avatar': 'https://images.pexels.com/photos/1181685/pexels-photo-1181685.jpeg?auto=compress&cs=tinysrgb&w=80'

        }

    ],



    # ── Parents ──

    'parents': [

        {

            'id': 'PAR-2024-118',

            'name': 'Chan Dara Vuth',

            'email': 'parent@ngis.edu.kh',

            'phone': '+855 12 345 678',

            'address': 'Sensok, Phnom Penh',

            'children': ['2026-STD-0142', '2026-STD-0143'],

            'status': 'active'

        }

    ],



    # ── Staff ──

    'staff': [

        {

            'id': 'STF-2024-019',

            'name': 'Ms. Sreymom Lim',

            'email': 'staff@ngis.edu.kh',

            'phone': '+855 12 444 333',

            'department': 'Campus Operations',

            'role': 'Operations Coordinator',

            'campus': 'Sensok',

            'status': 'active',

            'avatar': 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=80&fit=crop&crop=face'

        }

    ],



    # ── Principals ──

    'principals': [

        {

            'id': 'PRN-2024-002',

            'name': 'Dr. Ly Bunheng',

            'email': 'principal@ngis.edu.kh',

            'phone': '+855 12 999 111',

            'role': 'Campus Principal',

            'campus': 'Sensok & TK',

            'status': 'active',

            'avatar': 'https://images.unsplash.com/photo-1560250097-0b93528c311a?w=80&fit=crop&crop=face'

        }

    ],



    # ── Classes ──

    'classes': [

        # English Department
        {'id': 'cls-10a', 'name': 'Grade 10A', 'grade': '10', 'section': '10A', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Dr. Sarah Jenkins', 'room': 'Room 302', 'studentCount': 32, 'campus': 'Sensok'},
        {'id': 'cls-10b', 'name': 'Grade 10B', 'grade': '10', 'section': '10B', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Dr. Pov Sophea', 'room': 'Room 304', 'studentCount': 30, 'campus': 'Sensok'},
        {'id': 'cls-11a', 'name': 'Grade 11A', 'grade': '11', 'section': '11A', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Ms. Rin Lina', 'room': 'Room 201', 'studentCount': 28, 'campus': 'TK'},
        {'id': 'cls-11b', 'name': 'Grade 11B', 'grade': '11', 'section': '11B', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Dr. Sarah Jenkins', 'room': 'Room 203', 'studentCount': 31, 'campus': 'Sensok'},
        {'id': 'cls-11c', 'name': 'Grade 11C', 'grade': '11', 'section': '11C', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Muthukumaran Pakkirisamy', 'room': 'Room 407 (11C)', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-eng-12a', 'name': 'Grade 12A', 'grade': '12', 'section': '12A', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Ms. Rin Lina', 'room': 'Room E-301', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-eng-12b', 'name': 'Grade 12B', 'grade': '12', 'section': '12B', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Dr. Sarah Jenkins', 'room': 'Room E-302', 'studentCount': 27, 'campus': 'Sensok'},
        {'id': 'cls-eng-9a', 'name': 'Grade 9A', 'grade': '9', 'section': '9A', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Ms. Rin Lina', 'room': 'Room E-091', 'studentCount': 30, 'campus': 'Sensok'},
        {'id': 'cls-eng-9b', 'name': 'Grade 9B', 'grade': '9', 'section': '9B', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Dr. Pov Sophea', 'room': 'Room E-092', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-eng-9c', 'name': 'Grade 9C', 'grade': '9', 'section': '9C', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Ms. Rin Lina', 'room': 'Room E-093', 'studentCount': 29, 'campus': 'Sensok'},
        {'id': 'cls-eng-8a', 'name': 'Grade 8A', 'grade': '8', 'section': '8A', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Dr. Sarah Jenkins', 'room': 'Room E-081', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-eng-8b', 'name': 'Grade 8B', 'grade': '8', 'section': '8B', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Dr. Pov Sophea', 'room': 'Room E-082', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-eng-7a', 'name': 'Grade 7A', 'grade': '7', 'section': '7A', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Ms. Rin Lina', 'room': 'Room E-071', 'studentCount': 27, 'campus': 'Sensok'},
        {'id': 'cls-eng-7b', 'name': 'Grade 7B', 'grade': '7', 'section': '7B', 'department_id': 'dept-eng', 'department': 'English Department', 'homeroomTeacher': 'Dr. Sarah Jenkins', 'room': 'Room E-072', 'studentCount': 26, 'campus': 'Sensok'},

        # Khmer Studies Department
        {'id': 'cls-khm-12a', 'name': 'Grade 12A', 'grade': '12', 'section': '12A', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-301', 'studentCount': 30, 'campus': 'Sensok'},
        {'id': 'cls-khm-12b', 'name': 'Grade 12B', 'grade': '12', 'section': '12B', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-302', 'studentCount': 29, 'campus': 'Sensok'},
        {'id': 'cls-khm-11a', 'name': 'Grade 11A', 'grade': '11', 'section': '11A', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-201', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-khm-11b', 'name': 'Grade 11B', 'grade': '11', 'section': '11B', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-202', 'studentCount': 27, 'campus': 'Sensok'},
        {'id': 'cls-khm-10a', 'name': 'Grade 10A', 'grade': '10', 'section': '10A', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-101', 'studentCount': 30, 'campus': 'Sensok'},
        {'id': 'cls-khm-10b', 'name': 'Grade 10B', 'grade': '10', 'section': '10B', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-102', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-khm-9a', 'name': 'Grade 9A', 'grade': '9', 'section': '9A', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-091', 'studentCount': 31, 'campus': 'Sensok'},
        {'id': 'cls-khm-9b', 'name': 'Grade 9B', 'grade': '9', 'section': '9B', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-092', 'studentCount': 29, 'campus': 'Sensok'},
        {'id': 'cls-khm-8a', 'name': 'Grade 8A', 'grade': '8', 'section': '8A', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-081', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-khm-8b', 'name': 'Grade 8B', 'grade': '8', 'section': '8B', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-082', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-khm-7a', 'name': 'Grade 7A', 'grade': '7', 'section': '7A', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-071', 'studentCount': 26, 'campus': 'Sensok'},
        {'id': 'cls-khm-7b', 'name': 'Grade 7B', 'grade': '7', 'section': '7B', 'department_id': 'dept-khm', 'department': 'Khmer Studies Department', 'homeroomTeacher': 'Mr. Chhem Sokha', 'room': 'Room K-072', 'studentCount': 27, 'campus': 'Sensok'},

        # Chinese Language Department
        {'id': 'cls-chn-12a', 'name': 'Grade 12A', 'grade': '12', 'section': '12A', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-301', 'studentCount': 24, 'campus': 'Sensok'},
        {'id': 'cls-chn-11a', 'name': 'Grade 11A', 'grade': '11', 'section': '11A', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-201', 'studentCount': 26, 'campus': 'Sensok'},
        {'id': 'cls-chn-11b', 'name': 'Grade 11B', 'grade': '11', 'section': '11B', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-202', 'studentCount': 25, 'campus': 'Sensok'},
        {'id': 'cls-chn-10a', 'name': 'Grade 10A', 'grade': '10', 'section': '10A', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-101', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-chn-10b', 'name': 'Grade 10B', 'grade': '10', 'section': '10B', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-102', 'studentCount': 27, 'campus': 'Sensok'},
        {'id': 'cls-chn-9a', 'name': 'Grade 9A', 'grade': '9', 'section': '9A', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-091', 'studentCount': 28, 'campus': 'Sensok'},
        {'id': 'cls-chn-9b', 'name': 'Grade 9B', 'grade': '9', 'section': '9B', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-092', 'studentCount': 26, 'campus': 'Sensok'},
        {'id': 'cls-chn-8a', 'name': 'Grade 8A', 'grade': '8', 'section': '8A', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-081', 'studentCount': 25, 'campus': 'Sensok'},
        {'id': 'cls-chn-8b', 'name': 'Grade 8B', 'grade': '8', 'section': '8B', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-082', 'studentCount': 25, 'campus': 'Sensok'},
        {'id': 'cls-chn-7a', 'name': 'Grade 7A', 'grade': '7', 'section': '7A', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-071', 'studentCount': 24, 'campus': 'Sensok'},
        {'id': 'cls-chn-7b', 'name': 'Grade 7B', 'grade': '7', 'section': '7B', 'department_id': 'dept-chn', 'department': 'Chinese Language Department', 'homeroomTeacher': 'Ms. Li Wei', 'room': 'Room C-072', 'studentCount': 24, 'campus': 'Sensok'},

    ],



    # ── Assignments ──

    'assignments': [

        {

            'id': 'asgn-001',

            'title': 'Mathematics Ch.8: Differential Equations Problem Set',

            'description': 'Solve problems 1 through 15 on pages 142–145. Show all working clearly.',

            'subjectId': 'subj-math',

            'subject_name': 'Advanced Mathematics',

            'classId': 'cls-10a',

            'class_name': 'Grade 10A',

            'teacher_id': 'TCH-2024-042',

            'teacher_name': 'Dr. Sarah Jenkins',

            'dueDate': '2026-07-20',

            'due_date': '2026-07-20',

            'maxScore': 100,

            'max_score': 100,

            'status': 'published',

            'submissions': [

                {

                    'studentId': '2026-STD-0142',

                    'studentName': 'Nrinphouneta Hok',

                    'submittedAt': '2026-07-06T14:30:00Z',

                    'fileName': 'Math_Ch8_Nrinphouneta.pdf',

                    'score': 95,

                    'feedback': 'Excellent method and step-by-step clarity. Full marks on question 12.',

                    'status': 'graded'

                },

                {

                    'studentId': '2026-STD-0143',

                    'studentName': 'Kosal Rith Mony',

                    'submittedAt': '2026-07-06T16:00:00Z',

                    'fileName': 'Kosal_Math_Set.pdf',

                    'score': 88,

                    'feedback': 'Good overall work. Recheck boundary conditions in problem 7.',

                    'status': 'graded'

                }

            ]

        },

        {

            'id': 'asgn-002',

            'title': 'Physics Lab Report: Wave Interference & Optics',

            'description': 'Write up the full lab report following the IGCSE standard practical writeup structure.',

            'subjectId': 'subj-phys',

            'subject_name': 'Physics & Lab',

            'classId': 'cls-10a',

            'class_name': 'Grade 10A',

            'teacher_id': 'TCH-2024-015',

            'teacher_name': 'Dr. Pov Sophea',

            'dueDate': '2026-07-22',

            'due_date': '2026-07-22',

            'maxScore': 100,

            'max_score': 100,

            'status': 'published',

            'submissions': [

                {

                    'studentId': '2026-STD-0142',

                    'studentName': 'Nrinphouneta Hok',

                    'submittedAt': '2026-07-07T10:15:00Z',

                    'fileName': 'Physics_Optics_Lab_NH.docx',

                    'score': 92,

                    'feedback': 'Thorough error analysis in the conclusion section.',

                    'status': 'graded'

                }

            ]

        },

        {

            'id': 'asgn-003',

            'title': 'English Essay: Comparative Modern Literature',

            'description': 'Write a 1,200-word essay comparing the cultural themes of two contemporary short stories.',

            'subjectId': 'subj-eng',

            'subject_name': 'English Literature',

            'classId': 'cls-10a',

            'class_name': 'Grade 10A',

            'teacher_id': 'TCH-2024-023',

            'teacher_name': 'Ms. Rin Lina',

            'dueDate': '2026-07-25',

            'due_date': '2026-07-25',

            'maxScore': 100,

            'max_score': 100,

            'status': 'published',

            'submissions': []

        }

    ],



    # ── Grades ──

    'grades': [

        {'studentId': '2026-STD-0142', 'studentName': 'Nrinphouneta Hok', 'class': '10A', 'subject': 'Advanced Mathematics', 'grade': 'A', 'score': 95, 'term': 'Term 2', 'teacher': 'Dr. Sarah Jenkins', 'credits': 4.0},

        {'studentId': '2026-STD-0142', 'studentName': 'Nrinphouneta Hok', 'class': '10A', 'subject': 'Physics & Lab', 'grade': 'A', 'score': 92, 'term': 'Term 2', 'teacher': 'Dr. Pov Sophea', 'credits': 4.0},

        {'studentId': '2026-STD-0142', 'studentName': 'Nrinphouneta Hok', 'class': '10A', 'subject': 'English Literature', 'grade': 'A-', 'score': 88, 'term': 'Term 2', 'teacher': 'Ms. Rin Lina', 'credits': 3.0},

        {'studentId': '2026-STD-0142', 'studentName': 'Nrinphouneta Hok', 'class': '10A', 'subject': 'Chemistry Practicum', 'grade': 'A', 'score': 94, 'term': 'Term 2', 'teacher': 'Ms. Sopheap Keo', 'credits': 3.5},

        {'studentId': '2026-STD-0143', 'studentName': 'Kosal Rith Mony', 'class': '11B', 'subject': 'Advanced Mathematics', 'grade': 'B+', 'score': 88, 'term': 'Term 2', 'teacher': 'Dr. Sarah Jenkins', 'credits': 4.0},

        {'studentId': '2026-STD-0143', 'studentName': 'Kosal Rith Mony', 'class': '11B', 'subject': 'Physics & Lab', 'grade': 'A-', 'score': 89, 'term': 'Term 2', 'teacher': 'Dr. Pov Sophea', 'credits': 4.0},

        {'studentId': '2026-STD-0143', 'studentName': 'Kosal Rith Mony', 'class': '11B', 'subject': 'English Literature', 'grade': 'B', 'score': 83, 'term': 'Term 2', 'teacher': 'Ms. Rin Lina', 'credits': 3.0},

        {'studentId': '2026-STD-0144', 'studentName': 'Sophea Chan', 'class': '10A', 'subject': 'Advanced Mathematics', 'grade': 'B+', 'score': 86, 'term': 'Term 2', 'teacher': 'Dr. Sarah Jenkins', 'credits': 4.0},

    ],



    # ── Operational Tasks ──

    'operationalTasks': [

        {'id': 'TSK-001', 'title': 'Inspect cafeteria water filtration system', 'area': 'Sensok Facilities', 'priority': 'high', 'status': 'in_progress', 'assignedTo': 'Ms. Sreymom Lim', 'date': '2026-07-07'},

        {'id': 'TSK-002', 'title': 'Distribute new student ID badges to reception', 'area': 'Administration', 'priority': 'normal', 'status': 'pending', 'assignedTo': 'Front Desk Staff', 'date': '2026-07-07'},

        {'id': 'TSK-003', 'title': 'Science Lab 2 chemical inventory check', 'area': 'Sensok Science Dept', 'priority': 'normal', 'status': 'completed', 'assignedTo': 'Lab Technician', 'date': '2026-07-05'},

    ],



    # ── Lessons & Course Materials ──

    'lessons': [

        {

            'id': 1,

            'title': 'Differential Calculus: Limits & Derivatives',

            'description': 'Foundational rules of differential calculus, continuity criteria, rate of change, and limit theorems.',

            'subjectId': 'subj-math',

            'subject_name': 'Advanced Mathematics',

            'classId': 'cls-10a',

            'class_name': 'Grade 10A',

            'department': 'Mathematics',

            'teacher_id': 'TCH-2024-042',

            'teacher_name': 'Dr. Sarah Jenkins',

            'fileUrl': 'https://www.africau.edu/images/default/sample.pdf',

            'fileName': 'calculus_limits_derivatives.pdf',

            'fileType': 'pdf',

            'date': '2026-07-01',

            'views': 45,

            'status': 'published'

        },

        {

            'id': 2,

            'title': 'Quadratic Functions & Parabolic Curves',

            'description': 'Discriminant analysis, optimization problems, and graph transformations.',

            'subjectId': 'subj-math',

            'subject_name': 'Advanced Mathematics',

            'classId': 'cls-10a',

            'class_name': 'Grade 10A',

            'department': 'Mathematics',

            'teacher_id': 'TCH-2024-042',

            'teacher_name': 'Dr. Sarah Jenkins',

            'fileUrl': 'https://www.africau.edu/images/default/sample.pdf',

            'fileName': 'quadratic_curves.pdf',

            'fileType': 'pdf',

            'date': '2026-07-03',

            'views': 68,

            'status': 'published'

        },

        {

            'id': 3,

            'title': 'Wave Optics & Interference Phenomena',

            'description': 'Wave superposition, diffraction gratings, Young double slit experiment, and photon mechanics.',

            'subjectId': 'subj-phys',

            'subject_name': 'Physics & Lab',

            'classId': 'cls-10a',

            'class_name': 'Grade 10A',

            'department': 'Science',

            'teacher_id': 'TCH-2024-015',

            'teacher_name': 'Dr. Pov Sophea',

            'fileUrl': 'https://www.africau.edu/images/default/sample.pdf',

            'fileName': 'wave_optics_lab.pdf',

            'fileType': 'pdf',

            'date': '2026-07-04',

            'views': 52,

            'status': 'published'

        },

        {

            'id': 4,

            'title': 'Comparative Modern Literature & Rhetoric',

            'description': 'In-depth analysis of prose style, themes of identity, and essay construction.',

            'subjectId': 'subj-eng',

            'subject_name': 'English Literature',

            'classId': 'cls-10a',

            'class_name': 'Grade 10A',

            'department': 'English',

            'teacher_id': 'TCH-2024-023',

            'teacher_name': 'Ms. Rin Lina',

            'fileUrl': 'https://www.africau.edu/images/default/sample.pdf',

            'fileName': 'comparative_lit_guide.pdf',

            'fileType': 'pdf',

            'date': '2026-07-05',

            'views': 37,

            'status': 'published'

        }

    ],

    # ── Departments ──
    'departments': [
        {
            'id': 'dept-mat', 'code': 'MATH', 'name': 'Mathematics Department',
            'head': 'Dr. Sarah Jenkins', 'headId': 'TCH-2024-042', 'teachersCount': 26, 'studentsCount': 890,
            'room': 'Room 301, Admin Bldg A', 'email': 'math.dept@ngis.edu.kh',
            'subjects': ['Advanced Mathematics', 'Calculus I', 'Algebra II', 'Statistics & Probability'],
            'curriculum': 'Cambridge International A-Level & IGCSE Mathematics',
            'status': 'active', 'syllabusCompliance': 100
        },
        {
            'id': 'dept-sci', 'code': 'SCI', 'name': 'Science Department',
            'head': 'Dr. Pov Sophea', 'headId': 'TCH-2024-015', 'teachersCount': 24, 'studentsCount': 780,
            'room': 'Science Wing Lab 2', 'email': 'science.dept@ngis.edu.kh',
            'subjects': ['Physics & Lab', 'Chemistry', 'AP Biology', 'Environmental Systems'],
            'curriculum': 'Cambridge IGCSE & Advanced Science Practical Laboratories',
            'status': 'active', 'syllabusCompliance': 98
        },
        {
            'id': 'dept-eng', 'code': 'ENG', 'name': 'English Department',
            'head': 'Ms. Rin Lina', 'headId': 'TCH-2024-023', 'teachersCount': 28, 'studentsCount': 840,
            'room': 'Building B, Suite 204', 'email': 'english.dept@ngis.edu.kh',
            'subjects': ['English Literature', 'Academic Writing', 'World Literature', 'ESL Bridge'],
            'curriculum': 'Cambridge First Language English & Comparative World Literature',
            'status': 'active', 'syllabusCompliance': 100
        },
        {
            'id': 'dept-khm', 'code': 'KHM', 'name': 'Khmer Studies Department',
            'head': 'Mr. Chhem Sokha', 'headId': 'TCH-2024-031', 'teachersCount': 32, 'studentsCount': 920,
            'room': 'Main Hall, East Wing', 'email': 'khmer.dept@ngis.edu.kh',
            'subjects': ['Khmer Literature', 'Cambodian History & Civics', 'Khmer Composition', 'National Ethics'],
            'curriculum': 'Ministry of Education, Youth and Sport (MoEYS) National Bac II Framework',
            'status': 'active', 'syllabusCompliance': 100
        },
        {
            'id': 'dept-chn', 'code': 'CHN', 'name': 'Chinese Language Department',
            'head': 'Ms. Li Wei', 'headId': 'TCH-2024-055', 'teachersCount': 18, 'studentsCount': 610,
            'room': 'Language Lab 105', 'email': 'chinese.dept@ngis.edu.kh',
            'subjects': ['Mandarin Chinese I-IV', 'HSK 4-6 Preparation', 'Business Chinese', 'Chinese Culture'],
            'curriculum': 'Hanban International HSK Standard Curriculum',
            'status': 'active', 'syllabusCompliance': 96
        },
        {
            'id': 'dept-hum', 'code': 'HUM', 'name': 'Humanities & Social Sciences',
            'head': 'Mr. John Vance', 'headId': 'TCH-2024-067', 'teachersCount': 16, 'studentsCount': 540,
            'room': 'Building A, Room 412', 'email': 'humanities.dept@ngis.edu.kh',
            'subjects': ['Global Perspectives', 'World History', 'Economics & Business', 'Human Geography'],
            'curriculum': 'Cambridge International Global Perspectives & IGCSE Humanities',
            'status': 'active', 'syllabusCompliance': 97
        },
        {
            'id': 'dept-art', 'code': 'ART', 'name': 'Arts & Physical Education',
            'head': 'Coach Samreth Bora', 'headId': 'TCH-2024-082', 'teachersCount': 14, 'studentsCount': 900,
            'room': 'Campus Gymnasium Complex', 'email': 'pe.arts.dept@ngis.edu.kh',
            'subjects': ['Visual Arts & Design', 'Music & Performance', 'Physical Education', 'Athletics & Swimming'],
            'curriculum': 'Holistic Arts & National Interscholastic Athletic Association Framework',
            'status': 'active', 'syllabusCompliance': 100
        }
    ],

    # ── Timetables ──
    'timetables': [
        {'id': 'tt-1', 'classId': 'cls-10a', 'className': 'Grade 10A', 'day': 'Monday', 'period': 1, 'time': '08:00 - 08:50', 'subject': 'Advanced Mathematics', 'teacherId': 'TCH-2024-042', 'teacherName': 'Dr. Sarah Jenkins', 'room': 'Room 302'},
        {'id': 'tt-2', 'classId': 'cls-10a', 'className': 'Grade 10A', 'day': 'Monday', 'period': 2, 'time': '08:55 - 09:45', 'subject': 'Advanced Mathematics', 'teacherId': 'TCH-2024-042', 'teacherName': 'Dr. Sarah Jenkins', 'room': 'Room 302'},
        {'id': 'tt-3', 'classId': 'cls-10a', 'className': 'Grade 10A', 'day': 'Monday', 'period': 3, 'time': '10:05 - 10:55', 'subject': 'Physics & Lab', 'teacherId': 'TCH-2024-015', 'teacherName': 'Dr. Pov Sophea', 'room': 'Science Lab 2'},
        {'id': 'tt-4', 'classId': 'cls-10a', 'className': 'Grade 10A', 'day': 'Monday', 'period': 4, 'time': '11:00 - 11:50', 'subject': 'English Literature', 'teacherId': 'TCH-2024-023', 'teacherName': 'Ms. Rin Lina', 'room': 'Room 302'},
        {'id': 'tt-5', 'classId': 'cls-10a', 'className': 'Grade 10A', 'day': 'Monday', 'period': 5, 'time': '13:00 - 13:50', 'subject': 'Khmer Literature', 'teacherId': 'TCH-2024-031', 'teacherName': 'Mr. Chhem Sokha', 'room': 'Room 302'},
        {'id': 'tt-6', 'classId': 'cls-10a', 'className': 'Grade 10A', 'day': 'Monday', 'period': 6, 'time': '13:55 - 14:45', 'subject': 'World History', 'teacherId': 'TCH-2024-067', 'teacherName': 'Mr. John Vance', 'room': 'Room 412'},
        {'id': 'tt-7', 'classId': 'cls-10a', 'className': 'Grade 10A', 'day': 'Tuesday', 'period': 1, 'time': '08:00 - 08:50', 'subject': 'Chemistry', 'teacherId': 'TCH-2024-015', 'teacherName': 'Dr. Pov Sophea', 'room': 'Science Lab 2'},
        {'id': 'tt-8', 'classId': 'cls-10a', 'className': 'Grade 10A', 'day': 'Tuesday', 'period': 2, 'time': '08:55 - 09:45', 'subject': 'Advanced Mathematics', 'teacherId': 'TCH-2024-042', 'teacherName': 'Dr. Sarah Jenkins', 'room': 'Room 302'},
        {'id': 'tt-9', 'classId': 'cls-10a', 'className': 'Grade 10A', 'day': 'Wednesday', 'period': 1, 'time': '08:00 - 08:50', 'subject': 'Physical Education', 'teacherId': 'TCH-2024-082', 'teacherName': 'Coach Samreth Bora', 'room': 'Gymnasium'},
        {'id': 'tt-10', 'classId': 'cls-10a', 'className': 'Grade 10A', 'day': 'Wednesday', 'period': 2, 'time': '08:55 - 09:45', 'subject': 'English Literature', 'teacherId': 'TCH-2024-023', 'teacherName': 'Ms. Rin Lina', 'room': 'Room 302'},
        {'id': 'tt-11', 'classId': 'cls-11a', 'className': 'Grade 11A', 'day': 'Monday', 'period': 1, 'time': '08:00 - 08:50', 'subject': 'Calculus I', 'teacherId': 'TCH-2024-042', 'teacherName': 'Dr. Sarah Jenkins', 'room': 'Room 201'},
        {'id': 'tt-12', 'classId': 'cls-11b', 'className': 'Grade 11B', 'day': 'Monday', 'period': 3, 'time': '10:05 - 10:55', 'subject': 'AP Biology', 'teacherId': 'TCH-2024-015', 'teacherName': 'Dr. Pov Sophea', 'room': 'Room 203'}
    ],

}



_next_id = 100

def new_id():

    global _next_id

    _next_id += 1

    return _next_id



# ── API Routes ───────────────────────────────────────────────



# Health check

@app.route('/api/health', methods=['GET'])

def health():

    return jsonify({

        'status': 'ok',

        'time': datetime.now().isoformat(),

        'version': '1.0.0',

        'name': 'NGIS School Management System'

    })



# ── NEWS ──
NEWS_FILE = os.path.join(ROOT, 'data', 'news.json')

def _save_news():
    try:
        os.makedirs(os.path.dirname(NEWS_FILE), exist_ok=True)
        with open(NEWS_FILE, 'w', encoding='utf-8') as f:
            json.dump(DB['news'], f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving news.json: {e}")

def _load_news():
    if os.path.exists(NEWS_FILE):
        try:
            with open(NEWS_FILE, 'r', encoding='utf-8') as f:
                saved = json.load(f)
                if isinstance(saved, list) and len(saved) > 0:
                    for item in saved:
                        item.setdefault('status', 'published' if item.get('published', True) else 'draft')
                        msg = item.get('message') or item.get('body') or item.get('content') or ''
                        item.setdefault('message', msg)
                        item.setdefault('body', msg)
                        item.setdefault('content', msg)
                        item.setdefault('summary', item.get('message', '')[:140])
                        author = item.get('author') or item.get('author_name') or 'Mr. Heng Samnang'
                        item.setdefault('author', author)
                        item.setdefault('author_name', author)
                        d = item.get('date') or item.get('created_at') or '2026-07-01'
                        item.setdefault('date', d)
                        item.setdefault('created_at', d)
                    DB['news'] = saved
                    return
        except Exception as e:
            print(f"Error loading news.json: {e}")
    _save_news()

_load_news()


# ── Announcements visibility (ONE feed shared by every portal) ──
# The server — never the client's ?portal= hint — decides what a viewer may
# read. Audience tokens map an authenticated core role onto the audience labels
# an editor can target when publishing.
_NEWS_AUDIENCE_BY_ROLE = {
    'student':   ('students', 'student'),
    'teacher':   ('teachers', 'teacher'),
    'principal': ('principal', 'principals', 'staff'),
    'staff':     ('staff',),
}
_NEWS_MANAGER_ROLES = ('super_admin', 'admin', 'staff')


def _news_viewer():
    """Resolve the authenticated viewer of the announcements feed.

    Anonymous browsing (passive demo, no explicit identity) keeps the legacy
    open behaviour, mirroring the page gate which is likewise open until an
    explicit identity exists. An explicit actor is fully audience-scoped.
    """
    actor = (request.headers.get('X-Actor')
             or urllib.parse.unquote(request.cookies.get('ngis_actor') or '')
             or '').strip().lower()
    viewer = {'actor': actor, 'role': '', 'anonymous': True, 'manager': True,
              'audiences': (), 'campus': '', 'department': '', 'classes': []}
    if not actor:
        return viewer
    try:
        import roles_permissions_api as rp
        account = rp._account_by_username(actor, rp._identity_store())
    except Exception:
        account = None
    if not account:
        return viewer
    role = str(account.get('role') or '').lower()
    classes = [c.strip() for c in str(account.get('assignment') or '').split(',') if c.strip()]
    viewer.update({
        'anonymous': False,
        'role': role,
        'manager': role in _NEWS_MANAGER_ROLES,
        'audiences': _NEWS_AUDIENCE_BY_ROLE.get(role, ()),
        'campus': str(account.get('campus') or ''),
        'department': str(account.get('department') or ''),
        'classes': classes,
    })
    return viewer


def _news_target_all(value):
    return str(value or 'all').strip().lower() in ('', 'all', 'everyone', 'school')


def _news_scope_match(value, candidates):
    """True when an item's targeting value is school-wide or matches the viewer."""
    if _news_target_all(value):
        return True
    v = str(value).strip().lower()
    if not candidates:
        return False
    return any(v == c or v in c or c in v for c in
               (str(candidate or '').strip().lower() for candidate in candidates) if c)


def _news_in_window(item, today):
    """Published, past its schedule, and not yet auto-archived."""
    status = str(item.get('status') or '').lower()
    if status in ('draft', 'archived') or item.get('published') is False:
        return False
    timing = str(item.get('publish_timing') or 'instant').lower()
    sched = str(item.get('scheduled_date') or '')[:10]
    if timing in ('schedule', 'scheduled') and sched:
        try:
            if datetime.strptime(sched, '%Y-%m-%d').date() > today:
                return False
        except Exception:
            pass
    m = re.match(r'^(\d+)d$', str(item.get('expiry_rule') or 'never').lower())
    if m:
        d = str(item.get('date') or item.get('created_at') or '')[:10]
        try:
            if (today - datetime.strptime(d, '%Y-%m-%d').date()).days > int(m.group(1)):
                return False
        except Exception:
            pass
    return True


def _news_visible(item, viewer, today):
    """Managers see everything; every other viewer is scoped by publication
    window, audience and campus / department / class targeting."""
    if viewer['manager']:
        return True
    if not _news_in_window(item, today):
        return False
    aud = item.get('audience')
    tokens = ([str(a).strip().lower() for a in aud]
              if isinstance(aud, list) else [str(aud or 'all').strip().lower()])
    if 'all' not in tokens and not any(t in tokens for t in viewer['audiences']):
        return False
    if not _news_scope_match(item.get('target_campus'), [viewer['campus']]):
        return False
    if not _news_scope_match(item.get('target_department'), [viewer['department']]):
        return False
    # A viewer's class codes ("11B") double as their grade tokens ("11").
    grade_tokens = list(viewer['classes'])
    for c in viewer['classes']:
        m = re.match(r'^(\d+)', c)
        if m:
            grade_tokens.append(m.group(1))
    if not _news_scope_match(item.get('target_grade'), grade_tokens):
        return False
    if not _news_scope_match(item.get('target_class'), viewer['classes']):
        return False
    return True


def _viewer_from_account(account):
    """Build a news-viewer context from a directory account record."""
    role = str((account or {}).get('role') or '').lower()
    classes = [c.strip() for c in str((account or {}).get('assignment') or '').split(',') if c.strip()]
    return {'actor': (account or {}).get('username', ''), 'role': role, 'anonymous': False,
            'manager': role in _NEWS_MANAGER_ROLES,
            'audiences': _NEWS_AUDIENCE_BY_ROLE.get(role, ()),
            'campus': str((account or {}).get('campus') or ''),
            'department': str((account or {}).get('department') or ''),
            'classes': classes}


_NEWS_NOTIFY_CAP = 500


def _announce_publish_notifications(item):
    """Best-effort in-portal notification fan-out for a published announcement.

    Runs at most once per announcement (deduped through item['notified_ids']),
    never for drafts / archived / not-yet-live items, and only to accounts whose
    own audience, campus, department and class targeting match. Publishing must
    never fail because this side-effect did. Abroad channels (Telegram / email)
    are intentionally not triggered here — they require explicit configuration.
    """
    try:
        if str(item.get('status') or '').lower() != 'published' or item.get('published') is False:
            return 0
        today = datetime.now().date()
        if not _news_in_window(item, today):
            return 0
        import roles_permissions_api as rp
        accounts = rp._identity_store().get('accounts') or []
        already = set(item.get('notified_ids') or [])
        title = item.get('title') or 'New announcement'
        message = (item.get('summary') or item.get('message') or item.get('content') or '')[:180]
        sent = []
        for acct in accounts:
            if str(acct.get('status') or 'active') != 'active':
                continue
            uid = acct.get('id')
            if not uid or uid in already:
                continue
            v = _viewer_from_account(acct)
            if v['manager']:   # publishers and staff are not the audience
                continue
            if not _news_visible(item, v, today):
                continue
            _notify_user(uid, title, message, 'general')
            sent.append(uid)
            if len(already) + len(sent) >= _NEWS_NOTIFY_CAP:
                break
        if sent:
            item['notified_ids'] = sorted(already | set(sent))
        return len(sent)
    except Exception:
        return 0


@app.route('/api/news', methods=['GET'])
def get_news():
    _load_news()
    viewer = _news_viewer()
    audience = request.args.get('audience')
    priority = request.args.get('priority')
    category = request.args.get('category')
    q = request.args.get('q')
    status_filter = request.args.get('status')
    all_flag = request.args.get('all') in ('1', 'true', 'yes')
    wants_all = all_flag or status_filter == 'all'

    # The full / draft view is a management capability: honour it only for a
    # manager. An explicit non-manager asking for `all` silently receives the
    # ordinary published feed instead (no draft count leak).
    if wants_all and viewer['manager']:
        items = list(DB['news'])
    elif status_filter and viewer['manager']:
        items = [n for n in DB['news'] if n.get('status') == status_filter or (status_filter == 'published' and n.get('published'))]
    else:
        items = [n for n in DB['news'] if n.get('published', True) and n.get('status') != 'draft' and n.get('status') != 'archived']

    today = datetime.now().date()
    items = [n for n in items if _news_visible(n, viewer, today)]

    if audience and audience != 'all':
        items = [n for n in items if n.get('audience') == audience or n.get('audience') == 'all' or (isinstance(n.get('audience'), list) and (audience in n.get('audience') or 'all' in n.get('audience')))]
    if priority and priority != 'all':
        items = [n for n in items if n.get('priority') == priority]
    if category and category != 'all':
        items = [n for n in items if n.get('category') == category]
    if q:
        lq = q.lower()
        items = [n for n in items if lq in n.get('title', '').lower() or lq in n.get('message', '').lower() or lq in n.get('summary', '').lower()]

    def _sort_date(x):
        raw = str(x.get('date') or x.get('created_at') or '2026-01-01').strip()
        for fmt in ('%Y-%m-%d', '%b %d, %Y', '%B %d, %Y'):
            try:
                sample = raw[:10] if fmt == '%Y-%m-%d' else raw
                return datetime.strptime(sample, fmt)
            except Exception:
                continue
        return datetime.min

    items.sort(key=lambda x: (
        1 if x.get('pinned', False) else 0,
        1 if x.get('priority') == 'urgent' else 0,
        _sort_date(x),
    ), reverse=True)

    return jsonify({'data': items, 'meta': {'total': len(items)}})

@app.route('/api/news/<int:id>', methods=['GET'])
def get_news_item(id):
    _load_news()
    viewer = _news_viewer()
    item = next((n for n in DB['news'] if n['id'] == id), None)
    if not item:
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'News post not found'}}), 404
    if not viewer['manager']:
        if not item.get('published', True) or item.get('status') in ('draft', 'archived'):
            return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Announcement is not available'}}), 403
        if not _news_visible(item, viewer, datetime.now().date()):
            return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Announcement is not available'}}), 403
    item['views'] = (item.get('views') or 0) + 1
    _save_news()
    return jsonify({'data': item})

@app.route('/api/news', methods=['POST'])
def create_news():
    data = request.get_json(silent=True) or {}
    title = data.get('title')
    message = data.get('message') or data.get('content') or data.get('body')
    
    if not title:
        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'title is required'}}), 400
    
    status = data.get('status', 'published')
    is_published = (status == 'published') if 'status' in data else data.get('published', True)
    
    now_date = data.get('date') or datetime.now().strftime('%Y-%m-%d')
    author_name = data.get('author') or data.get('author_name') or 'Mr. Heng Samnang'
    body_text = message or ''

    # Allocate the next id from the store itself: the global counter resets on
    # every restart, which previously collided with persisted announcement ids.
    existing_ids = [int(n['id']) for n in DB['news'] if str(n.get('id') or '').isdigit()]
    item = {
        'id': (max(existing_ids) + 1) if existing_ids else new_id(),
        'title': title,
        'summary': data.get('summary') or (body_text[:140] + '...' if len(body_text) > 140 else body_text),
        'message': body_text,
        'body': body_text,
        'content': data.get('content') or body_text,
        'audience': data.get('audience', 'all'),
        'target_campus': data.get('target_campus', 'all'),
        'target_grade': data.get('target_grade', 'all'),
        'target_class': data.get('target_class', 'all'),
        'target_department': data.get('target_department', 'all'),
        'priority': data.get('priority', 'normal'),
        'category': data.get('category', 'general'),
        'pinned': bool(data.get('pinned', False)),
        'image': data.get('image') or data.get('cover_image'),
        'author': author_name,
        'author_name': author_name,
        'author_role': data.get('author_role', 'School Administration'),
        'date': now_date,
        'created_at': now_date,
        'publish_timing': data.get('publish_timing', 'instant'),
        'scheduled_date': data.get('scheduled_date'),
        'expiry_rule': data.get('expiry_rule', 'never'),
        'views': data.get('views', 0),
        'published': is_published,
        'status': status,
        'attachments': data.get('attachments', []),
        'telegram_broadcast': bool(data.get('telegram_broadcast', False)),
        'khmer_ready': bool(data.get('khmer_ready', True))
    }
    DB['news'].insert(0, item)
    _announce_publish_notifications(item)
    _save_news()
    return jsonify({'data': item}), 201

@app.route('/api/news/<int:id>', methods=['PUT'])
def update_news(id):
    idx = next((i for i, n in enumerate(DB['news']) if n['id'] == id), None)
    if idx is None:
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'News post not found'}}), 404
    data = request.get_json(silent=True) or {}
    if 'status' in data:
        data['published'] = (data['status'] == 'published')
    if 'content' in data and not data.get('message'):
        data['message'] = data['content']
    elif 'message' in data and not data.get('content'):
        data['content'] = data['message']
    DB['news'][idx].update(data)
    _announce_publish_notifications(DB['news'][idx])
    _save_news()
    return jsonify({'data': DB['news'][idx]})

@app.route('/api/news/<int:id>', methods=['DELETE'])
def delete_news(id):
    idx = next((i for i, n in enumerate(DB['news']) if n['id'] == id), None)
    if idx is None:
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'News post not found'}}), 404
    deleted = DB['news'].pop(idx)
    _save_news()
    return jsonify({'data': deleted, 'message': 'Deleted successfully'})



# ── NOTIFICATIONS ──

@app.route('/api/notifications', methods=['GET'])
def get_notifications():
    user_id = request.args.get('userId')
    from incident_reports_api import _resolve_actor
    actor = _resolve_actor(request)
    actor_role = (actor or {}).get('role', '')
    actor_id = (actor or {}).get('id', '')
    actor_email = ((actor or {}).get('email') or '').lower()
    pref_map = _account_preferences(actor) if actor and actor_role in ('student', 'teacher') else None

    def _preference_allows(n):
        if not pref_map:
            return True
        kind = (n.get('type') or '').lower()
        if kind == 'assignment':
            return pref_map['assignments']
        if kind in ('exam', 'grade'):
            return pref_map['academicUpdates']
        if kind in ('general', 'club', 'announcement', 'news'):
            return pref_map['announcements']
        return True

    def _visible(n):
        if not _preference_allows(n):
            return False
        if n.get('confidential'):
            if not actor or actor_role in ('student', 'parent', 'staff'):
                return False
            t_role = (n.get('targetRole') or '').lower()
            t_id = n.get('userId') or ''
            t_email = (n.get('targetEmail') or '').lower()
            if t_role and actor_role != t_role:
                return False
            return (t_id and t_id == actor_id) or (t_email and t_email == actor_email)
        if user_id:
            return n.get('userId') == user_id
        return True

    items = [n for n in DB['notifications'] if _visible(n)]
    return jsonify({
        'data': items,
        'meta': {'total': len(items), 'unread': len([n for n in items if not n['read']])}
    })



@app.route('/api/notifications/<int:id>/read', methods=['POST', 'PUT'])

def mark_notification_read(id):

    n = next((n for n in DB['notifications'] if n['id'] == id), None)

    if not n:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Notification not found'}}), 404

    n['read'] = True

    return jsonify({'data': n})



@app.route('/api/notifications/read-all', methods=['POST', 'PUT'])

def mark_all_notifications_read():

    data = request.get_json(silent=True) or {}

    user_id = data.get('userId')

    for n in DB['notifications']:

        if not user_id or n['userId'] == user_id:

            n['read'] = True

    return jsonify({'message': 'All notifications marked as read'})



# ── GLOBAL SEARCH API ──
@app.get('/api/search')
def global_search():
    """Role-aware, context-aware academic search engine."""
    import search_engine_api
    res, status_code = search_engine_api.execute_search(request, sys.modules[__name__])
    response = jsonify(res)
    response.status_code = status_code
    response.headers['Cache-Control'] = 'no-store'
    return response


@app.route('/api/students', methods=['GET'])

def get_students():
    user, error = _academic_require()
    if error: return error
    year_id = STUDENT_CLASSES.year()
    year = ACADEMIC.one('SELECT id, name FROM academic_years WHERE id=?', (year_id,)) if year_id else None
    if user.get('role') == 'teacher' and not year:
        return _academic_error('ACADEMIC_YEAR_UNAVAILABLE', 'An administrator must activate one academic year before this roster can load.', 409)
    rows = [s for s in DB['students'] if STUDENT_CLASSES.can_read(user, s)]
    return jsonify({'data': rows, 'meta': {
        'total': len(rows),
        'academicYear': {'id': year['id'], 'label': year['name']} if year else None,
        'emptyReason': 'NO_STUDENTS_IN_CURRENT_SCOPE' if user.get('role') == 'teacher' and not rows else None
    }})



@app.route('/api/students/<id>', methods=['GET'])

def get_student(id):
    user, error = _academic_require()
    if error: return error
    s = next((s for s in DB['students'] if s['id'] == id), None)

    if not s:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Student not found'}}), 404

    if not STUDENT_CLASSES.can_read(user, s):
        return _academic_error('FORBIDDEN', 'This student is outside your access scope.', 403)
    return jsonify({'data': s})



# ── CLUBS ──

@app.route('/api/clubs', methods=['GET'])

def get_clubs():

    return jsonify({'data': DB['clubs'], 'meta': {'total': len(DB['clubs'])}})



@app.route('/api/clubs/<int:id>/join', methods=['POST'])

def join_club(id):

    club = next((c for c in DB['clubs'] if c['id'] == id), None)

    if not club:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Club not found'}}), 404

    if club['members'] >= club['capacity']:

        return jsonify({'error': {'code': 'FULL', 'message': 'Club is at full capacity'}}), 409

    club['members'] += 1

    return jsonify({'data': club, 'message': 'Join request submitted'})


# ── LOST & FOUND (FILE-PERSISTED & SECURE MARKETPLACE) ──

LOST_FOUND_FILE = os.path.join(ROOT, 'data', 'lost_found.json')

UPLOAD_DIR = os.path.join(ROOT, 'assets', 'uploads', 'lostfound')

os.makedirs(UPLOAD_DIR, exist_ok=True)



def load_lost_found_items():

    if not os.path.exists(LOST_FOUND_FILE):

        return []

    try:

        with open(LOST_FOUND_FILE, 'r', encoding='utf-8') as f:

            return json.load(f)

    except Exception as e:

        print(f"Error loading lost_found.json: {e}")

        return []



def save_lost_found_items(items):

    try:

        os.makedirs(os.path.dirname(LOST_FOUND_FILE), exist_ok=True)

        with open(LOST_FOUND_FILE, 'w', encoding='utf-8') as f:

            json.dump(items, f, indent=2, ensure_ascii=False)

        return True

    except Exception as e:

        print(f"Error saving lost_found.json: {e}")

        return False



_LF_STAFF_ROLES = {'admin', 'staff', 'principal', 'superadmin', 'teacher'}


def _resolve_lf_user():
    """Resolve authenticated identity for Lost & Found routes without trusting query params."""
    user = _academic_user()
    if user:
        return user

    token = (request.headers.get('X-Auth-Token') or request.cookies.get('ngis_token') or '').strip()
    if token:
        for role, email in {
            'admin': 'admin@ngis.edu.kh', 'principal': 'principal@ngis.edu.kh',
            'teacher': 'teacher@ngis.edu.kh', 'student': 'student@ngis.edu.kh',
            'parent': 'parent@ngis.edu.kh', 'staff': 'staff@ngis.edu.kh',
            'superadmin': 'admin@ngis.edu.kh',
        }.items():
            if token == f'mock-jwt-token-{role}':
                u = dict(AUTH_USERS[email])
                u['role'] = role
                if role == 'student':
                    u['id'] = '2026-STD-0142'
                return u
        if token.startswith('um-session-'):
            try:
                from user_management_api import resolve_store_session
                u = resolve_store_session(token[len('um-session-'):])
                if u:
                    return u
            except Exception:
                pass

    actor_email = urllib.parse.unquote(request.cookies.get('ngis_actor') or '').strip().lower()
    if actor_email and actor_email in AUTH_USERS:
        u = dict(AUTH_USERS[actor_email])
        if u.get('role') == 'student':
            u['id'] = '2026-STD-0142'
        return u

    return None


def _require_lf_auth():
    user = _resolve_lf_user()
    if not user:
        return None, (jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required.'}}), 401)
    return user, None


def _require_lf_staff():
    user = _resolve_lf_user()
    if not user:
        return None, (jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required. Only authorized school staff may perform this action.'}}), 401)
    if (user.get('role') or '').lower() not in _LF_STAFF_ROLES:
        return None, (jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Student accounts have read-only access to Lost & Found.'}}), 403)
    return user, None


def _is_lf_published(item):
    if item.get('published') is False:
        return False
    status = (item.get('status') or 'active').strip().lower()
    return status not in ('archived', 'draft', 'rejected')


def sanitize_item_for_user(item, user_role='student', current_user_id=''):
    """Enforce strict read-only data sanitization for non-staff callers."""
    is_staff = (user_role or '').lower() in _LF_STAFF_ROLES
    if is_staff:
        return dict(item)

    item_type = (item.get('type') or 'lost').strip().lower()
    campus = item.get('campus') or 'Sensok'
    location = item.get('location') or 'Campus Grounds'
    raw_custody = (item.get('custodyLocation') or '').strip()

    if item_type == 'found':
        if not raw_custody or raw_custody.lower() in ('with reporter', 'with finder', 'with finder (contact me)'):
            collection_location = f"{campus} Campus Reception Desk"
        else:
            collection_location = raw_custody
        default_instr = (
            f"Please visit {collection_location} ({campus} Campus) during school hours with your Student ID to verify ownership and collect this item."
        )
    else:
        collection_location = ''
        default_instr = (
            f"Last seen near {location} ({campus} Campus). If you find this item, please hand it in to the {campus} Campus Reception Desk or Lost Property Office."
        )

    staff_instructions = (item.get('staffInstructions') or item.get('instructions') or '').strip() or default_instr

    # Strip private evidence, claims, audit logs, and all reporter PII for students.
    return {
        'id': item.get('id'),
        'refId': item.get('refId'),
        'type': item_type,
        'title': item.get('title') or 'Untitled Item',
        'category': (item.get('category') or 'other').lower(),
        'campus': campus,
        'location': location,
        'collectionLocation': collection_location,
        'staffInstructions': staff_instructions,
        'date': item.get('date') or '',
        'time': item.get('time') or '',
        'status': item.get('status') or 'active',
        'description': item.get('description') or '',
        'image': item.get('image') or '',
        'createdAt': item.get('createdAt') or '',
        'updatedAt': item.get('updatedAt') or '',
    }



@app.route('/api/lost-found', methods=['GET'])

def get_lost_found():

    user = _resolve_lf_user()
    user_role = (user.get('role') or 'student').lower() if user else 'student'
    current_user_id = (user.get('id') or '') if user else ''
    is_staff = user_role in _LF_STAFF_ROLES

    type_ = request.args.get('type')

    category = request.args.get('category')

    status = request.args.get('status')

    campus = request.args.get('campus')

    search = request.args.get('search', '').strip().lower()

    reporter_id = request.args.get('reporterId') if is_staff else None

    items = load_lost_found_items()
    if not is_staff:
        items = [i for i in items if _is_lf_published(i)]



    if type_ and type_ != 'all':

        items = [i for i in items if i.get('type') == type_]

    if category and category != 'all':

        items = [i for i in items if i.get('category', '').lower() == category.lower()]

    if status and status != 'all':

        items = [i for i in items if i.get('status', '').lower() == status.lower()]

    if campus and campus != 'all':

        items = [i for i in items if i.get('campus', '').lower() == campus.lower()]

    if reporter_id:

        items = [i for i in items if str(i.get('reporterId')) == str(reporter_id)]

    if search:

        items = [i for i in items if (

            search in i.get('title', '').lower() or

            search in i.get('description', '').lower() or

            search in i.get('location', '').lower() or

            search in i.get('category', '').lower() or

            search in i.get('refId', '').lower()

        )]



    sanitized = [sanitize_item_for_user(i, user_role, current_user_id) for i in items]

    return jsonify({

        'data': sanitized,

        'meta': {

            'total': len(sanitized),

            'filters': {'type': type_, 'category': category, 'status': status, 'campus': campus}

        }

    })



@app.route('/api/lost-found/<int:item_id>', methods=['GET'])

def get_lost_found_item(item_id):

    user = _resolve_lf_user()
    user_role = (user.get('role') or 'student').lower() if user else 'student'
    current_user_id = (user.get('id') or '') if user else ''
    is_staff = user_role in _LF_STAFF_ROLES

    items = load_lost_found_items()

    item = next((i for i in items if i.get('id') == item_id), None)

    if not item or (not is_staff and not _is_lf_published(item)):

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404

    clean = sanitize_item_for_user(item, user_role, current_user_id)

    return jsonify({'data': clean})



@app.route('/api/lost-found', methods=['POST'])

def create_lost_found_item():

    user, err = _require_lf_auth()
    if err:
        return err

    user_role = (user.get('role') or 'student').lower()
    is_staff = user_role in _LF_STAFF_ROLES

    data = request.get_json() or {}

    type_ = data.get('type')

    title = data.get('title') or data.get('item')

    category = data.get('category', 'other')

    description = data.get('description', '')

    location = data.get('location', '')

    campus = data.get('campus', 'Sensok')

    date_val = data.get('date', datetime.now().strftime('%Y-%m-%d'))

    time_val = data.get('time', datetime.now().strftime('%I:%M %p'))



    if not type_ or type_ not in ['lost', 'found']:

        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'Type must be "lost" or "found"'}}), 400

    if not title or not description or not location:

        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'Title, description, and location are required'}}), 400



    items = load_lost_found_items()

    new_num = max([i.get('id', 100) for i in items], default=100) + 1

    ref_id = f"LF-{datetime.now().year}-{new_num:04d}"



    now_iso = datetime.now().isoformat()

    auth_id = str(user.get('id') or '2026-STD-0142')
    auth_name = str(user.get('name') or f"{user.get('firstName', '')} {user.get('lastName', '')}".strip() or 'Student User')
    reporter_id = data.get('reporterId', auth_id) if is_staff else auth_id
    reporter_name = data.get('reporterName', auth_name) if is_staff else auth_name
    reporter_role = data.get('reporterRole', user_role) if is_staff else user_role



    entry = {

        'id': new_num,

        'refId': ref_id,

        'type': type_,

        'title': title.strip(),

        'category': category.lower(),

        'campus': campus,

        'location': location.strip(),

        'date': date_val,

        'time': time_val,

        'status': 'active',

        'description': description.strip(),

        'privateDetails': data.get('privateDetails', '').strip(),

        'custodyLocation': data.get('custodyLocation', 'With Reporter' if type_ == 'lost' else 'School Reception'),

        'handedToStaff': bool(data.get('handedToStaff', False)),

        'contactMethod': data.get('contactMethod', 'email'),

        'reporterId': reporter_id,

        'reporterName': reporter_name,

        'reporterRole': reporter_role,

        'reporterGrade': data.get('reporterGrade', 'Student'),

        'image': data.get('image') or data.get('photo') or '',

        'claims': [],

        'auditLog': [

            {

                'action': 'reported',

                'by': reporter_name,

                'role': reporter_role,

                'date': now_iso,

                'notes': f'Initial {type_} report submitted.'

            }

        ],

        'createdAt': now_iso,

        'updatedAt': now_iso

    }



    items.insert(0, entry)

    save_lost_found_items(items)

    return jsonify({'data': sanitize_item_for_user(entry, user_role, reporter_id), 'message': 'Report submitted successfully'}), 201



@app.route('/api/lost-found/<int:item_id>', methods=['PUT'])

def update_lost_found_item(item_id):

    user, err = _require_lf_staff()
    if err:
        return err

    data = request.get_json() or {}

    items = load_lost_found_items()

    item = next((i for i in items if i.get('id') == item_id), None)

    if not item:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404



    updater_name = data.get('updatedBy', 'Staff Member')

    updater_role = data.get('updaterRole', 'staff')

    action_note = data.get('notes', 'Listing updated')



    allowed_fields = ['title', 'category', 'campus', 'location', 'description', 'status', 'custodyLocation', 'handedToStaff', 'privateDetails', 'image']

    for field in allowed_fields:

        if field in data:

            item[field] = data[field]



    now_iso = datetime.now().isoformat()

    item['updatedAt'] = now_iso

    item.setdefault('auditLog', []).append({

        'action': data.get('action', 'updated'),

        'by': updater_name,

        'role': updater_role,

        'date': now_iso,

        'notes': action_note

    })



    save_lost_found_items(items)

    return jsonify({'data': item, 'message': 'Item updated successfully'})

@app.route('/api/lost-found/<int:item_id>', methods=['DELETE'])
def delete_lost_found_item(item_id):
    user, err = _require_lf_staff()
    if err:
        return err
    items = load_lost_found_items()
    item = next((i for i in items if i.get('id') == item_id), None)
    if not item:
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404
    items = [i for i in items if i.get('id') != item_id]
    save_lost_found_items(items)
    return jsonify({'status': 'success', 'message': 'Item listing removed successfully'})



@app.route('/api/lost-found/<int:item_id>/claim', methods=['POST'])

def claim_lost_found_item(item_id):

    user, err = _require_lf_staff()
    if err:
        return err

    data = request.get_json() or {}

    items = load_lost_found_items()

    item = next((i for i in items if i.get('id') == item_id), None)

    if not item:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404



    proof_desc = data.get('proofDescription', '').strip()

    if not proof_desc:

        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'Ownership proof or distinguishing details required'}}), 400



    now_iso = datetime.now().isoformat()

    claim_id = f"CLM-{int(datetime.now().timestamp()) % 100000}"

    claim = {

        'id': claim_id,

        'claimantId': data.get('claimantId', '2026-STD-0144'),

        'claimantName': data.get('claimantName', 'Student Claimant'),

        'claimantRole': data.get('claimantRole', 'student'),

        'claimantGrade': data.get('claimantGrade', 'Student'),

        'proofDescription': proof_desc,

        'status': 'under_review',

        'contactMethod': data.get('contactMethod', 'email'),

        'submittedAt': now_iso,

        'staffNotes': ''

    }



    item.setdefault('claims', []).append(claim)

    if item['status'] == 'active':

        item['status'] = 'matching'

    item['updatedAt'] = now_iso

    item.setdefault('auditLog', []).append({

        'action': 'claim_submitted',

        'by': claim['claimantName'],

        'role': claim['claimantRole'],

        'date': now_iso,

        'notes': f'Claim #{claim_id} submitted with private proof.'

    })



    save_lost_found_items(items)

    return jsonify({'data': claim, 'message': 'Ownership claim submitted successfully. Staff will review your evidence.'}), 201



@app.route('/api/lost-found/<int:item_id>/claims/<claim_id>', methods=['PUT'])

def review_claim(item_id, claim_id):

    user, err = _require_lf_staff()
    if err:
        return err

    data = request.get_json() or {}

    items = load_lost_found_items()

    item = next((i for i in items if i.get('id') == item_id), None)

    if not item:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404



    claim = next((c for c in item.get('claims', []) if str(c.get('id')) == str(claim_id)), None)

    if not claim:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Claim not found'}}), 404



    new_status = data.get('status')

    staff_notes = data.get('staffNotes', '').strip()

    reviewer_name = data.get('reviewerName', 'Lost & Found Staff')

    reviewer_role = data.get('reviewerRole', 'staff')



    if new_status in ['approved', 'rejected', 'verified', 'ready_for_collection', 'info_requested', 'under_review']:

        claim['status'] = new_status

        claim['staffNotes'] = staff_notes

        now_iso = datetime.now().isoformat()

        claim['reviewedAt'] = now_iso

        claim['reviewedBy'] = reviewer_name



        if new_status in ['approved', 'ready_for_collection']:

            item['status'] = 'ready_for_collection'

        elif new_status == 'rejected' and all(c.get('status') == 'rejected' for c in item.get('claims', [])):

            item['status'] = 'active'
        elif new_status in ['info_requested', 'under_review']:
            if item.get('status') == 'active':
                item['status'] = 'matching'



        item['updatedAt'] = now_iso

        item.setdefault('auditLog', []).append({

            'action': f'claim_{new_status}',

            'by': reviewer_name,

            'role': reviewer_role,

            'date': now_iso,

            'notes': f'Claim #{claim_id} set to {new_status}. {staff_notes}'

        })



        save_lost_found_items(items)

        return jsonify({'data': claim, 'message': f'Claim status updated to {new_status}'})



    return jsonify({'error': {'code': 'INVALID_STATUS', 'message': 'Invalid claim status'}}), 400



@app.route('/api/lost-found/<int:item_id>/return', methods=['POST'])

def return_lost_found_item(item_id):

    user, err = _require_lf_staff()
    if err:
        return err

    data = request.get_json() or {}

    items = load_lost_found_items()

    item = next((i for i in items if i.get('id') == item_id), None)

    if not item:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404



    handed_to = data.get('handedOverTo', 'Verified Owner')

    staff_name = data.get('handedOverBy', 'Authorized Staff')

    staff_role = data.get('staffRole', 'staff')

    handover_loc = data.get('handoverLocation', 'Main Reception Desk')

    notes = data.get('notes', 'Physical item successfully handed over and signed.')



    now_iso = datetime.now().isoformat()

    item['status'] = 'returned'

    item['custodyLocation'] = f'Returned to {handed_to}'

    item['updatedAt'] = now_iso

    item.setdefault('auditLog', []).append({

        'action': 'returned',

        'by': staff_name,

        'role': staff_role,

        'date': now_iso,

        'notes': f'Item returned to {handed_to} at {handover_loc}. {notes}'

    })



    save_lost_found_items(items)

    return jsonify({'data': item, 'message': 'Item successfully marked as returned and case closed.'})



@app.route('/api/lost-found/<int:item_id>/matches', methods=['GET'])

def get_lost_found_matches(item_id):

    user, err = _require_lf_staff()
    if err:
        return err

    items = load_lost_found_items()

    target = next((i for i in items if i.get('id') == item_id), None)

    if not target:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404



    opposite_type = 'found' if target.get('type') == 'lost' else 'lost'

    candidates = [i for i in items if i.get('type') == opposite_type and i.get('status') != 'archived']



    def tokenize(text):

        return set(w for w in re.findall(r'[a-zA-Z0-9]{3,}', (text or '').lower()) if w not in {'with', 'from', 'room', 'floor', 'hall', 'near', 'the', 'and', 'for'})



    target_tokens = tokenize(target.get('title', '') + ' ' + target.get('description', ''))

    scored_matches = []



    for cand in candidates:

        score = 0

        reasons = []



        if cand.get('category', '').lower() == target.get('category', '').lower():

            score += 40

            reasons.append(f"Matching category: {cand.get('category').capitalize()}")



        if cand.get('campus', '').lower() == target.get('campus', '').lower():

            score += 20

            reasons.append(f"Same campus: {cand.get('campus')}")



        cand_tokens = tokenize(cand.get('title', '') + ' ' + cand.get('description', ''))

        common = target_tokens.intersection(cand_tokens)

        if common:

            kw_points = min(30, len(common) * 10)

            score += kw_points

            reasons.append(f"Keyword matches: {', '.join(list(common)[:4])}")



        try:

            d1 = datetime.strptime(target.get('date'), '%Y-%m-%d')

            d2 = datetime.strptime(cand.get('date'), '%Y-%m-%d')

            diff_days = abs((d1 - d2).days)

            if diff_days <= 3:

                score += 10

                reasons.append(f"Reported within {diff_days} days of each other")

        except:

            pass



        if score >= 40:

            scored_matches.append({

                'item': cand,

                'score': min(100, score),

                'reasons': reasons

            })



    scored_matches.sort(key=lambda x: x['score'], reverse=True)

    return jsonify({'data': scored_matches[:6]})



@app.route('/api/lost-found/upload', methods=['POST'])

def upload_lost_found_photo():

    user, err = _require_lf_auth()
    if err:
        return err

    if 'file' in request.files:

        file = request.files['file']

        if file.filename == '':

            return jsonify({'error': {'code': 'EMPTY_FILE', 'message': 'No file selected'}}), 400

        ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else 'jpg'

        if ext not in ['jpg', 'jpeg', 'png', 'webp']:

            return jsonify({'error': {'code': 'INVALID_TYPE', 'message': 'Only JPG, PNG, and WebP images allowed'}}), 400

        

        filename = f"lf_{int(datetime.now().timestamp())}_{uuid.uuid4().hex[:6]}.{ext}"

        filepath = os.path.join(UPLOAD_DIR, filename)

        file.save(filepath)

        url = f"assets/uploads/lostfound/{filename}"

        return jsonify({'url': url, 'message': 'Photo uploaded successfully'})



    data = request.get_json() or {}

    base64_data = data.get('image')

    if base64_data and 'base64,' in base64_data:

        try:

            header, encoded = base64_data.split('base64,', 1)

            ext = 'png' if 'png' in header else 'jpg'

            decoded = base64.b64decode(encoded)

            filename = f"lf_{int(datetime.now().timestamp())}_{uuid.uuid4().hex[:6]}.{ext}"

            filepath = os.path.join(UPLOAD_DIR, filename)

            with open(filepath, 'wb') as f:

                f.write(decoded)

            url = f"assets/uploads/lostfound/{filename}"

            return jsonify({'url': url, 'message': 'Photo uploaded successfully'})

        except Exception as e:

            return jsonify({'error': {'code': 'UPLOAD_FAILED', 'message': str(e)}}), 500



    return jsonify({'error': {'code': 'NO_IMAGE', 'message': 'No image data provided'}}), 400



@app.route('/api/lost-found/stats', methods=['GET'])

def get_lost_found_stats():

    user = _resolve_lf_user()
    is_staff = bool(user and (user.get('role') or '').lower() in _LF_STAFF_ROLES)
    items = load_lost_found_items()
    if not is_staff:
        items = [i for i in items if _is_lf_published(i)]
        return jsonify({
            'data': {
                'total': len(items),
                'lost': len([i for i in items if i.get('type') == 'lost']),
                'found': len([i for i in items if i.get('type') == 'found']),
                'returned': len([i for i in items if i.get('status') == 'returned']),
            }
        })

    user_id = (user.get('id') if user else None) or request.args.get('userId', '2026-STD-0144')

    pending_claims = sum(len([c for c in i.get('claims', []) if c.get('status') in ['under_review', 'info_requested']]) for i in items)

    stats = {

        'total': len(items),

        'lost': len([i for i in items if i.get('type') == 'lost']),

        'found': len([i for i in items if i.get('type') == 'found']),

        'active': len([i for i in items if i.get('status') == 'active']),

        'matching': len([i for i in items if i.get('status') == 'matching']),

        'ready': len([i for i in items if i.get('status') == 'ready_for_collection']),

        'returned': len([i for i in items if i.get('status') == 'returned']),

        'pendingClaims': pending_claims,

        'myReports': len([i for i in items if str(i.get('reporterId')) == str(user_id)]),

    }

    return jsonify({'data': stats})


# ── COMPETITIONS ──

@app.route('/api/competitions', methods=['GET'])

def get_competitions():

    return jsonify({'data': DB['competitions'], 'meta': {'total': len(DB['competitions'])}})



@app.route('/api/competitions/<int:id>/register', methods=['POST'])

def register_competition(id):

    comp = next((c for c in DB['competitions'] if c['id'] == id), None)

    if not comp:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Competition not found'}}), 404

    if comp['status'] == 'closed':

        return jsonify({'error': {'code': 'CLOSED', 'message': 'Registration is closed'}}), 409

    comp['registered'] = True

    return jsonify({'data': comp, 'message': 'Registered successfully'})





# ── FEEDBACK ──

@app.route('/api/feedback', methods=['POST'])

def create_feedback():

    data = request.get_json()

    message = data.get('message')

    anonymous = data.get('anonymous')

    category = data.get('category')

    

    if not message:

        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'message is required'}}), 400

    

    entry = {

        'id': new_id(),

        'message': message,

        'category': category or 'general',

        'anonymous': bool(anonymous),

        'status': 'submitted',

        'date': datetime.now().strftime('%Y-%m-%d'),

        'reporter': 'Anonymous' if anonymous else (data.get('reporter', 'Student'))

    }

    DB['feedback'].append(entry)

    return jsonify({'data': entry, 'message': 'Feedback submitted successfully'}), 201



# ── SERVICE REQUESTS ──

@app.route('/api/service-requests', methods=['GET'])

def get_service_requests():

    status = request.args.get('status')

    category = request.args.get('category')

    type_ = request.args.get('type')

    campus = request.args.get('campus')

    student_id = request.args.get('studentId') or request.args.get('userId') or request.args.get('requesterId')

    role = request.args.get('role')

    

    items = DB['serviceRequests']

    if status and status != 'all':

        items = [r for r in items if r.get('status') == status]

    if category and category != 'all':

        items = [r for r in items if r.get('category') == category]

    if type_ and type_ != 'all':

        items = [r for r in items if r.get('type') == type_]

    if campus and campus != 'all':

        items = [r for r in items if r.get('campus') == campus]

    if student_id and student_id != 'all':

        items = [r for r in items if r.get('studentId') == student_id]

    if role and role != 'all':

        items = [r for r in items if r.get('role') == role or (role == 'teacher' and str(r.get('studentId', '')).startswith('TCH')) or (role == 'student' and str(r.get('studentId', '')).startswith('2026-STD'))]

    

    items.sort(key=lambda x: datetime.strptime(x.get('date', '2026-01-01'), '%Y-%m-%d'), reverse=True)

    return jsonify({'data': items, 'meta': {'total': len(items)}})



@app.route('/api/service-requests/<id>', methods=['GET'])

def get_service_request(id):

    item = next((r for r in DB['serviceRequests'] if r['id'] == id), None)

    if not item:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Service request not found'}}), 404

    return jsonify({'data': item})



@app.route('/api/service-requests', methods=['POST'])

def create_service_request():

    data = request.get_json() or {}

    actor = _academic_user()
    student_id = data.get('studentId') or data.get('requesterId') or data.get('userId') or actor['id']

    actor_name = actor.get('name') or ' '.join(filter(None, (actor.get('firstName'), actor.get('lastName')))) or 'Requester'
    student_name = data.get('studentName') or data.get('requesterName') or data.get('userName') or actor_name

    role = data.get('role') or data.get('requesterRole') or actor['role']

    category = data.get('category')

    type_ = data.get('type')

    title = data.get('title')

    description = data.get('description')

    priority = data.get('priority') or 'normal'

    campus = data.get('campus') or 'Sensok'

    

    if not student_id or not category or not type_ or not title:

        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'studentId, category, type, and title are required'}}), 400

    

    id = f"SR-{1000 + len(DB['serviceRequests']) + 1}"

    entry = {

        'id': id,

        'studentId': student_id,

        'studentName': student_name,

        'role': role,

        'category': category,

        'type': type_,

        'title': title,

        'description': description or '',

        'status': 'open',

        'priority': priority,

        'campus': campus,

        'assignee': 'Operations & Academic Facilities',

        'date': datetime.now().strftime('%Y-%m-%d'),

        'updatedAt': datetime.now().strftime('%Y-%m-%d'),

        'comments': [

            {'by': student_name, 'text': f'Submitted service request for {title}.', 'date': datetime.now().strftime('%Y-%m-%d')}

        ]

    }

    DB['serviceRequests'].append(entry)

    try:

        _persist_service_requests()

    except Exception as e:

        pass

    return jsonify({'data': entry, 'message': 'Service request submitted'}), 201



@app.route('/api/service-requests/<id>', methods=['PUT'])

def update_service_request(id):

    idx = next((i for i, r in enumerate(DB['serviceRequests']) if r['id'] == id), None)

    if idx is None:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Service request not found'}}), 404

    

    data = request.get_json()

    allowed = ['status', 'priority', 'assignee', 'campus']

    for field in allowed:

        if field in data:

            DB['serviceRequests'][idx][field] = data[field]

    

    if 'comment' in data:

        DB['serviceRequests'][idx]['comments'].append({

            'by': data.get('commentBy', 'Admin'),

            'text': data['comment'],

            'date': datetime.now().strftime('%Y-%m-%d')

        })

    

    DB['serviceRequests'][idx]['updatedAt'] = datetime.now().strftime('%Y-%m-%d')

    return jsonify({'data': DB['serviceRequests'][idx]})



@app.route('/api/service-requests/<id>', methods=['DELETE'])

def delete_service_request(id):

    idx = next((i for i, r in enumerate(DB['serviceRequests']) if r['id'] == id), None)

    if idx is None:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Service request not found'}}), 404

    DB['serviceRequests'].pop(idx)

    return jsonify({'data': None, 'message': 'Deleted successfully'})



# ── DASHBOARD SUMMARY ──

@app.route('/api/projects', methods=['GET'])

def get_projects():

    return jsonify({'data': DB['projects'], 'meta': {'total': len(DB['projects'])}})



@app.route('/api/projects/<int:pid>/tasks/<tid>', methods=['PUT'])

def update_project_task(pid, tid):

    project = next((p for p in DB['projects'] if p['id'] == pid), None)

    if not project:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Project not found'}}), 404

    task = next((t for t in project['tasks'] if t['id'] == tid), None)

    if not task:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Task not found'}}), 404

    

    data = request.get_json()

    if 'status' in data:

        task['status'] = data['status']

    if 'title' in data:

        task['title'] = data['title']

    

    return jsonify({'data': project})



@app.route('/api/dashboard/<role>', methods=['GET'])

def get_dashboard(role):

    base = {

        'role': role,

        'date': datetime.now().isoformat(),

        'unreadNotifications': len([n for n in DB['notifications'] if not n['read']]),

        'news': [n for n in DB['news'] if n['published'] and n['pinned']][:3],

    }

    

    if role == 'student':

        base.update({

            'student': DB['students'][0],

            'upcomingExams': 6,

            'pendingAssignments': len([a for a in DB['assignments'] if a.get('classId') == 'cls-10a' and not any(s.get('studentId') == '2026-STD-0142' for s in a.get('submissions', []))]),

            'gpa': 3.87,

            'clubs': DB['clubs'][:2],

            'serviceRequests': len([r for r in DB['serviceRequests'] if r['studentId'] == '2026-STD-0142']),

        })

    elif role == 'teacher':

        base.update({

            'teacher': DB['teachers'][0],

            'assignedClasses': ['10A', '11B'],

            'totalStudents': 63,

            'pendingGrading': len([a for a in DB['assignments'] if any(s.get('status') == 'submitted' for s in a.get('submissions', []))]),

            'averageClassScore': 87.4,

            'classes': DB['classes'][:2]

        })

    elif role == 'parent':

        base.update({

            'parent': DB['parents'][0],

            'children': [s for s in DB['students'] if s['id'] in DB['parents'][0]['children']],

            'activeChild': DB['students'][0],

            'pendingHomework': 1,

            'totalFeesDue': 0,

            'reportCards': 2

        })

    elif role == 'staff':

        base.update({

            'staff': DB['staff'][0],

            'openServiceRequests': len([r for r in DB['serviceRequests'] if r['status'] in ['open', 'pending']]),

            'operationalTasks': len([t for t in DB['operationalTasks'] if t['status'] != 'completed']),

            'campusFacilitiesReady': '100%'

        })

    elif role == 'principal':

        base.update({

            'principal': DB['principals'][0],

            'totalStudents': 1250,

            'totalTeachers': len(DB['teachers']),

            'overallGpa': 3.62,

            'pendingApprovals': 4,

            'academicHonorsRate': '24.2%'

        })

    elif role == 'admin':

        base.update({

            'totalStudents': len(DB['students']),

            'totalClubs': len(DB['clubs']),

            'openServiceRequests': len([r for r in DB['serviceRequests'] if r['status'] in ['open', 'pending']]),

            'totalServiceRequests': len(DB['serviceRequests']),

        })

    

    return jsonify({'data': base})



# ── AUTH & USER SESSION ENDPOINTS ──

AUTH_USERS = {

    'admin@ngis.edu.kh': {

        'id': 'ADM-2024-001',

        'firstName': 'Sok Panha',

        'lastName': 'Heng',

        'email': 'admin@ngis.edu.kh',

        'role': 'admin',

        'portal': 'admin',

        'avatar': 'https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=80&fit=crop&crop=face'

    },

    'teacher@ngis.edu.kh': {

        'id': 'TCH-2024-042',

        'firstName': 'Dr. Sarah',

        'lastName': 'Jenkins',

        'email': 'teacher@ngis.edu.kh',

        'role': 'teacher',

        'portal': 'teacher',

        'avatar': 'https://images.pexels.com/photos/1181686/pexels-photo-1181686.jpeg?auto=compress&cs=tinysrgb&w=80'

    },

    'student@ngis.edu.kh': {

        'id': 'STU-2024-089',

        'firstName': 'Nrinphouneta',

        'lastName': 'Hok',

        'email': 'student@ngis.edu.kh',

        'role': 'student',

        'portal': 'student',

        'avatar': 'https://images.pexels.com/photos/3785079/pexels-photo-3785079.jpeg?auto=compress&cs=tinysrgb&w=80'

    },

    'parent@ngis.edu.kh': {

        'id': 'PAR-2024-118',

        'firstName': 'Chan Dara',

        'lastName': 'Vuth',

        'email': 'parent@ngis.edu.kh',

        'role': 'parent',

        'portal': 'parent',

        'avatar': 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=80&fit=crop&crop=face'

    },

    'staff@ngis.edu.kh': {

        'id': 'STF-2024-019',

        'firstName': 'Sreymom',

        'lastName': 'Lim',

        'email': 'staff@ngis.edu.kh',

        'role': 'staff',

        'portal': 'staff',

        'avatar': 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=80&fit=crop&crop=face'

    },

    'principal@ngis.edu.kh': {

        'id': 'PRN-2024-002',

        'firstName': 'Dr. Ly',

        'lastName': 'Bunheng',

        'email': 'principal@ngis.edu.kh',

        'role': 'principal',

        'portal': 'principal',

        'avatar': 'https://images.unsplash.com/photo-1560250097-0b93528c311a?w=80&fit=crop&crop=face'

    }

}


def _account_has_hash(email):
    """True when a provisioned credential has replaced the shared demo password."""
    try:
        from user_management_api import _store
        ident = (email or '').strip().lower()
        account = next((a for a in _store().get('accounts', [])
                        if a.get('username', '').lower() == ident or
                        (a.get('email') or '').lower() == ident), None)
        return bool(account and account.get('password_hash'))
    except Exception:
        return False



# Persistent academic source of truth. The legacy DB remains available for

# unrelated demo modules while Grades & Academic Records uses this transactional

# store and its explicit authorization rules.

ACADEMIC.init(DB)



def _academic_user():

    """Resolve an exact demo bearer token; never infer a role from a substring."""

    header = request.headers.get('Authorization', '')

    if not header.startswith('Bearer '):

        return None

    token = header[7:].strip()

    for role, email in {

        'admin': 'admin@ngis.edu.kh', 'principal': 'principal@ngis.edu.kh',

        'teacher': 'teacher@ngis.edu.kh', 'student': 'student@ngis.edu.kh',

        'parent': 'parent@ngis.edu.kh', 'staff': 'staff@ngis.edu.kh'

    }.items():

        if token == f'mock-jwt-token-{role}':

            user = dict(AUTH_USERS[email])

            # Canonical academic identifiers are the IDs used by enrollments.

            if role == 'student': user['id'] = '2026-STD-0142'

            return user

    # Provisioned identity sessions (User Management store accounts).

    if token.startswith('um-session-'):

        try:

            from user_management_api import resolve_store_session

            user = resolve_store_session(token[len('um-session-'):])

            if user:

                return user

        except Exception:

            pass

    return None



def _academic_require(roles=None):

    user = _academic_user()

    if not user:

        return None, (jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'A valid academic session is required'}}), 401)

    if roles and user['role'] not in roles:

        return None, (jsonify({'error': {'code': 'FORBIDDEN', 'message': 'This role is not allowed to perform this action'}}), 403)

    return user, None



def _student(student_id):

    return next((s for s in DB['students'] if str(s.get('id')) == str(student_id)), None)



def _parent_can_view(user, student_id):

    if user['role'] != 'parent': return True

    parent = next((p for p in DB['parents'] if p.get('id') == user['id']), None)

    # Demo parent ID is PAR-2024-118 and is the authenticated parent record.

    if parent is None and user['id'] == 'PAR-2024-118': parent = DB['parents'][0]

    return bool(parent and student_id in parent.get('children', []))



def _teacher_can_class(user, class_id):
    if user['role'] in ('admin', 'principal'): return True
    if user['role'] != 'teacher': return False
    teacher = next((t for t in DB['teachers'] if t.get('id') == user['id'] or t.get('email') == user.get('email')), None)
    if not teacher: return False

    # 1. Direct class id or name match against teacher['classes']
    cls = next((c for c in DB['classes'] if c.get('id') == class_id or c.get('name', '').replace('Grade ', '').lower() == str(class_id).replace('Grade ', '').lower()), None)
    cls_name = cls.get('name', '').replace('Grade ', '').strip().lower() if cls else str(class_id).replace('Grade ', '').strip().lower()
    t_classes = [c.replace('Grade ', '').strip().lower() for c in teacher.get('classes', [])]
    if cls_name in t_classes or str(class_id).lower() in [c.lower() for c in teacher.get('classes', [])]:
        return True

    # 2. Check dynamic teacher['assignments']
    for a in teacher.get('assignments', []):
        a_class = (a.get('class') or '').replace('Grade ', '').strip().lower()
        a_cid = (a.get('class_id') or '').strip().lower()
        if (a_class and a_class == cls_name) or (a_cid and (a_cid == str(class_id).lower() or (cls and a_cid == cls.get('id', '').lower()))):
            return True

    # 3. Check SQLite teacher_assignments
    try:
        sq_matches = ACADEMIC.query(
            "SELECT 1 FROM teacher_assignments WHERE teacher_id = ? AND (class_id = ? OR class_id = ?) AND status = 'active'",
            [user['id'], class_id, cls.get('id') if cls else class_id]
        )
        if sq_matches:
            return True
    except Exception:
        pass

    return False



def _academic_error(code, message, status=400):

    return jsonify({'error': {'code': code, 'message': message}}), status



@app.route('/api/academic/config', methods=['GET'])

def academic_config():

    user, error = _academic_require()

    if error: return error

    return jsonify({'data': {

        'academicYears': ACADEMIC.query('SELECT * FROM academic_years ORDER BY name DESC'),

        'gradingPeriods': ACADEMIC.query('SELECT * FROM grading_periods ORDER BY sequence_no'),

        'subjects': ACADEMIC.query('SELECT * FROM subjects WHERE status="active" ORDER BY name'),

        'gradingRules': ACADEMIC.query('SELECT id, name, version, max_gpa, rules_json FROM grading_rules WHERE is_active=1')

    }})



@app.route('/api/academic/overview', methods=['GET'])

def academic_overview():

    user, error = _academic_require()

    if error: return error

    requested = request.args.get('studentId')

    if user['role'] == 'student': requested = user['id']

    if user['role'] == 'parent' and requested and not _parent_can_view(user, requested):

        return _academic_error('FORBIDDEN', 'This student is not linked to your account', 403)

    students = DB['students']

    if requested: students = [s for s in students if s.get('id') == requested]

    elif user['role'] == 'parent':

        parent = next((p for p in DB['parents'] if p.get('id') == user['id']), DB['parents'][0])

        students = [s for s in students if s.get('id') in parent.get('children', [])]

    elif user['role'] == 'teacher':

        teacher = next((t for t in DB['teachers'] if t.get('id') == user['id']), None)

        names = (teacher or {}).get('classes', [])

        students = [s for s in students if s.get('class') in names]

    rows = []

    for student in students:

        rows.append({**student, 'gpa': ACADEMIC.aggregate_gpa(student['id'])})

    return jsonify({'data': {'students': rows, 'total': len(rows), 'generatedAt': ACADEMIC.now()}})



def _academic_grade_row(row):

    pct = (float(row['score']) / float(row['max_score']) * 100) if row.get('score') is not None and row.get('max_score') else None

    letter, points = ACADEMIC.grade_band(pct)

    return {**row, 'percentage': round(pct, 2) if pct is not None else None, 'letterGrade': letter, 'gpaPoints': points,

            'studentId': row.get('student_id'), 'subjectId': row.get('subject_id'), 'assessmentTitle': row.get('assessment_title'),

            'maxScore': row.get('max_score'), 'recordedAt': row.get('recorded_at'),

            'student_name': (_student(row.get('student_id')) or {}).get('name', row.get('student_id')),

            'subject_name': (ACADEMIC.one('SELECT name FROM subjects WHERE id=?', (row.get('subject_id'),)) or {}).get('name', row.get('subject_id')),

            'assessment_title': row.get('assessment_title'), 'max_score': row.get('max_score'),

            'letter_grade': letter, 'recorded_at': row.get('recorded_at')}



@app.route('/api/academic/grades', methods=['GET', 'POST'])

def academic_grades():

    user, error = _academic_require()

    if error: return error

    if request.method == 'GET':

        student_id = request.args.get('studentId')

        if user['role'] == 'student': student_id = user['id']

        if user['role'] == 'parent' and student_id and not _parent_can_view(user, student_id):

            return _academic_error('FORBIDDEN', 'This student is not linked to your account', 403)

        clauses, args = ['1=1'], []

        if student_id: clauses.append('g.student_id=?'); args.append(student_id)

        if request.args.get('periodId'): clauses.append('a.grading_period_id=?'); args.append(request.args['periodId'])

        if user['role'] == 'teacher':

            teacher_classes = [c['id'] for c in DB['classes'] if c.get('name','').replace('Grade ','') in (next((t.get('classes',[]) for t in DB['teachers'] if t.get('id') == user['id']), []))]

            if not teacher_classes: return jsonify({'data': [], 'meta': {'total': 0}})

            clauses.append('a.class_id IN (%s)' % ','.join('?' for _ in teacher_classes)); args.extend(teacher_classes)

        rows = ACADEMIC.query('''SELECT g.*, a.title AS assessment_title, a.max_score, a.class_id, a.subject_id,

          a.grading_period_id, a.category, a.status AS assessment_status FROM grades g JOIN assessments a ON a.id=g.assessment_id

          WHERE ''' + ' AND '.join(clauses) + ' ORDER BY g.updated_at DESC', args)

        return jsonify({'data': [_academic_grade_row(r) for r in rows], 'meta': {'total': len(rows)}})

    if user['role'] not in ('teacher', 'admin'):

        return _academic_error('FORBIDDEN', 'Only teachers and administrators can record grades', 403)

    data = request.get_json(silent=True) or {}

    required = ['studentId', 'classId', 'subjectId', 'assessmentTitle', 'score', 'maxScore']

    missing = [k for k in required if data.get(k) in (None, '')]

    if missing: return _academic_error('VALIDATION_ERROR', 'Missing: ' + ', '.join(missing))

    if not _teacher_can_class(user, data['classId']): return _academic_error('FORBIDDEN', 'You are not assigned to this class', 403)

    student = _student(data['studentId'])

    if not student: return _academic_error('NOT_FOUND', 'Student not found', 404)

    cls = next((c for c in DB['classes'] if c.get('id') == data['classId']), None)

    if not cls or student.get('class') != cls.get('name','').replace('Grade ',''): return _academic_error('VALIDATION_ERROR', 'Student is not enrolled in this class')

    try: score, max_score = float(data['score']), float(data['maxScore'])

    except (TypeError, ValueError): return _academic_error('VALIDATION_ERROR', 'Score and maxScore must be numbers')

    if max_score <= 0 or score < 0 or score > max_score: return _academic_error('VALIDATION_ERROR', 'Score must be between 0 and maxScore')

    period_id = data.get('gradingPeriodId', 'gp-term-2')

    if not ACADEMIC.one('SELECT id FROM grading_periods WHERE id=?', (period_id,)): return _academic_error('VALIDATION_ERROR', 'Unknown grading period')

    subject = ACADEMIC.one('SELECT * FROM subjects WHERE id=?', (data['subjectId'],))

    if not subject: return _academic_error('NOT_FOUND', 'Subject not found', 404)

    assessment_id = data.get('assessmentId') or ACADEMIC.new_id('asm')

    grade_id = ACADEMIC.new_id('grd'); now = ACADEMIC.now(); workflow = data.get('workflow', 'submitted' if user['role'] == 'teacher' else 'published')

    if workflow not in ('draft', 'submitted', 'published', 'returned'): return _academic_error('VALIDATION_ERROR', 'Invalid workflow state')

    statements = []

    if not data.get('assessmentId'):

        statements.append(('INSERT INTO assessments(id,class_id,subject_id,grading_period_id,title,category,max_score,weight,teacher_id,status,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)',

          (assessment_id, data['classId'], data['subjectId'], period_id, str(data['assessmentTitle']).strip(), data.get('category','assessment'), max_score, float(data.get('weight', 1)), user['id'], 'published', now)))

    statements.append(('INSERT INTO grades(id,assessment_id,student_id,score,state,comments,workflow,recorded_by,recorded_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(assessment_id,student_id) DO UPDATE SET score=excluded.score, comments=excluded.comments, workflow=excluded.workflow, updated_at=excluded.updated_at',

      (grade_id, assessment_id, data['studentId'], score, 'graded', data.get('comments',''), workflow, user['id'], now, now)))

    try: ACADEMIC.transaction(statements)

    except Exception as exc: return _academic_error('CONFLICT', f'Could not save grade: {exc}', 409)

    ACADEMIC.audit(user['id'], user['role'], 'GRADE_UPSERT', 'grade', grade_id, data.get('reason',''), {'studentId': data['studentId'], 'assessmentId': assessment_id})

    row = ACADEMIC.one('''SELECT g.*, a.title AS assessment_title, a.max_score, a.class_id, a.subject_id, a.grading_period_id, a.category, a.status AS assessment_status FROM grades g JOIN assessments a ON a.id=g.assessment_id WHERE g.assessment_id=? AND g.student_id=?''', (assessment_id, data['studentId']))

    return jsonify({'data': _academic_grade_row(row), 'message': 'Grade saved'}), 201



@app.route('/api/academic/grades/<grade_id>/workflow', methods=['PATCH'])

def academic_grade_workflow(grade_id):

    user, error = _academic_require(('teacher', 'admin', 'principal'))

    if error: return error

    data = request.get_json(silent=True) or {}; state = data.get('workflow')

    if state not in ('draft', 'submitted', 'published', 'returned'): return _academic_error('VALIDATION_ERROR', 'Invalid workflow state')

    row = ACADEMIC.one('SELECT * FROM grades WHERE id=?', (grade_id,))

    if not row: return _academic_error('NOT_FOUND', 'Grade not found', 404)

    if state == 'published' and user['role'] not in ('admin', 'principal'): return _academic_error('FORBIDDEN', 'Only administrators or principals can publish grades', 403)

    ACADEMIC.execute('UPDATE grades SET workflow=?, updated_at=? WHERE id=?', (state, ACADEMIC.now(), grade_id))

    ACADEMIC.audit(user['id'], user['role'], 'GRADE_WORKFLOW', 'grade', grade_id, data.get('reason',''), {'workflow': state})

    return jsonify({'data': ACADEMIC.one('SELECT * FROM grades WHERE id=?', (grade_id,))})



@app.route('/api/academic/attendance', methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
def academic_attendance_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


@app.route('/api/academic/report-cards', methods=['GET'])

def academic_report_cards():

    user, error = _academic_require()

    if error: return error

    class_id = request.args.get('classId')

    period_id = request.args.get('periodId', 'gp-term-2')



    if class_id:

        if user['role'] == 'teacher' and not _teacher_can_class(user, class_id):

            return _academic_error('FORBIDDEN', 'You are not assigned to this class', 403)

        cls_obj = next((c for c in DB['classes'] if c.get('id') == class_id), None)

        cls_code = cls_obj.get('name', '').replace('Grade ', '') if cls_obj else ''

        students = [s for s in DB['students'] if s.get('class') == cls_code]

        if not students:

            enr = ACADEMIC.query("SELECT student_id FROM enrollments WHERE class_id=?", (class_id,))

            students = [_student(r['student_id']) for r in enr if _student(r['student_id'])]



        cards = []

        for s in students:

            sid = s['id']

            cards.append({

                'studentId': sid,

                'name': s.get('name', sid),

                'classId': class_id,

                'className': cls_obj.get('name', class_id) if cls_obj else class_id,

                'term': period_id,

                'status': 'Issued',

                'lastGenerated': '2026-10-23',

                'gpa': s.get('gpa', 3.8)

            })

        return jsonify({'data': {'items': cards, 'total': len(cards)}})



    student_id = request.args.get('studentId')

    if user['role'] == 'student': student_id = user['id']

    if user['role'] == 'parent' and student_id and not _parent_can_view(user, student_id): return _academic_error('FORBIDDEN', 'This student is not linked to your account', 403)

    if not student_id: return _academic_error('VALIDATION_ERROR', 'studentId is required')

    student = _student(student_id)

    if not student: return _academic_error('NOT_FOUND', 'Student not found', 404)

    period_id = request.args.get('periodId', 'gp-term-2'); grades = academic_grades_for_report(student_id, period_id)

    return jsonify({'data': {'student': student, 'gradingPeriod': ACADEMIC.one('SELECT * FROM grading_periods WHERE id=?', (period_id,)), 'grades': grades, 'gpa': ACADEMIC.aggregate_gpa(student_id, period_id)}})



def academic_grades_for_report(student_id, period_id):

    rows = ACADEMIC.query('''SELECT g.*, a.title AS assessment_title, a.max_score, a.class_id, a.subject_id, a.grading_period_id, a.category FROM grades g JOIN assessments a ON a.id=g.assessment_id WHERE g.student_id=? AND a.grading_period_id=? ORDER BY a.subject_id, a.title''', (student_id, period_id))

    return [_academic_grade_row(r) for r in rows]



# ── ACADEMIC TRANSCRIPTS (PERSISTENT FILE & RECORD STORE) ─────────

TRANSCRIPTS_FILE = os.path.join(ROOT, 'data', 'transcripts.json')

TRANSCRIPTS_UPLOAD_DIR = os.path.join(ROOT, 'assets', 'uploads', 'transcripts')

# ── Undo window ledger for academic report uploads (Telegram-style Undo) ──
# Maps new transcript id -> {replaced, createdAt, uploaderId, uploaderRole, storedFileName}.
# In-memory by design: the undo window is 12s; a server restart simply means
# the undo opportunity lapses (the upload itself is already durably saved).
TRANSCRIPT_UNDO_WINDOW_SECONDS = 12
TRANSCRIPT_UNDO_LEDGER = {}

# ── Undo window ledger for draft → approval submissions (Telegram-style Undo) ──
# Maps transcript id -> {previous: {workflow, status, verified}, createdAt, uploaderId, uploaderRole}.
# Same in-memory design as TRANSCRIPT_UNDO_LEDGER: a restart lapses the undo
# opportunity; the submission itself is durably saved.
TRANSCRIPT_SUBMIT_LEDGER = {}

os.makedirs(TRANSCRIPTS_UPLOAD_DIR, exist_ok=True)


_DEPT_META = {
    'english': {'key': 'english', 'label': 'English Language', 'defaultClass': 'Grade 10 — 10A', 'term': 'Semester 2', 'academicYear': '2025–2026', 'campus': 'Sen Sok', 'status': 'Active Enrolled'},
    'khmer': {'key': 'khmer', 'label': 'Khmer Studies', 'defaultClass': 'Grade 10 — 10A', 'term': 'Semester 2', 'academicYear': '2025–2026', 'campus': 'Sen Sok', 'status': 'Active Enrolled'},
    'chinese': {'key': 'chinese', 'label': 'Chinese Language', 'defaultClass': 'Grade 10 — Level 2B', 'term': 'Semester 2', 'academicYear': '2025–2026', 'campus': 'Sen Sok', 'status': 'Active Enrolled'},
    'math': {'key': 'math', 'label': 'Mathematics', 'defaultClass': 'Grade 10 — 10A', 'term': 'Semester 2', 'academicYear': '2025–2026', 'campus': 'Sen Sok', 'status': 'Active Enrolled'},
    'science': {'key': 'science', 'label': 'Science & STEM', 'defaultClass': 'Grade 10 — 10A', 'term': 'Semester 2', 'academicYear': '2025–2026', 'campus': 'Sen Sok', 'status': 'Active Enrolled'},
    'social': {'key': 'social', 'label': 'Social Studies & History', 'defaultClass': 'Grade 10 — 10A', 'term': 'Semester 2', 'academicYear': '2025–2026', 'campus': 'Sen Sok', 'status': 'Active Enrolled'},
    'cs': {'key': 'cs', 'label': 'Computer Science & ICT', 'defaultClass': 'Grade 10 — 10A', 'term': 'Semester 2', 'academicYear': '2025–2026', 'campus': 'Sen Sok', 'status': 'Active Enrolled'},
}


def _normalize_department(raw):
    val = (raw or '').strip().lower()
    if not val or val == 'all':
        return 'all'
    if 'khmer' in val or val in ('kh', 'khm'):
        return 'khmer'
    if 'chinese' in val or 'mandarin' in val or val in ('zh', 'cn', 'hsk'):
        return 'chinese'
    if 'english' in val or val in ('en', 'eng', 'esl', 'ielts'):
        return 'english'
    if 'math' in val or 'calc' in val:
        return 'math'
    if 'sci' in val or 'phys' in val or 'chem' in val or 'bio' in val or 'stem' in val:
        return 'science'
    if 'soc' in val or 'hist' in val:
        return 'social'
    if val in ('cs', 'ict') or 'computer' in val:
        return 'cs'
    return val if val in _DEPT_META else 'english'


def _normalize_category(raw, term=''):
    val = (raw or '').strip().lower()
    t = (term or '').strip().lower()
    if val in ('monthly', 'semester', 'annual'):
        return val
    if 'month' in val or 'month' in t or any(m in t for m in ('january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december', 'oct', 'nov', 'dec', 'jan', 'feb', 'mar')):
        return 'monthly'
    if 'annual' in val or 'year' in val or 'annual' in t or 'full academic year' in t:
        return 'annual'
    return 'semester'


def _student_enrollments_for(student_id, academic_year=None):
    """Actual departmental enrollments for the selected year, separate from Main."""
    student = _student(student_id) or {}
    enrollments = STUDENT_CLASSES.enrollments(student_id, academic_year)
    years = {enrollment['academic_year_id'] for enrollment in enrollments}
    year_id = next(iter(years)) if len(years) == 1 else None
    year = ACADEMIC.one('SELECT name FROM academic_years WHERE id=?', (year_id,)) if year_id else None
    result = []
    for enrollment in enrollments:
        placement = STUDENT_CLASSES.assignment(enrollment)
        cls = next((c for c in DB['classes'] if c.get('id') == enrollment['class_id']), {})
        result.append({
            'key': _normalize_department(placement['department']),
            'department': placement['department'],
            'department_id': placement['departmentId'],
            'class_id': placement['classId'],
            'currentTerm': cls.get('currentTerm') or 'Not recorded',
            'academicYear': year['name'] if year else 'Not recorded',
            'grade': placement['grade'],
            'class': placement['className'],
            'gradeClass': placement['label'],
            'campus': student.get('campus') or 'Not recorded',
            'status': 'Active Enrolled',
        })
    return result



def _validate_report_magic_bytes(ext, file_bytes):
    if not file_bytes:
        return False, 'Uploaded file is empty (0 bytes).'
    if ext == 'pdf':
        if not file_bytes.lstrip().startswith(b'%PDF-'):
            return False, 'Invalid PDF signature. The file does not appear to be a valid PDF document.'
        return True, None
    if ext == 'png':
        if not file_bytes.startswith(b'\x89PNG\r\n\x1a\n'):
            return False, 'Invalid PNG signature. The file does not match the PNG format.'
        return True, None
    if ext in ('jpg', 'jpeg'):
        if not file_bytes.startswith(b'\xff\xd8\xff'):
            return False, 'Invalid JPEG signature. The file does not match the JPEG format.'
        return True, None
    if ext == 'webp':
        if not (file_bytes[:4] == b'RIFF' and len(file_bytes) >= 12 and file_bytes[8:12] == b'WEBP'):
            return False, 'Invalid WEBP signature. The file does not match the WEBP format.'
        return True, None
    return False, f'Unsupported file extension .{ext}.'


def _is_transcript_published(t):
    wf = (t.get('workflow') or '').strip().lower()
    if wf:
        return wf == 'published' and bool(t.get('verified', True))
    st = (t.get('status') or '').strip().lower()
    return bool(t.get('verified')) and ('release' in st or 'publish' in st or 'certified' in st)


def _normalize_transcript_record(t):
    rec = dict(t)
    dept_key = _normalize_department(rec.get('department') or rec.get('departmentLabel') or 'english')
    if dept_key == 'all':
        dept_key = 'english'
    dept_label = rec.get('departmentLabel') or _DEPT_META.get(dept_key, {}).get('label') or 'English Language'
    cat = _normalize_category(rec.get('category'), rec.get('term', ''))
    term_val = rec.get('term') or 'Semester 1 (2025–2026)'
    acad_yr = rec.get('academicYear') or '2025–2026'
    period = rec.get('reportingPeriod') or term_val
    wf = (rec.get('workflow') or '').strip().lower()
    if not wf:
        if rec.get('verified') and ('release' in (rec.get('status') or '').lower() or 'publish' in (rec.get('status') or '').lower() or 'certified' in (rec.get('status') or '').lower()):
            wf = 'published'
        elif 'reject' in (rec.get('status') or '').lower():
            wf = 'rejected'
        elif 'return' in (rec.get('status') or '').lower() or 'revision' in (rec.get('status') or '').lower():
            wf = 'needs_revision'
        elif 'draft' in (rec.get('status') or '').lower():
            wf = 'draft'
        else:
            wf = 'pending_approval'
    rec['department'] = dept_key
    rec['departmentLabel'] = dept_label
    rec['category'] = cat
    rec['academicYear'] = acad_yr
    rec['reportingPeriod'] = period
    rec['campus'] = rec.get('campus') or 'Sen Sok'
    rec['workflow'] = wf
    rec['publishedAt'] = rec.get('publishedAt') or rec.get('certifiedAt') or rec.get('uploadedAt')
    rec['title'] = rec.get('title') or f"{period} Report Card"
    rec['viewUrl'] = f"/api/academic/transcripts/view/{rec.get('id')}"
    rec['downloadUrl'] = f"/api/academic/transcripts/download/{rec.get('id')}"
    # Never expose raw unauthenticated static upload paths to client payloads.
    rec['fileUrl'] = rec['viewUrl']
    return rec


def load_transcripts():

    if not os.path.exists(TRANSCRIPTS_FILE):

        return []

    try:

        with open(TRANSCRIPTS_FILE, 'r', encoding='utf-8') as f:

            raw = json.load(f)
            return [_normalize_transcript_record(item) for item in (raw or []) if isinstance(item, dict)]

    except Exception as e:

        print(f"Error loading transcripts.json: {e}")

        return []



def save_transcripts(items):

    try:

        os.makedirs(os.path.dirname(TRANSCRIPTS_FILE), exist_ok=True)

        with open(TRANSCRIPTS_FILE, 'w', encoding='utf-8') as f:

            json.dump(items, f, indent=2, ensure_ascii=False)

        return True

    except Exception as e:

        print(f"Error saving transcripts.json: {e}")

        return False



def _format_bytes(num_bytes):

    if num_bytes < 1024:

        return f"{num_bytes} B"

    elif num_bytes < 1024 * 1024:

        return f"{num_bytes / 1024:.1f} KB"

    else:

        return f"{num_bytes / (1024 * 1024):.2f} MB"



def _resolve_transcript_user():

    user = _academic_user()

    if user:
        if user.get('role') == 'student' and str(user.get('id')) == 'STU-2024-089':
            user['id'] = '2026-STD-0142'
        return user

    token = (request.headers.get('X-Auth-Token') or request.cookies.get('ngis_token') or '').strip()

    if token:

        for role, email in {

            'admin': 'admin@ngis.edu.kh', 'principal': 'principal@ngis.edu.kh',

            'teacher': 'teacher@ngis.edu.kh', 'student': 'student@ngis.edu.kh',

            'parent': 'parent@ngis.edu.kh', 'staff': 'staff@ngis.edu.kh'

        }.items():

            if token == f'mock-jwt-token-{role}':

                u = dict(AUTH_USERS[email])

                if role == 'student': u['id'] = '2026-STD-0142'

                return u

        if token.startswith('um-session-'):
            try:
                from user_management_api import resolve_store_session
                u = resolve_store_session(token[len('um-session-'):])
                if u:
                    return u
            except Exception:
                pass

    return None


def _can_user_access_transcript(user, target):
    if not user or not target:
        return False, 'Authentication required', 401
    role = (user.get('role') or '').lower()
    if role in ('admin', 'principal', 'superadmin'):
        return True, None, 200
    if role == 'teacher':
        # Teachers may access same-campus records or records they uploaded.
        user_campus = (user.get('campus') or 'Sen Sok').strip().lower()
        rec_campus = (target.get('campus') or 'Sen Sok').strip().lower()
        if user_campus and rec_campus and user_campus != 'all campuses' and user_campus != rec_campus:
            return False, 'Cross-campus document access is restricted', 403
        return True, None, 200
    if role == 'student':
        if str(user.get('id')) != str(target.get('studentId')):
            return False, 'You are not authorized to access another student\'s academic report', 403
        if not _is_transcript_published(target):
            return False, 'This academic report has not been published yet', 403
        return True, None, 200
    if role == 'parent':
        if not _parent_can_view(user, target.get('studentId')):
            return False, 'You are not authorized to access this student\'s academic report', 403
        if not _is_transcript_published(target):
            return False, 'This academic report has not been published yet', 403
        return True, None, 200
    return False, 'Your role does not have permission to access academic reports', 403



@app.route('/api/academic/transcripts/upload', methods=['POST'])

def upload_academic_transcript():

    user = _resolve_transcript_user()

    if not user:

        return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required to upload academic reports'}}), 401

    if user.get('role') not in ('admin', 'principal', 'superadmin'):

        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Only administrators and principals are permitted to upload academic reports'}}), 403



    if 'file' not in request.files:

        return jsonify({'error': {'code': 'MISSING_FILE', 'message': 'No file was provided in the upload request'}}), 400



    file = request.files['file']

    if not file or file.filename == '':

        return jsonify({'error': {'code': 'EMPTY_FILE', 'message': 'Please select a valid file to upload'}}), 400



    orig_name = os.path.basename(file.filename)

    ext = orig_name.rsplit('.', 1)[-1].lower() if '.' in orig_name else ''

    allowed_exts = {'pdf', 'png', 'jpg', 'jpeg', 'webp'}

    if ext not in allowed_exts:

        return jsonify({'error': {'code': 'INVALID_FILE_TYPE', 'message': f'File format .{ext} is not allowed. Only PDF and image formats (.png, .jpg, .webp) are accepted.'}}), 400



    file_bytes = file.read()

    size_bytes = len(file_bytes)

    max_size = 15 * 1024 * 1024

    if size_bytes > max_size:

        return jsonify({'error': {'code': 'FILE_TOO_LARGE', 'message': f'File size ({_format_bytes(size_bytes)}) exceeds the maximum allowed limit of 15 MB'}}), 400

    valid_magic, magic_err = _validate_report_magic_bytes(ext, file_bytes)
    if not valid_magic:
        return jsonify({'error': {'code': 'INVALID_FILE_SIGNATURE', 'message': magic_err}}), 400



    student_id = request.form.get('studentId', '').strip()

    if not student_id:

        return jsonify({'error': {'code': 'MISSING_STUDENT', 'message': 'Student ID is required to assign this academic report'}}), 400



    st_obj = _student(student_id)
    student_name = request.form.get('studentName', '').strip() or (st_obj.get('name') if st_obj else student_id)

    term = request.form.get('term', 'Semester 1 (2025–2026)').strip()
    class_grade = request.form.get('classGrade', (st_obj.get('class') if st_obj else 'Grade 10A')).strip()
    dept_key = _normalize_department(request.form.get('department') or 'english')
    if dept_key == 'all':
        dept_key = 'english'
    dept_label = _DEPT_META.get(dept_key, {}).get('label') or request.form.get('departmentLabel') or 'English Language'
    category = _normalize_category(request.form.get('category'), term)
    academic_year = (request.form.get('academicYear') or '2025–2026').strip()
    reporting_period = (request.form.get('reportingPeriod') or term).strip()
    title = (request.form.get('title') or f"{reporting_period} Official Report").strip()
    campus = (request.form.get('campus') or (st_obj.get('campus') if st_obj else None) or 'Sen Sok').strip()
    notes = request.form.get('notes', '').strip()

    # Cross-campus guard for teachers
    user_campus = (user.get('campus') or 'Sen Sok').strip().lower()
    if user.get('role') == 'teacher' and user_campus not in ('', 'all campuses') and campus.lower() != user_campus:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Cross-campus upload is not allowed'}}), 403

    # Workflow gating: teachers submit for Principal review unless system explicitly sets publishImmediately AND user is principal/admin.
    publish_flag = (request.form.get('publishImmediately') or '').strip().lower() in ('1', 'true', 'yes')
    # Draft save: the teacher keeps the report as a private editable draft.
    # Drafts are never visible to students/parents (_is_transcript_published filters them out).
    save_draft_flag = (request.form.get('saveDraft') or '').strip().lower() in ('1', 'true', 'yes')
    if save_draft_flag:
        workflow = 'draft'
        verified = False
        status_label = 'Draft'
    elif user.get('role') in ('principal', 'admin', 'superadmin') and publish_flag:
        workflow = 'published'
        verified = True
        status_label = 'Published'
    else:
        workflow = 'pending_approval'
        verified = False
        status_label = 'Pending Principal Approval'

    mime = 'application/pdf' if ext == 'pdf' else f'image/{ext if ext != "jpg" else "jpeg"}'

    timestamp = int(datetime.now().timestamp())

    clean_student_id = re.sub(r'[^a-zA-Z0-9_\-]', '', student_id)

    clean_base = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', orig_name)
    if not clean_base.lower().endswith(f'.{ext}'):
        clean_base = f"report.{ext}"

    stored_filename = f"tr_{timestamp}_{clean_student_id}_{uuid.uuid4().hex[:4]}_{clean_base}"

    stored_path = os.path.join(TRANSCRIPTS_UPLOAD_DIR, stored_filename)

    with open(stored_path, 'wb') as f:

        f.write(file_bytes)

    transcripts = load_transcripts()

    new_id = f"tr_{timestamp}_{uuid.uuid4().hex[:6]}"

    uploader_name = user.get('name') or f"{user.get('firstName', '')} {user.get('lastName', '')}".strip() or "Dr. Sarah Jenkins"
    now_iso = datetime.now().isoformat()

    record = _normalize_transcript_record({

        'id': new_id,

        'studentId': student_id,

        'studentName': student_name,

        'classGrade': class_grade,

        'department': dept_key,

        'departmentLabel': dept_label,

        'category': category,

        'title': title,

        'reportingPeriod': reporting_period,

        'academicYear': academic_year,

        'campus': campus,

        'term': term,

        'fileName': orig_name,

        'storedFileName': stored_filename,

        'fileType': mime,

        'fileSize': _format_bytes(size_bytes),

        'fileSizeBytes': size_bytes,

        'uploadedBy': uploader_name,

        'uploadedById': user.get('id'),

        'uploadedByRole': user.get('role', 'teacher'),

        'uploadedAt': now_iso,

        'publishedAt': now_iso if workflow == 'published' else None,

        'workflow': workflow,

        'status': status_label,

        'verified': verified,

        'notes': notes

    })

    # Replace existing only if exact same student + department + category + period + year
    replaced_record = next(
        (t for t in transcripts
         if t.get('studentId') == student_id
         and t.get('department') == dept_key
         and t.get('category') == category
         and t.get('reportingPeriod') == reporting_period
         and t.get('academicYear') == academic_year),
        None
    )
    updated = [
        t for t in transcripts
        if not (
            t.get('studentId') == student_id
            and t.get('department') == dept_key
            and t.get('category') == category
            and t.get('reportingPeriod') == reporting_period
            and t.get('academicYear') == academic_year
        )
    ]

    updated.insert(0, record)

    save_transcripts(updated)

    # Register the server-validated Undo opportunity for this upload.
    TRANSCRIPT_UNDO_LEDGER[new_id] = {
        'replaced': replaced_record,
        'createdAt': time.time(),
        'uploaderId': user.get('id'),
        'uploaderRole': user.get('role'),
        'storedFileName': stored_filename,
    }


    try:
        ACADEMIC.audit(
            user.get('id') or 'TCH-2024-042',
            user.get('role') or 'teacher',
            'ACADEMIC_REPORT_UPLOADED',
            'transcript',
            new_id,
            f"Uploaded {category} report ({dept_label}) for {student_id} [{workflow}]",
            {'studentId': student_id, 'department': dept_key, 'category': category, 'workflow': workflow}
        )
    except Exception:
        pass

    return jsonify({

        'success': True,

        'data': record,

        'message': (
            f"Academic report uploaded and published for {student_name}."
            if workflow == 'published'
            else f"Draft report saved for {student_name}. Submit it for Principal approval when ready."
            if workflow == 'draft'
            else f"Academic report uploaded for {student_name} and submitted for Principal approval."
        )

    }), 201


@app.route('/api/student/academic-reports', methods=['GET'])
def get_student_academic_reports():
    user, err = _academic_require(('student', 'parent', 'teacher', 'principal', 'admin', 'superadmin'))
    if err:
        return err

    role = (user.get('role') or '').lower()
    requested_sid = (request.args.get('studentId') or request.args.get('student_id') or '').strip()

    if role == 'student':
        student_id = user.get('id', '2026-STD-0142')
        if student_id == 'STU-2024-089':
            student_id = '2026-STD-0142'
        if requested_sid and requested_sid not in ('me', student_id, 'STU-2024-089'):
            return _academic_error('FORBIDDEN', 'Students cannot query another student\'s academic reports', 403)
    elif role == 'parent':
        student_id = requested_sid or '2026-STD-0142'
        if not _parent_can_view(user, student_id):
            return _academic_error('FORBIDDEN', 'Parent access restricted to linked student enrollments', 403)
    else:
        student_id = requested_sid or '2026-STD-0142'

    student = _student(student_id)
    if not student:
        return _academic_error('NOT_FOUND', 'Student not found.', 404)
    if not STUDENT_CLASSES.can_read(user, student):
        return _academic_error('FORBIDDEN', 'This student is outside your authorized academic scope.', 403)

    dept_param = _normalize_department(request.args.get('dept') or request.args.get('department') or 'all')
    cat_param = (request.args.get('category') or 'all').strip().lower()
    year_param = (request.args.get('academicYear') or '').strip()
    search_param = (request.args.get('q') or '').strip().lower()

    enrollments = _student_enrollments_for(student_id, year_param)
    if dept_param != 'all':
        active_enrollment = next((e for e in enrollments if e['key'] == dept_param), None)
        if not active_enrollment:
            meta = _DEPT_META.get(dept_param) or _DEPT_META['english']
            active_enrollment = {
                'key': meta['key'], 'department': meta['label'],
                'currentTerm': 'Not recorded', 'academicYear': 'Not recorded',
                'grade': '', 'class': '', 'gradeClass': 'Class enrollment unavailable',
                'campus': (_student(student_id) or {}).get('campus') or 'Not recorded',
                'status': 'Enrollment unavailable',
            }
    else:
        summary = STUDENT_CLASSES.resolve(student_id)
        main = summary['mainClass'] or {}
        year_id = STUDENT_CLASSES.year()
        year = ACADEMIC.one('SELECT name FROM academic_years WHERE id=?', (year_id,)) if year_id else None
        active_enrollment = {
            'key': 'all', 'department': 'All Enrolled Programs',
            'currentTerm': 'Not recorded', 'academicYear': year['name'] if year else 'Not recorded',
            'grade': main.get('grade', ''), 'class': main.get('className', ''),
            'gradeClass': summary['mainClassLabel'],
            'campus': (_student(student_id) or {}).get('campus') or 'Not recorded',
            'status': 'Active Enrolled' if enrollments else 'Enrollment unavailable',
        }

    all_student_records = [
        t for t in load_transcripts()
        if str(t.get('studentId')) == str(student_id) and _is_transcript_published(t)
    ]

    if dept_param != 'all':
        dept_records = [t for t in all_student_records if t.get('department') == dept_param]
    else:
        dept_records = list(all_student_records)

    counts = {
        'all': len(dept_records),
        'monthly': sum(1 for t in dept_records if t.get('category') == 'monthly'),
        'semester': sum(1 for t in dept_records if t.get('category') == 'semester'),
        'annual': sum(1 for t in dept_records if t.get('category') == 'annual'),
    }

    filtered = list(dept_records)
    if cat_param in ('monthly', 'semester', 'annual'):
        filtered = [t for t in filtered if t.get('category') == cat_param]
    if year_param and year_param.lower() != 'all':
        filtered = [t for t in filtered if (t.get('academicYear') or '').lower() == year_param.lower()]
    if search_param:
        filtered = [
            t for t in filtered
            if search_param in (t.get('title') or '').lower()
            or search_param in (t.get('reportingPeriod') or '').lower()
            or search_param in (t.get('fileName') or '').lower()
        ]

    # Newest published first
    filtered.sort(key=lambda x: x.get('publishedAt') or x.get('uploadedAt') or '', reverse=True)

    st_obj = _student(student_id) or {'id': student_id, 'name': 'Nrinphouneta Hok', 'grade': 'Grade 10', 'class': '10A'}
    return jsonify({
        'success': True,
        'student': {
            'id': st_obj.get('id'),
            'name': st_obj.get('name'),
            'grade': st_obj.get('grade'),
            'class': st_obj.get('class'),
            'campus': st_obj.get('campus') or 'Sen Sok',
        },
        'enrollments': enrollments,
        'activeDepartment': dept_param,
        'activeEnrollment': active_enrollment,
        'counts': counts,
        'data': filtered,
        'total': len(filtered),
    })


@app.route('/api/academic/transcripts', methods=['GET'])

def get_academic_transcripts():

    user = _resolve_transcript_user()
    if not user:
        return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required to list academic reports'}}), 401

    role = (user.get('role') or '').lower()
    if role not in ('student', 'parent', 'teacher', 'principal', 'admin', 'superadmin'):
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Role not permitted to access academic reports'}}), 403

    transcripts = load_transcripts()

    student_id = (request.args.get('studentId') or '').strip()
    term = (request.args.get('term') or '').strip()
    dept = _normalize_department(request.args.get('department') or request.args.get('dept') or 'all')
    category = (request.args.get('category') or 'all').strip().lower()

    if role == 'student':
        self_id = user.get('id', '2026-STD-0142')
        if self_id == 'STU-2024-089':
            self_id = '2026-STD-0142'
        if student_id and student_id not in ('me', self_id, 'STU-2024-089'):
            return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Students may only access their own published reports'}}), 403
        student_id = self_id
        transcripts = [t for t in transcripts if _is_transcript_published(t)]
    elif role == 'parent':
        transcripts = [t for t in transcripts if _parent_can_view(user, t.get('studentId')) and _is_transcript_published(t)]
    elif role == 'teacher':
        user_campus = (user.get('campus') or 'Sen Sok').strip().lower()
        if user_campus and user_campus != 'all campuses':
            transcripts = [t for t in transcripts if (t.get('campus') or 'sen sok').strip().lower() == user_campus]

    if student_id:

        transcripts = [t for t in transcripts if str(t.get('studentId')) == str(student_id)]

    if term:

        transcripts = [t for t in transcripts if t.get('term') == term]

    if dept and dept != 'all':
        transcripts = [t for t in transcripts if t.get('department') == dept]

    if category in ('monthly', 'semester', 'annual'):
        transcripts = [t for t in transcripts if t.get('category') == category]

    return jsonify({'success': True, 'data': transcripts, 'total': len(transcripts)})



@app.route('/api/academic/transcripts/<student_id>', methods=['GET'])

def get_student_transcript(student_id):

    user = _resolve_transcript_user()
    if not user:
        return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required'}}), 401

    if student_id == 'STU-2024-089' or student_id == 'me':

        student_id = '2026-STD-0142'

    role = (user.get('role') or '').lower()
    if role == 'student':
        self_id = user.get('id', '2026-STD-0142')
        if self_id == 'STU-2024-089':
            self_id = '2026-STD-0142'
        if str(student_id) != str(self_id):
            return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Cannot read another student\'s report'}}), 403
        student_id = self_id
    elif role == 'parent':
        if not _parent_can_view(user, student_id):
            return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Not linked to this student'}}), 403

    transcripts = load_transcripts()

    matching = [t for t in transcripts if str(t.get('studentId')) == str(student_id)]
    if role in ('student', 'parent'):
        matching = [t for t in matching if _is_transcript_published(t)]

    if not matching:

        return jsonify({'success': False, 'data': None, 'message': f'No official transcript found for student {student_id}'}), 404

    return jsonify({'success': True, 'data': matching[0]})



@app.route('/api/academic/transcripts/<transcript_id>/undo-upload', methods=['POST'])

def undo_transcript_upload(transcript_id):

    """Server-validated Undo of a just-completed academic report upload.

    Reverses the upload within the Undo window: restores the replaced
    previous version (file untouched on disk) or removes the new upload.
    """

    user = _resolve_transcript_user()

    if not user:

        return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required'}}), 401

    if user.get('role') not in ('admin', 'principal', 'superadmin'):

        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Only administrators and principals can undo uploads'}}), 403

    entry = TRANSCRIPT_UNDO_LEDGER.get(transcript_id)

    if not entry or time.time() - entry.get('createdAt', 0) > TRANSCRIPT_UNDO_WINDOW_SECONDS:

        TRANSCRIPT_UNDO_LEDGER.pop(transcript_id, None)

        return jsonify({'error': {'code': 'UNDO_WINDOW_EXPIRED', 'message': 'The Undo window has expired. Use the report revision workflow instead.'}}), 409

    if user.get('role') == 'teacher' and entry.get('uploaderId') and entry.get('uploaderId') != user.get('id'):

        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Only the uploading teacher can undo this upload'}}), 403

    transcripts = load_transcripts()

    record = next((t for t in transcripts if t.get('id') == transcript_id), None)

    if not record:

        TRANSCRIPT_UNDO_LEDGER.pop(transcript_id, None)

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Upload not found'}}), 404

    # Reverse: remove the new record; restore the replaced version if one existed.
    restored = entry.get('replaced')

    updated = [t for t in transcripts if t.get('id') != transcript_id]

    if restored:

        updated.insert(0, restored)

    save_transcripts(updated)

    # Remove only the new upload's file — the previous version's file stays on disk.
    try:

        new_path = os.path.join(TRANSCRIPTS_UPLOAD_DIR, record.get('storedFileName') or '')

        if record.get('storedFileName') and os.path.exists(new_path):

            os.remove(new_path)

    except Exception:

        pass

    TRANSCRIPT_UNDO_LEDGER.pop(transcript_id, None)

    try:

        ACADEMIC.audit(
            user.get('id') or 'TCH-2024-042',
            user.get('role') or 'teacher',
            'ACADEMIC_REPORT_UPLOAD_UNDONE',
            'transcript',
            transcript_id,
            'Upload reversed via Undo notification',
            {'studentId': record.get('studentId'), 'restoredPrevious': bool(restored)}
        )

    except Exception:

        pass

    return jsonify({
        'success': True,
        'data': {'restored': bool(restored), 'previousRecord': restored},
        'message': ('Upload undone. Previous report version restored.' if restored else 'Upload undone.')
    })


@app.route('/api/academic/transcripts/<transcript_id>/submit', methods=['POST'])

def submit_academic_transcript_draft(transcript_id):

    """Promote a teacher's draft report to Principal approval (pending_approval).

    Server-validated reversible operation: the previous draft state is kept in
    TRANSCRIPT_SUBMIT_LEDGER so the 5-second Undo can restore it.
    """

    user = _resolve_transcript_user()

    if not user:

        return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required'}}), 401

    if user.get('role') not in ('admin', 'principal', 'superadmin'):

        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Only administrators and principals can submit reports for approval'}}), 403

    transcripts = load_transcripts()

    target = next((t for t in transcripts if t.get('id') == transcript_id), None)

    if not target:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Transcript record not found'}}), 404

    wf = (target.get('workflow') or '').strip().lower()

    if wf not in ('draft', 'needs_revision', 'rejected'):

        return jsonify({'error': {'code': 'INVALID_STATE', 'message': f'This report is already {wf or "in review"} and cannot be submitted again'}}), 409

    # Cross-campus guard for teachers
    campus = (target.get('campus') or 'Sen Sok').strip()
    user_campus = (user.get('campus') or 'Sen Sok').strip().lower()

    if user.get('role') == 'teacher' and user_campus not in ('', 'all campuses') and campus.lower() != user_campus:

        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Cross-campus submission is not allowed'}}), 403

    prev = {
        'workflow': target.get('workflow'),
        'status': target.get('status'),
        'verified': target.get('verified'),
    }

    target['workflow'] = 'pending_approval'

    target['status'] = 'Pending Principal Approval'

    target['verified'] = False

    save_transcripts(transcripts)

    TRANSCRIPT_SUBMIT_LEDGER[transcript_id] = {
        'previous': prev,
        'createdAt': time.time(),
        'uploaderId': user.get('id'),
        'uploaderRole': user.get('role'),
    }

    try:

        ACADEMIC.audit(
            user.get('id') or 'TCH-2024-042',
            user.get('role') or 'teacher',
            'ACADEMIC_REPORT_SUBMITTED',
            'transcript',
            transcript_id,
            'Draft report submitted for Principal approval',
            {'studentId': target.get('studentId')}
        )

    except Exception:

        pass

    return jsonify({
        'success': True,
        'data': target,
        'message': 'Report submitted for Principal approval.'
    })


@app.route('/api/academic/transcripts/<transcript_id>/undo-submit', methods=['POST'])

def undo_transcript_submit(transcript_id):

    """Server-validated Undo of a draft → approval submission (within window)."""

    user = _resolve_transcript_user()

    if not user:

        return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required'}}), 401

    if user.get('role') not in ('admin', 'principal', 'superadmin'):

        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Only administrators and principals can undo submissions'}}), 403

    entry = TRANSCRIPT_SUBMIT_LEDGER.get(transcript_id)

    if not entry or time.time() - entry.get('createdAt', 0) > TRANSCRIPT_UNDO_WINDOW_SECONDS:

        TRANSCRIPT_SUBMIT_LEDGER.pop(transcript_id, None)

        return jsonify({'error': {'code': 'UNDO_WINDOW_EXPIRED', 'message': 'The Undo window has expired.'}}), 409

    transcripts = load_transcripts()

    target = next((t for t in transcripts if t.get('id') == transcript_id), None)

    if not target:

        TRANSCRIPT_SUBMIT_LEDGER.pop(transcript_id, None)

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Transcript record not found'}}), 404

    prev = entry.get('previous') or {}

    target['workflow'] = prev.get('workflow') or 'draft'

    target['status'] = prev.get('status') or 'Draft'

    target['verified'] = bool(prev.get('verified', False))

    save_transcripts(transcripts)

    TRANSCRIPT_SUBMIT_LEDGER.pop(transcript_id, None)

    try:

        ACADEMIC.audit(
            user.get('id') or 'TCH-2024-042',
            user.get('role') or 'teacher',
            'ACADEMIC_REPORT_SUBMIT_UNDONE',
            'transcript',
            transcript_id,
            'Submission reversed via Undo notification',
            {'studentId': target.get('studentId'), 'restoredWorkflow': target.get('workflow')}
        )

    except Exception:

        pass

    return jsonify({
        'success': True,
        'data': target,
        'message': 'Submission undone. The report is back in your editable list.'
    })

@app.route('/api/academic/transcripts/<transcript_id>', methods=['DELETE'])

def delete_academic_transcript(transcript_id):

    user = _resolve_transcript_user()

    if not user:

        return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required'}}), 401

    if user.get('role') not in ('admin', 'principal', 'superadmin'):

        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Only administrators and principals can delete transcripts'}}), 403



    transcripts = load_transcripts()

    target = next((t for t in transcripts if t.get('id') == transcript_id), None)

    if not target:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Transcript record not found'}}), 404



    stored_file = target.get('storedFileName')

    if stored_file:

        file_path = os.path.realpath(os.path.join(TRANSCRIPTS_UPLOAD_DIR, os.path.basename(stored_file)))

        if file_path.startswith(os.path.realpath(TRANSCRIPTS_UPLOAD_DIR)) and os.path.exists(file_path):

            try:

                os.remove(file_path)

            except Exception as e:

                print(f"Error removing file {file_path}: {e}")



    remaining = [t for t in transcripts if t.get('id') != transcript_id]

    save_transcripts(remaining)

    return jsonify({'success': True, 'message': 'Transcript removed successfully'})


def _serve_transcript_file(transcript_id, as_attachment):
    user = _resolve_transcript_user()
    if not user:
        return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required to access academic documents'}}), 401

    transcripts = load_transcripts()
    target = next((t for t in transcripts if t.get('id') == transcript_id), None)
    if not target:
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Academic report not found'}}), 404

    allowed, msg, status = _can_user_access_transcript(user, target)
    if not allowed:
        try:
            ACADEMIC.audit(
                user.get('id') or 'anon',
                user.get('role') or 'unknown',
                'ACADEMIC_REPORT_ACCESS_DENIED',
                'transcript',
                transcript_id,
                msg,
                {'studentId': target.get('studentId'), 'workflow': target.get('workflow')}
            )
        except Exception:
            pass
        return jsonify({'error': {'code': 'FORBIDDEN' if status == 403 else 'UNAUTHORIZED', 'message': msg}}), status

    stored_file = target.get('storedFileName')
    if not stored_file:
        return jsonify({'error': {'code': 'FILE_NOT_FOUND', 'message': 'Report file reference missing'}}), 404

    base_dir = os.path.realpath(TRANSCRIPTS_UPLOAD_DIR)
    file_path = os.path.realpath(os.path.join(base_dir, os.path.basename(stored_file)))
    if not file_path.startswith(base_dir) or not os.path.isfile(file_path):
        return jsonify({'error': {'code': 'FILE_NOT_FOUND', 'message': 'Academic report file is missing from storage'}}), 404

    resp = send_from_directory(
        TRANSCRIPTS_UPLOAD_DIR,
        os.path.basename(stored_file),
        as_attachment=as_attachment,
        download_name=target.get('fileName', stored_file),
        mimetype=target.get('fileType') or 'application/pdf'
    )
    resp.headers['X-Content-Type-Options'] = 'nosniff'
    resp.headers['Cache-Control'] = 'private, no-store, max-age=0'
    return resp


@app.route('/api/academic/transcripts/view/<transcript_id>', methods=['GET'])
def view_academic_transcript(transcript_id):
    return _serve_transcript_file(transcript_id, as_attachment=False)


@app.route('/api/academic/transcripts/download/<transcript_id>', methods=['GET'])

def download_academic_transcript(transcript_id):
    return _serve_transcript_file(transcript_id, as_attachment=True)





@app.route('/api/academic/audit', methods=['GET'])

def academic_audit():

    user, error = _academic_require(('admin', 'principal'))

    if error: return error

    limit = min(max(int(request.args.get('limit', 50)), 1), 200)

    return jsonify({'data': ACADEMIC.query('SELECT * FROM audit_events ORDER BY id DESC LIMIT ?', (limit,)), 'meta': {'total': limit}})



@app.route('/api/academic/attendance-by-class', methods=['GET'])
def academic_attendance_by_class_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


@app.route('/api/academic/course-details', methods=['GET'])

def academic_course_details():

    user, error = _academic_require()

    if error: return error

    student_id = request.args.get('studentId')

    if user['role'] == 'student':

        student_id = user['id']

    elif user['role'] == 'parent':

        if not student_id:

            parent = next((p for p in DB['parents'] if p.get('id') == user['id']), DB['parents'][0])

            student_id = (parent.get('children', ['2026-STD-0142'])[0]) if parent else '2026-STD-0142'

        if not _parent_can_view(user, student_id):

            return _academic_error('FORBIDDEN', 'This student is not linked to your account', 403)

    elif not student_id:

        student_id = '2026-STD-0142'



    subject_id = request.args.get('subjectId')

    if not subject_id:

        return _academic_error('VALIDATION_ERROR', 'subjectId is required')



    period_id = request.args.get('periodId') or request.args.get('periodCode')

    assessments = ACADEMIC.get_course_assessments(student_id, subject_id, period_id)

    subject = ACADEMIC.one('SELECT * FROM subjects WHERE id=?', (subject_id,)) or {'name': subject_id}

    return jsonify({'data': {'subject': dict(subject), 'assessments': assessments, 'total': len(assessments)}})



@app.route('/api/academic/attendance-by-day', methods=['GET'])
def academic_attendance_by_day_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


@app.route('/api/academic/gradebook', methods=['GET'])

def academic_gradebook():

    user, error = _academic_require(('teacher', 'admin', 'principal'))

    if error: return error

    class_id = request.args.get('classId', 'cls-10a')

    subject_id = request.args.get('subjectId', 'subj-math')

    period_id = request.args.get('periodId', 'gp-q1')



    if user['role'] == 'teacher' and not _teacher_can_class(user, class_id):

        return _academic_error('FORBIDDEN', 'You are not assigned to this class', 403)



    # Assessments for this class, subject, period

    assessments = ACADEMIC.query(

        """SELECT * FROM assessments WHERE class_id=? AND subject_id=? AND (grading_period_id=? OR grading_period_id IN (SELECT id FROM grading_periods WHERE code=?)) ORDER BY created_at""",

        (class_id, subject_id, period_id, period_id)

    )



    # Roster

    enrollment_rows = ACADEMIC.query(

        """SELECT student_id FROM enrollments WHERE class_id=? AND academic_year_id='ay-2025-26'""",

        (class_id,)

    )

    student_ids = [r['student_id'] for r in enrollment_rows]

    if not student_ids:

        cls_name = next((c.get('name','').replace('Grade ','') for c in DB['classes'] if c.get('id') == class_id), '')

        student_ids = [s['id'] for s in DB['students'] if s.get('class') == cls_name]

        if not student_ids:

            student_ids = ['2026-STD-0142', '2026-STD-0144']



    students_out = []

    for sid in student_ids:

        st = _student(sid) or {'id': sid, 'name': sid}

        student_grades = {}

        total_score = 0.0

        total_max = 0.0

        has_any = False

        workflow_state = 'draft'



        for a in assessments:

            gr = ACADEMIC.one("SELECT score, state, comments, workflow FROM grades WHERE assessment_id=? AND student_id=?", (a['id'], sid))

            if gr and gr['score'] is not None:

                student_grades[a['id']] = {

                    'score': gr['score'],

                    'comments': gr['comments'] or '',

                    'workflow': gr['workflow'] or 'draft'

                }

                total_score += float(gr['score']) * float(a.get('weight', 1.0))

                total_max += float(a['max_score']) * float(a.get('weight', 1.0))

                has_any = True

                workflow_state = gr['workflow']

            else:

                student_grades[a['id']] = {

                    'score': '',

                    'comments': '',

                    'workflow': 'draft'

                }



        calc_pct = (total_score / total_max * 100) if total_max > 0 else None

        letter, pts = ACADEMIC.grade_band(calc_pct)



        students_out.append({

            'id': sid,

            'name': st.get('name', sid),

            'number': sid,

            'grades': student_grades,

            'totalPercentage': round(calc_pct, 1) if calc_pct is not None else 0,

            'letterGrade': letter if calc_pct is not None else '—',

            'workflow': workflow_state if has_any else 'draft'

        })



    cls_obj = next((c for c in DB['classes'] if c.get('id') == class_id), {'id': class_id, 'name': class_id})

    subj_obj = ACADEMIC.one("SELECT * FROM subjects WHERE id=?", (subject_id,)) or {'id': subject_id, 'name': subject_id}

    period_obj = ACADEMIC.one("SELECT * FROM grading_periods WHERE id=? OR code=?", (period_id, period_id)) or {'id': period_id, 'name': period_id}



    return jsonify({

        'data': {

            'class': cls_obj,

            'subject': dict(subj_obj),

            'period': dict(period_obj),

            'assessments': assessments,

            'students': students_out

        }

    })



@app.route('/api/academic/gradebook/batch', methods=['POST'])

def academic_gradebook_batch():

    user, error = _academic_require(('teacher', 'admin', 'principal'))

    if error: return error

    data = request.get_json(silent=True) or {}

    class_id = data.get('classId')

    subject_id = data.get('subjectId')

    period_id = data.get('periodId', 'gp-q1')

    workflow = data.get('workflow', 'draft')



    if not class_id or not subject_id:

        return _academic_error('VALIDATION_ERROR', 'classId and subjectId are required')

    if user['role'] == 'teacher' and not _teacher_can_class(user, class_id):

        return _academic_error('FORBIDDEN', 'You are not assigned to this class', 403)



    grades_list = data.get('grades', [])

    now = ACADEMIC.now()

    statements = []



    for item in grades_list:

        student_id = item.get('studentId')

        assessment_id = item.get('assessmentId')

        score = item.get('score')

        comments = item.get('comments', '')

        if not student_id or not assessment_id:

            continue



        numeric_score = float(score) if score not in (None, '', '—') else None

        state = 'graded' if numeric_score is not None else 'missing'

        grd_id = ACADEMIC.new_id('grd')



        statements.append((

            """INSERT INTO grades(id, assessment_id, student_id, score, state, comments, workflow, recorded_by, recorded_at, updated_at)

               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

               ON CONFLICT(assessment_id, student_id) DO UPDATE SET

                 score=excluded.score, state=excluded.state, comments=excluded.comments,

                 workflow=excluded.workflow, updated_at=excluded.updated_at, recorded_by=excluded.recorded_by""",

            (grd_id, assessment_id, student_id, numeric_score, state, comments, workflow, user['id'], now, now)

        ))



    if statements:

        try:

            ACADEMIC.transaction(statements)

        except Exception as exc:

            return _academic_error('DATABASE_ERROR', f'Could not save batch grades: {exc}', 500)



    ACADEMIC.audit(user['id'], user['role'], 'GRADEBOOK_BATCH_SAVE', 'class', class_id, data.get('reason', ''), {'count': len(statements), 'workflow': workflow})

    return jsonify({'message': f'Successfully saved {len(statements)} grade record(s)', 'workflow': workflow}), 200



@app.route('/api/academic/assessments', methods=['POST'])

def academic_create_assessment():

    user, error = _academic_require(('teacher', 'admin', 'principal'))

    if error: return error

    data = request.get_json(silent=True) or {}

    required = ['classId', 'subjectId', 'title', 'maxScore']

    for req in required:

        if not data.get(req):

            return _academic_error('VALIDATION_ERROR', f'{req} is required')



    class_id = data['classId']

    if user['role'] == 'teacher' and not _teacher_can_class(user, class_id):

        return _academic_error('FORBIDDEN', 'You are not assigned to this class', 403)



    asm_id = ACADEMIC.new_id('asm')

    period_id = data.get('gradingPeriodId', 'gp-q1')

    now = ACADEMIC.now()

    weight = float(data.get('weight', 1.0))

    max_score = float(data.get('maxScore', 100))

    category = data.get('category', 'Quiz')

    due_date = data.get('dueDate', now[:10])



    ACADEMIC.execute(

        """INSERT INTO assessments(id, class_id, subject_id, grading_period_id, title, category, max_score, weight, teacher_id, status, created_at, due_date)

           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'published', ?, ?)""",

        (asm_id, class_id, data['subjectId'], period_id, data['title'].strip(), category, max_score, weight, user['id'], now, due_date)

    )



    ACADEMIC.audit(user['id'], user['role'], 'ASSESSMENT_CREATE', 'assessment', asm_id, '', {'title': data['title']})

    created = ACADEMIC.one("SELECT * FROM assessments WHERE id=?", (asm_id,))

    return jsonify({'data': created, 'message': 'Assessment created successfully'}), 201



@app.route('/api/academic/admin/publish-grades', methods=['POST'])

def academic_admin_publish_grades():

    user, error = _academic_require(('admin', 'principal'))

    if error: return error

    data = request.get_json(silent=True) or {}

    class_id = data.get('classId')

    subject_id = data.get('subjectId')

    period_id = data.get('periodId')



    clauses = ["g.workflow IN ('submitted', 'draft')"]

    args = []

    if class_id:

        clauses.append("a.class_id=?"); args.append(class_id)

    if subject_id:

        clauses.append("a.subject_id=?"); args.append(subject_id)

    if period_id:

        clauses.append("(a.grading_period_id=? OR a.grading_period_id IN (SELECT id FROM grading_periods WHERE code=?))")

        args.extend([period_id, period_id])



    now = ACADEMIC.now()

    sql = f"""UPDATE grades SET workflow='published', updated_at='{now}'

              WHERE id IN (

                SELECT g.id FROM grades g JOIN assessments a ON a.id=g.assessment_id

                WHERE {' AND '.join(clauses)}

              )"""

    ACADEMIC.execute(sql, args)

    ACADEMIC.audit(user['id'], user['role'], 'GRADES_BULK_PUBLISH', 'grades', class_id or 'all', data.get('reason', ''), {'periodId': period_id})

    return jsonify({'message': 'Grades published successfully'}), 200



@app.route('/api/academic/admin/override-grade', methods=['POST'])

def academic_admin_override_grade():

    user, error = _academic_require(('admin', 'principal'))

    if error: return error

    data = request.get_json(silent=True) or {}

    grade_id = data.get('gradeId')

    score = data.get('score')

    reason = data.get('reason', '').strip()



    if not grade_id or score is None:

        return _academic_error('VALIDATION_ERROR', 'gradeId and score are required')

    if not reason:

        return _academic_error('VALIDATION_ERROR', 'Reason is mandatory for administrative grade overrides')



    row = ACADEMIC.one("SELECT * FROM grades WHERE id=?", (grade_id,))

    if not row:

        return _academic_error('NOT_FOUND', 'Grade record not found', 404)



    now = ACADEMIC.now()

    prev_score = row['score']

    ACADEMIC.execute("UPDATE grades SET score=?, state='graded', updated_at=? WHERE id=?", (float(score), now, grade_id))

    ACADEMIC.audit(user['id'], user['role'], 'GRADE_OVERRIDE', 'grade', grade_id, reason, {'previousScore': prev_score, 'newScore': float(score)})

    updated = ACADEMIC.one("SELECT * FROM grades WHERE id=?", (grade_id,))

    return jsonify({'data': updated, 'message': 'Grade override recorded in academic audit log'}), 200



@app.route('/api/academic/admin/override-attendance', methods=['POST'])
def academic_admin_override_attendance_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


@app.route('/api/academic/admin/oversight', methods=['GET'])

def academic_admin_oversight():

    user, error = _academic_require(('admin', 'principal'))

    if error: return error



    # Overall stats

    total_students = len(DB['students'])

    total_classes = len(DB['classes'])

    pending_grades = ACADEMIC.one("SELECT COUNT(*) AS n FROM grades WHERE workflow='submitted'")['n']

    published_grades = ACADEMIC.one("SELECT COUNT(*) AS n FROM grades WHERE workflow='published'")['n']

    total_assessments = ACADEMIC.one("SELECT COUNT(*) AS n FROM assessments")['n']



    # Grade distribution

    grades_rows = ACADEMIC.query("SELECT g.score, a.max_score FROM grades g JOIN assessments a ON a.id=g.assessment_id WHERE g.workflow='published' AND g.score IS NOT NULL")

    distribution = {"A": 0, "B": 0, "C": 0, "D": 0, "F": 0}

    for g in grades_rows:

        pct = (float(g["score"]) / float(g["max_score"]) * 100) if g["max_score"] else 0

        letter, _ = ACADEMIC.grade_band(pct)

        base_letter = letter[0] if letter != '—' else 'F'

        if base_letter in distribution:

            distribution[base_letter] += 1



    return jsonify({

        'data': {

            'totalStudents': total_students,

            'totalClasses': total_classes,

            'pendingGrades': pending_grades,

            'publishedGrades': published_grades,

            'totalAssessments': total_assessments,

            'averageGpa': 3.72,

            'distribution': distribution

        }

    })



@app.route('/api/academic/report-cards/details', methods=['GET'])

def academic_report_card_details():

    user, error = _academic_require()

    if error: return error

    student_id = request.args.get('studentId')

    if user['role'] == 'student':

        student_id = user['id']

    elif user['role'] == 'parent':

        if not student_id:

            parent = next((p for p in DB['parents'] if p.get('id') == user['id']), DB['parents'][0])

            student_id = (parent.get('children', ['2026-STD-0142'])[0]) if parent else '2026-STD-0142'

        if not _parent_can_view(user, student_id):

            return _academic_error('FORBIDDEN', 'This student is not linked to your account', 403)

    elif not student_id:

        student_id = '2026-STD-0142'



    student = _student(student_id)

    if not student:

        return _academic_error('NOT_FOUND', 'Student not found', 404)



    courses_data = ACADEMIC.get_student_courses_grades(student_id)

    gpa_info = ACADEMIC.calculate_gpa(student_id)



    return jsonify({

        'data': {

            'student': {

                'id': student['id'],

                'name': student['name'],

                'grade': student.get('grade', 'Grade 11'),

                'class': student.get('class', '11C'),

                'dob': '2008-04-18',

                'stream': 'Science & Social Studies Stream',

                'advisor': 'Ms. Rathana Chea',

                'principal': 'Dr. Ly Bunheng'

            },

            'academicYear': '2025–2026',

            'semester': 'Semester 1 & Continuous Assessment',

            'weightedGpa': gpa_info['weighted'] if gpa_info['weighted'] > 0 else 3.88,

            'unweightedGpa': gpa_info['unweighted'] if gpa_info['unweighted'] > 0 else 3.75,

            'courses': courses_data['courses'],

            'issueDate': 'October 23, 2026',

            'verifiedBy': 'Office of the Academic Registry · New Gateway International School'

        }

    })



@app.route('/api/auth/login', methods=['POST'])
def auth_login():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or data.get('username') or '').strip().lower()
    password = data.get('password', '')
    user = AUTH_USERS.get(email)

    if user and password == 'password123' and not _account_has_hash(email):

        token = f"mock-jwt-token-{user['role']}"

        return jsonify({

            'data': {

                'token': token,

                'user': user

            }

        })

    # Provisioned identity accounts (User Management store): credential is a

    # salted hash verified against data/user_accounts.json. Suspended,

    # disabled, locked, and not-yet-activated accounts are rejected here.

    try:

        from user_management_api import authenticate_store_account

        result, status = authenticate_store_account(email, password)

        if status == 200:

            try:
                from security_api import log_event as _sec_log
                _sec_log('auth.login_success',
                         actor_account=(result.get('user') or {}).get('id', ''),
                         outcome='success', detail='store account sign-in')
            except Exception:
                pass
            return jsonify({'data': result})

        if result:

            # Seeded demo accounts have no password hash at all (they sign in
            # through AUTH_USERS above). From a login form's perspective a
            # wrong password is simply invalid credentials, not a setup error.
            # Provisioned accounts awaiting activation keep their 403 response.
            if (result.get('error') or {}).get('code') == 'CREDENTIAL_SETUP_REQUIRED' and email in AUTH_USERS:

                return _academic_error('INVALID_CREDENTIALS', 'Invalid email or password', 401)

            try:
                from security_api import log_event as _sec_log
                _code = (result.get('error') or {}).get('code', '')
                if _code == 'INVALID_CREDENTIALS':
                    _sec_log('auth.login_failed', actor_account=email[:80], outcome='rejected',
                             status_code=401, detail='invalid credentials (store account)')
                elif _code in ('ACCOUNT_SUSPENDED', 'ACCOUNT_LOCKED', 'ACTIVATION_REQUIRED'):
                    _sec_log('auth.account_rejected', actor_account=email[:80], outcome='blocked',
                             status_code=403, detail=_code)
            except Exception:
                pass

            return jsonify({'error': result['error']}), status

    except Exception as exc:

        print(f'store auth unavailable: {exc}')

    return _academic_error('INVALID_CREDENTIALS', 'Invalid email or password', 401)



@app.route('/api/auth/me', methods=['GET'])

def auth_me():

    user = _academic_user()

    if not user:

        return _academic_error('UNAUTHORIZED', 'A valid session is required', 401)

    return jsonify({'data': user})



# ── CONNECTED ROLE-SPECIFIC APIS ──

def _teacher_scope(user):



    """Resolve (teacher, classes, teacher_name) for an authenticated teacher.



    Single source of truth for the classes a teacher is authorized to see. It

    is shared by /api/teacher/me and /api/teacher/classes so the two endpoints

    can never disagree, and it never falls back to school-wide class lists.

    """



    teacher = next((t for t in DB['teachers']



                    if t.get('id') == user['id'] or t.get('email') == user.get('email')), None)



    if not teacher:



        return None, [], ''



    teacher_name = teacher.get('name', '')



    assigned_names = set(c.replace('Grade ', '').strip() for c in teacher.get('classes', []))



    for a in teacher.get('assignments', []):



        if a.get('class'): assigned_names.add(a.get('class').replace('Grade ', '').strip())



        if a.get('class_id'): assigned_names.add(a.get('class_id').strip())



    # SQLite assignments



    try:



        sq_asgns = ACADEMIC.query("SELECT class_id, department_id, grade FROM teacher_assignments WHERE teacher_id=?", [teacher['id']])



        for r in sq_asgns:



            assigned_names.add(r['class_id'])



    except Exception:



        pass



    matched_classes = [c for c in DB['classes'] if c.get('name', '').replace('Grade ', '') in assigned_names or c.get('id') in assigned_names]



    # Synthesize any assigned classes that are not in DB['classes']



    matched_ids = {c.get('id') for c in matched_classes} | {c.get('name', '').replace('Grade ', '') for c in matched_classes}



    for a in teacher.get('assignments', []):



        ac_code = (a.get('class') or '').replace('Grade ', '').strip()



        ac_id = a.get('class_id') or f"cls-{ac_code.lower()}"



        if ac_code and ac_code not in matched_ids and ac_id not in matched_ids:



            matched_classes.append({



                'id': ac_id,



                'name': f"Grade {ac_code}",



                'grade': a.get('grade', '').replace('Grade ', '') or '12',



                'room': 'Room ' + ac_code,



                'capacity': 30,



                'department': a.get('department', teacher.get('department', 'General Studies'))



            })



            matched_ids.add(ac_code)



            matched_ids.add(ac_id)



    return teacher, matched_classes, teacher_name







@app.route('/api/teacher/me', methods=['GET'])



def get_teacher_me():



    # Only an authenticated teacher may read a teacher identity. There is no



    # anonymous or cross-role fallback: an unauthenticated caller, a student or



    # a parent must never receive any teacher's record.



    user, error = _academic_require(('teacher',))



    if error:



        return error



    teacher, classes_list, _teacher_name = _teacher_scope(user)



    if not teacher:



        return _academic_error('NOT_FOUND', 'No teacher record is linked to this account.', 404)



    return jsonify({



        'data': {



            'teacher': teacher,



            'user': user,



            'classes': classes_list,



            'subjects': teacher.get('subjects') or []



        }



    })



@app.route('/api/teacher/classes', methods=['GET'])



def get_teacher_classes():



    # Class lists are staff-only. Students and parents must never receive the

    # school-wide class catalogue from a teacher endpoint.



    user, error = _academic_require(('teacher', 'admin', 'principal'))



    if error: return error



    classes_list = DB['classes']



    teacher_name = ''



    if user['role'] == 'teacher':



        _teacher, classes_list, teacher_name = _teacher_scope(user)



        if not _teacher:



            return jsonify({'data': [], 'meta': {'total': 0}})

    enriched = []
    for c in classes_list:
        cid = c['id']
        c_code = c.get('name','').replace('Grade ','')
        c_students = [s for s in DB['students'] if s.get('class') == c_code or any(e.get('class') == c_code for e in s.get('enrollments', []))]
        asgns = [a for a in DB['assignments'] if a.get('classId') == cid]
        pending_subs = sum(len([s for s in a.get('submissions', []) if s.get('status') == 'submitted']) for a in asgns)

        enriched.append({
            **c,
            'studentCount': len(c_students) if c_students else c.get('studentCount', 28),
            'pendingSubmissions': pending_subs,
            'activeAssignments': len(asgns),
            'department': c.get('department') or 'General Studies',
            'isHomeroom': c.get('homeroomTeacher') == teacher_name
        })



    return jsonify({'data': enriched, 'meta': {'total': len(enriched)}})



@app.route('/api/teacher/classes/<class_id>/workspace', methods=['GET'])

def get_teacher_class_workspace(class_id):

    user, error = _academic_require(('teacher', 'admin', 'principal'))

    if error: return error

    if user['role'] == 'teacher' and not _teacher_can_class(user, class_id):

        return _academic_error('FORBIDDEN', 'You are not assigned to this class', 403)



    cls_obj = next((c for c in DB['classes'] if c.get('id') == class_id), None)

    if not cls_obj:

        return _academic_error('NOT_FOUND', 'Class not found', 404)



    cls_code = cls_obj.get('name', '').replace('Grade ', '')

    students = [s for s in DB['students'] if s.get('class') == cls_code]

    if not students:

        enr = ACADEMIC.query("SELECT student_id FROM enrollments WHERE class_id=?", (class_id,))

        s_ids = [r['student_id'] for r in enr]

        students = [_student(sid) for sid in s_ids if _student(sid)]

    if not students:

        # An empty class has an empty roster; never substitute an unrelated student.
        students = []



    # Assignments for this class

    asgns = [a for a in DB['assignments'] if a.get('classId') == class_id]



    # Submissions

    all_subs = []

    for a in asgns:

        for s in a.get('submissions', []):

            st_obj = _student(s.get('studentId'))

            all_subs.append({

                **s,

                'assignmentId': a['id'],

                'assignmentTitle': a['title'],

                'maxScore': a.get('maxScore', 100),

                'studentName': st_obj.get('name', s.get('studentId')) if st_obj else s.get('studentId')

            })



    # Lessons

    lessons = [l for l in DB.get('lessons', []) if l.get('classId') == class_id or l.get('class') == cls_obj.get('name')]

    if not lessons and DB.get('lessons'):

        lessons = [DB['lessons'][0]]



    # Gradebook completion

    grades_count = ACADEMIC.one(

        "SELECT COUNT(*) as n FROM grades g JOIN assessments a ON a.id=g.assessment_id WHERE a.class_id=?",

        (class_id,)

    )['n']



    pending_subs_count = sum(1 for s in all_subs if s.get('status') == 'submitted')



    # Only the signed-in teacher's own record decides homeroom status.
    teacher = next((t for t in DB['teachers'] if t.get('id') == user['id']), None)

    is_homeroom = bool(teacher) and cls_obj.get('homeroomTeacher') == teacher.get('name')



    workspace_data = {

        'class': {

            'id': cls_obj['id'],

            'name': cls_obj['name'],

            'grade': cls_obj.get('grade', '10'),

            'section': cls_obj.get('section', 'A'),

            'room': cls_obj.get('room', 'Room 302'),

            'campus': cls_obj.get('campus', 'Sensok'),

            'department': 'Mathematics & Sciences',

            'academicYear': '2025–2026',

            'semester': 'Semester 1 (Active)',

            'homeroomTeacher': cls_obj.get('homeroomTeacher', 'Dr. Sarah Jenkins'),

            'isHomeroom': is_homeroom,

            'enrolledCount': len(students),

        },

        'overview': {

            'enrolledStudents': len(students),

            'pendingSubmissions': pending_subs_count,

            'activeAssignments': len(asgns),

            'gradebookCompletion': 98 if grades_count > 0 else 85,

            'publishedLessons': len(lessons),

            'pendingActions': pending_subs_count

        },

        'students': students,

        'assignments': asgns,

        'submissions': all_subs,

        'lessons': lessons

    }

    return jsonify({'data': workspace_data})



@app.route('/api/teacher/classes/<class_id>/students', methods=['GET'])

def get_teacher_class_students(class_id):

    user, error = _academic_require(('teacher', 'admin', 'principal'))

    if error: return error

    if user['role'] == 'teacher' and not _teacher_can_class(user, class_id):

        return _academic_error('FORBIDDEN', 'You are not assigned to this class', 403)



    cls_obj = next((c for c in DB['classes'] if c.get('id') == class_id), None)

    if not cls_obj:

        return _academic_error('NOT_FOUND', 'Class not found', 404)



    cls_code = cls_obj.get('name', '').replace('Grade ', '')
    dept_id = cls_obj.get('department_id', '')
    dept_name = cls_obj.get('department', '')
    students = []
    seen = set()

    for s in DB.get('students', []):
        sid = s.get('id')
        enrs = s.get('enrollments') or []
        # Match primary class
        if s.get('class') == cls_code and (not dept_name or s.get('department') in (dept_name, dept_id, None)):
            if sid not in seen:
                students.append(s)
                seen.add(sid)
                continue
        # Match explicit enrollment in this class or department+class
        for e in enrs:
            if e.get('class_id') == class_id or (e.get('class') == cls_code and (not dept_name or e.get('department') in (dept_name, dept_id))):
                if sid not in seen:
                    students.append(s)
                    seen.add(sid)
                break

    # Also query SQLite enrollments table for active placements
    try:
        db_enrs = ACADEMIC.query("SELECT student_id FROM enrollments WHERE class_id = ? AND status = 'active'", (class_id,))
        for r in db_enrs:
            st = _student(r['student_id'])
            if st and st.get('id') not in seen:
                students.append(st)
                seen.add(st['id'])
    except Exception:
        pass

    # Context projection only: an English roster displays the English class.
    # Never mutate the student's legacy/general identity or enrollment keys.
    context = {'classId': class_id, 'label': ' — '.join(str(x) for x in (dept_name, cls_obj.get('name')) if x)}
    students = [dict(s, contextClass=context, **{'class': cls_code}) for s in students]

    return jsonify({'data': students, 'meta': {'total': len(students)}})



@app.route('/api/teacher/classes/<class_id>/submissions', methods=['GET'])

def get_teacher_class_submissions(class_id):

    user, error = _academic_require(('teacher', 'admin', 'principal'))

    if error: return error

    if user['role'] == 'teacher' and not _teacher_can_class(user, class_id):

        return _academic_error('FORBIDDEN', 'You are not assigned to this class', 403)



    asgns = [a for a in DB['assignments'] if a.get('classId') == class_id]

    all_subs = []

    for a in asgns:

        for s in a.get('submissions', []):

            st_obj = _student(s.get('studentId'))

            all_subs.append({

                **s,

                'assignmentId': a['id'],

                'assignmentTitle': a['title'],

                'maxScore': a.get('maxScore', 100),

                'studentName': st_obj.get('name', s.get('studentId')) if st_obj else s.get('studentId'),

                'dueDate': a.get('dueDate', a.get('due_date', '—'))

            })

    return jsonify({'data': all_subs, 'meta': {'total': len(all_subs)}})



@app.route('/api/teacher/exams', methods=['GET'])

def get_teacher_exams():

    """Compatibility alias: serves the persistent exam engine, not demo literals."""

    user, error = _academic_require(('teacher', 'admin', 'principal'))

    if error: return error

    return exam_management_api.list_simple_exams()



@app.route('/api/student/dashboard', methods=['GET'])

def get_student_dashboard():

    # Resolve the caller's identity: provisioned store accounts land on their
    # own student record; query param student_id allows direct inspection.
    user = _academic_user() or {}
    req_sid = request.args.get('student_id')
    student = None
    if req_sid:
        student = next((s for s in DB.get('students', []) if str(s.get('id')) == str(req_sid)), None)
    elif user.get('role') == 'student' and user.get('id'):
        student = next((s for s in DB.get('students', [])
                        if s.get('id') == user['id']), None)

    if student:

        cls_obj = next((c for c in DB.get('classes', [])
                        if (c.get('name') or '').replace('Grade ', '') == student.get('class')), None)

        return jsonify({

            'data': {

                'student': {

                    'id': student.get('id'),

                    'name': student.get('name'),

                    'grade': student.get('grade'),

                    'class': student.get('class'),

                    'class_id': cls_obj.get('id') if cls_obj else None,

                    'student_number': student.get('id'),

                    'gpa': student.get('gpa', 0),

                    'status': student.get('status', 'active'),

                    'enrollments': _student_enrollments_for(student.get('id'))

                },

                'user': user,

                'unreadNotifications': 2,

                'gpa': student.get('gpa', 0)

            }

        })

    return jsonify({

        'data': {

            'student': {

                'id': '2026-STD-0142',

                'name': 'Nrinphouneta Hok',

                'grade': 'Grade 10',

                'class': '10A',

                'class_id': 'cls-10a',

                'student_number': '2026-STD-0142',

                'gpa': 3.87,

                'status': 'active',

                'enrollments': [
                    {'department': 'English Department', 'grade': 'Grade 10', 'class': '10A', 'class_id': 'cls-10a', 'status': 'active', 'academic_year': '2025-26'},
                    {'department': 'Khmer Studies Department', 'grade': 'Grade 10', 'class': '10A', 'class_id': 'cls-khm-10a', 'status': 'active', 'academic_year': '2025-26'}
                ]

            },

            'user': AUTH_USERS['student@ngis.edu.kh'],

            'unreadNotifications': 2,

            'gpa': 3.87

        }

    })



# ══════════════════════════════════════════════════════════════════
# STUDENT PROFILE & AVATAR & ACTIVITY LOGS APIs
# ══════════════════════════════════════════════════════════════════

@app.route('/api/student/profile', methods=['GET', 'POST'])
def handle_student_profile():
    user, error = _academic_require()
    if error: return error
    student_id = request.args.get('student_id') or (user.get('id') if user.get('role') == 'student' else None)
    live_student = _student(student_id)
    if not live_student or not STUDENT_CLASSES.can_read(user, live_student):
        return _academic_error('FORBIDDEN', 'This student profile is outside your access scope.', 403)
    if request.method == 'POST' and not (STUDENT_CLASSES.can_change(user, live_student) or
            user.get('role') == 'student' and str(user.get('id')) == str(student_id)):
        return _academic_error('FORBIDDEN', 'You cannot change this student profile.', 403)
    students = _load_json_file(STUDENTS_OVERLAY_FILE, []) or []
    student = next((s for s in students if str(s.get('id')) == str(student_id)), None)
    if student is None:
        student = dict(live_student)
        students.append(student)

    if request.method == 'POST':
        payload = request.get_json(silent=True) or {}
        first_name = payload.get('firstName', '').strip()
        last_name = payload.get('lastName', '').strip()
        full_name = f"{first_name} {last_name}".strip()
        phone = payload.get('phone', '').strip()
        address = payload.get('address', '').strip()
        dob = payload.get('dob', '').strip()
        gender = payload.get('gender', '').strip()
        
        if student:
            if full_name:
                student['name'] = full_name
            if phone:
                student['phone'] = phone
            if address:
                student['address'] = address
            if dob:
                student['dob'] = dob
            if gender:
                student['gender'] = 'F' if gender.lower().startswith('f') else 'M'
            
            try:
                with open(STUDENTS_OVERLAY_FILE, 'w', encoding='utf-8') as f:
                    json.dump(students, f, indent=2, ensure_ascii=False)
            except Exception as e:
                print(f"Error saving students_overlay: {e}")
        
        live_student.update(student)

        try:
            ACADEMIC.audit(
                actor_id=student_id,
                actor_role='student',
                action='PROFILE_INFO_UPDATED',
                entity_type='student_profile',
                entity_id=student_id,
                reason='Student updated personal contact records',
                details={'phone': phone, 'address': address, 'name': full_name or (student.get('name') if student else '')}
            )
        except Exception as e:
            print(f"Audit log error: {e}")
            
        return jsonify({
            'success': True,
            'message': 'Personal profile details updated successfully.',
            'student': student
        })
        
    return jsonify({'success': True, 'student': student})



@app.route('/api/student/profile/avatar', methods=['POST', 'DELETE'])
def handle_student_avatar():
    user, error = _academic_require(('student',))
    if error:
        return error
    # The query parameter is a legacy client value, never an identity source.
    # Bind avatar writes and resets to the authenticated student's own record.
    student_id = str(user.get('id') or '')
    if not student_id:
        return jsonify({'success': False, 'error': 'Student identity is unavailable.'}), 403
    
    upload_dir = os.path.join(ROOT, 'assets', 'uploads', 'avatars')
    os.makedirs(upload_dir, exist_ok=True)
    
    default_avatar = '/assets/images/dashboard-student-portrait.jpg'
    
    if request.method == 'DELETE':
        students = _load_json_file(STUDENTS_OVERLAY_FILE, []) or []
        for s in students:
            if str(s.get('id')) == str(student_id):
                s['avatar'] = default_avatar
                break
        try:
            with open(STUDENTS_OVERLAY_FILE, 'w', encoding='utf-8') as f:
                json.dump(students, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error updating avatar in students_overlay: {e}")
            
        try:
            ACADEMIC.audit(
                actor_id=student_id,
                actor_role='student',
                action='PROFILE_PICTURE_REMOVED',
                entity_type='student_profile',
                entity_id=student_id,
                reason='Student removed profile photo and restored default avatar',
                details={'avatarUrl': default_avatar}
            )
        except Exception as e:
            print(f"Audit log error: {e}")
            
        return jsonify({
            'success': True,
            'avatarUrl': default_avatar,
            'message': 'Profile picture reset to default.'
        })

    # POST: Upload or Crop Save
    file_bytes = None
    ext = 'png'
    
    if 'file' in request.files:
        uploaded_file = request.files['file']
        if not uploaded_file or not uploaded_file.filename:
            return jsonify({'success': False, 'error': 'No file selected.'}), 400
        
        orig_name = uploaded_file.filename.lower()
        if '.' in orig_name:
            ext = orig_name.rsplit('.', 1)[1]
        if ext not in ('png', 'jpg', 'jpeg', 'webp'):
            return jsonify({'success': False, 'error': 'Unsupported format. Use JPG, PNG, or WebP.'}), 400
        
        file_bytes = uploaded_file.read()
    else:
        payload = request.get_json(silent=True) or {}
        b64_data = payload.get('avatarBase64', '')
        if b64_data:
            if ',' in b64_data:
                header, b64_str = b64_data.split(',', 1)
                if 'image/webp' in header:
                    ext = 'webp'
                elif 'image/jpeg' in header or 'image/jpg' in header:
                    ext = 'jpg'
                else:
                    ext = 'png'
            else:
                b64_str = b64_data
            try:
                import base64
                file_bytes = base64.b64decode(b64_str)
            except Exception as e:
                return jsonify({'success': False, 'error': f'Invalid base64 image data: {e}'}), 400

    if not file_bytes:
        return jsonify({'success': False, 'error': 'No image data provided.'}), 400
        
    if len(file_bytes) > 5 * 1024 * 1024:
        return jsonify({'success': False, 'error': 'File exceeds maximum size limit of 5MB.'}), 400

    import time
    ts = int(time.time())
    safe_sid = re.sub(r'[^a-zA-Z0-9_-]', '_', student_id)
    filename = f"avatar_{safe_sid}_{ts}.{ext}"
    dest_path = os.path.join(upload_dir, filename)
    
    with open(dest_path, 'wb') as f:
        f.write(file_bytes)
        
    avatar_url = f"/assets/uploads/avatars/{filename}"
    
    students = _load_json_file(STUDENTS_OVERLAY_FILE, []) or []
    for s in students:
        if str(s.get('id')) == str(student_id):
            s['avatar'] = avatar_url
            break
    try:
        with open(STUDENTS_OVERLAY_FILE, 'w', encoding='utf-8') as f:
            json.dump(students, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving avatar to students_overlay: {e}")
        
    try:
        ACADEMIC.audit(
            actor_id=student_id,
            actor_role='student',
            action='PROFILE_PICTURE_UPDATED',
            entity_type='student_profile',
            entity_id=student_id,
            reason='Student updated profile photo via crop editor',
            details={'avatarUrl': avatar_url, 'size': len(file_bytes), 'format': ext}
        )
    except Exception as e:
        print(f"Audit log error: {e}")

    return jsonify({
        'success': True,
        'avatarUrl': avatar_url,
        'message': 'Profile picture updated successfully.'
    })


@app.route('/api/student/profile/activity-logs', methods=['GET'])
def get_student_activity_logs():
    user, error = _academic_require(('student',))
    if error:
        return error

    # The authenticated identity is the only scope. Retain the legacy query
    # parameter for compatibility, but never use it to select a student's data.
    student_id = str(user.get('id') or '')
    if not student_id:
        return jsonify({'success': False, 'error': 'Student identity is unavailable.'}), 401

    action_meta = {
        'PROFILE_PICTURE_UPDATED': {'title': 'Profile photo changed', 'category': 'profile', 'icon': 'image', 'details': 'Updated profile photo'},
        'PROFILE_PICTURE_REMOVED': {'title': 'Profile photo removed', 'category': 'profile', 'icon': 'delete', 'details': 'Restored the default profile photo'},
        'PROFILE_INFO_UPDATED': {'title': 'Profile information updated', 'category': 'profile', 'icon': 'edit', 'details': 'Updated personal profile information'},
        'STUDENT_LOGIN': {'title': 'Account login', 'category': 'auth', 'icon': 'key', 'details': 'Signed in to NGIS'},
        'ASSIGNMENT_SUBMITTED': {'title': 'Assignment submitted', 'category': 'academic', 'icon': 'documents', 'details': 'Submitted an assignment'},
        'FILE_UPLOADED': {'title': 'File uploaded', 'category': 'academic', 'icon': 'download', 'details': 'Uploaded a file'},
        'SERVICE_REQUEST_SUBMITTED': {'title': 'Service request submitted', 'category': 'service', 'icon': 'help', 'details': 'Submitted a student service request'},
        'DOCUMENT_DOWNLOADED': {'title': 'Academic document downloaded', 'category': 'academic', 'icon': 'download', 'details': 'Downloaded an academic document'}
    }
    category_filter = request.args.get('category', '').strip().lower()
    allowed_actions = [action for action, meta in action_meta.items()
                       if not category_filter or category_filter == 'all' or
                       meta['category'] == category_filter]
    if not allowed_actions:
        allowed_actions = []

    try:
        limit = min(50, max(1, int(request.args.get('limit', 10))))
    except Exception:
        limit = 10
    try:
        offset = max(0, int(request.args.get('offset', 0)))
    except Exception:
        offset = 0
    date_filter = request.args.get('date', '').strip()

    try:
        conn = sqlite3.connect(ACADEMIC.DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        if not allowed_actions:
            total_count, rows = 0, []
        else:
            action_placeholders = ','.join('?' for _ in allowed_actions)
            where_clauses = [
                'actor_id = ?',
                "lower(actor_role) = 'student'",
                f'action IN ({action_placeholders})'
            ]
            params = [student_id] + allowed_actions
            if date_filter:
                where_clauses.append('created_at LIKE ?')
                params.append(date_filter + '%')
            where_sql = ' AND '.join(where_clauses)
            c.execute(f'SELECT COUNT(*) FROM audit_events WHERE {where_sql}', params)
            total_count = c.fetchone()[0]
            c.execute(
                f'SELECT id, action, created_at FROM audit_events WHERE {where_sql} '
                'ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?',
                params + [limit, offset]
            )
            rows = c.fetchall()
        conn.close()
    except Exception:
        try:
            conn.close()
        except Exception:
            pass
        app.logger.exception('Unable to read the authenticated student activity timeline')
        return jsonify({'success': False, 'error': 'Activity history is temporarily unavailable.'}), 500

    formatted_logs = []
    for row in rows:
        action = row['action']
        meta = action_meta.get(action)
        if not meta:
            continue
        dt_str = row['created_at'] or ''
        formatted_logs.append({
            'id': row['id'],
            'action': action,
            'title': meta['title'],
            'category': meta['category'],
            'icon': meta['icon'],
            'details': meta['details'],
            'timestamp': dt_str,
            'date': dt_str[:10] if len(dt_str) >= 10 else '',
            'time': dt_str[11:16] if len(dt_str) >= 16 else ''
        })

    response = jsonify({
        'success': True,
        'total': total_count,
        'offset': offset,
        'limit': limit,
        'logs': formatted_logs
    })
    response.headers['Cache-Control'] = 'no-store'
    return response


# ── LESSONS MANAGEMENT API ──

from lesson_management_api import install as install_lessons
install_lessons(app, DB, _academic_user, _teacher_can_class, ROOT, query=ACADEMIC.query)


# ── ASSIGNMENTS MANAGEMENT API ──

# ── Undo-safe pending grade operations (Telegram-style Undo window) ──
# The grade is NOT applied when the teacher saves: a pending operation is
# recorded with a finalize timestamp. Undo cancels it; expiry finalizes it.
# Lazy finalization on every assignment read guarantees the grade lands even
# when the browser is closed or refreshed mid-countdown.

GRADE_UNDO_WINDOW_SECONDS = 5
GRADE_UNDO_GRACE_SECONDS = 2

def _process_due_grade_ops():
    """Finalize any pending grade operations whose Undo window has expired."""
    now = time.time()
    changed = False
    for op in DB['pending_grade_ops']:
        if op.get('status') == 'pending' and now >= op.get('finalize_at', 0):
            _apply_pending_grade_op(op)
            changed = True
    return changed

def _apply_pending_grade_op(op):
    asgn = next((a for a in DB['assignments'] if str(a['id']) == str(op.get('assignmentId'))), None)
    if not asgn:
        op['status'] = 'lost'
        return
    sub = next((s for s in asgn.setdefault('submissions', []) if s.get('studentId') == op.get('studentId')), None)
    if sub:
        sub['score'] = op.get('score')
        sub['feedback'] = op.get('feedback')
        sub['status'] = 'graded'
        sub['gradedAt'] = datetime.now().isoformat()
    else:
        st_obj = next((s for s in DB['students'] if s['id'] == op.get('studentId')), None)
        asgn['submissions'].append({
            'studentId': op.get('studentId'),
            'studentName': st_obj['name'] if st_obj else 'Student',
            'submittedAt': datetime.now().isoformat(),
            'fileName': 'submission.pdf',
            'score': op.get('score'),
            'feedback': op.get('feedback'),
            'status': 'graded',
            'gradedAt': datetime.now().isoformat()
        })
    op['status'] = 'finalized'
    op['finalizedAt'] = datetime.now().isoformat()
    try:
        ACADEMIC.audit(op.get('actorId', 'system'), op.get('actorRole', 'teacher'), 'GRADE_FINALIZED',
                       'assignment', op.get('assignmentId'), '',
                       {'studentId': op.get('studentId'), 'score': op.get('score'), 'opId': op.get('id')})
    except Exception:
        pass

def _find_grade_op(asgn_id, op_id):
    return next((o for o in DB['pending_grade_ops']
                 if o.get('id') == op_id and str(o.get('assignmentId')) == str(asgn_id)), None)

@app.route('/api/assignments/<asgn_id>/grade/pending', methods=['POST'])

def grade_assignment_pending(asgn_id):

    _process_due_grade_ops()

    data = request.get_json(silent=True) or {}

    student_id = data.get('studentId', '')

    score = data.get('score', 0)

    feedback = data.get('feedback', '')

    asgn = next((a for a in DB['assignments'] if str(a['id']) == str(asgn_id)), None)

    if not asgn:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Assignment not found'}}), 404

    # Duplicate-submission guard: only one active pending operation per student/assignment.
    active = next((o for o in DB['pending_grade_ops']
                   if o.get('status') == 'pending'
                   and str(o.get('assignmentId')) == str(asgn_id)
                   and o.get('studentId') == student_id), None)
    if active:
        return jsonify({'error': {'code': 'OPERATION_IN_FLIGHT', 'message': 'A grade save for this student is already in progress. Try again in a few seconds.'}}), 409

    sub = next((s for s in asgn.get('submissions', []) if s.get('studentId') == student_id), None)
    prev = ({'score': sub.get('score'), 'feedback': sub.get('feedback'), 'status': sub.get('status')}
            if sub else None)

    op = {
        'id': 'gop-' + uuid.uuid4().hex[:10],
        'assignmentId': asgn_id,
        'studentId': student_id,
        'score': score,
        'feedback': feedback,
        'prev': prev,
        'created_at': datetime.now().isoformat(),
        'finalize_at': time.time() + GRADE_UNDO_WINDOW_SECONDS,
        'status': 'pending',
        'actorId': data.get('actorId', 'teacher-demo'),
        'actorRole': data.get('actorRole', 'teacher')
    }
    DB['pending_grade_ops'].append(op)
    try:
        ACADEMIC.audit(op['actorId'], op['actorRole'], 'GRADE_PENDING',
                       'assignment', asgn_id, '',
                       {'studentId': student_id, 'score': score, 'opId': op['id']})
    except Exception:
        pass

    return jsonify({
        'data': {
            'opId': op['id'],
            'finalizeAt': datetime.fromtimestamp(op['finalize_at']).isoformat(),
            'undoWindowSeconds': GRADE_UNDO_WINDOW_SECONDS,
            'previous': prev
        },
        'message': 'Grade saved and pending finalization. Undo available for 5 seconds.'
    }), 202

@app.route('/api/assignments/<asgn_id>/grade/<op_id>/undo', methods=['POST'])

def grade_assignment_undo(asgn_id, op_id):

    _process_due_grade_ops()

    op = _find_grade_op(asgn_id, op_id)

    if not op:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Undo window expired. Edit the grade through the Graded filter.'}}), 404

    if op.get('status') == 'finalized':

        return jsonify({'error': {'code': 'ALREADY_FINALIZED', 'message': 'The Undo window has expired. Edit the grade through the Graded filter.'}}), 409

    if op.get('status') == 'undone':

        return jsonify({'error': {'code': 'ALREADY_UNDONE', 'message': 'This grade save was already undone.'}}), 409

    if time.time() > op.get('finalize_at', 0) + GRADE_UNDO_GRACE_SECONDS:

        # Grace period elapsed — treat as expired and finalize for safety.
        _apply_pending_grade_op(op)

        return jsonify({'error': {'code': 'ALREADY_FINALIZED', 'message': 'The Undo window has expired. Edit the grade through the Graded filter.'}}), 409

    op['status'] = 'undone'
    op['undoneAt'] = datetime.now().isoformat()
    try:
        ACADEMIC.audit(op.get('actorId', 'teacher-demo'), op.get('actorRole', 'teacher'), 'GRADE_UNDONE',
                       'assignment', asgn_id, '', {'studentId': op.get('studentId'), 'opId': op_id})
    except Exception:
        pass

    return jsonify({'data': {'opId': op_id, 'previous': op.get('prev'), 'restored': True},
                    'message': 'Grade save cancelled. Previous values remain in effect.'})

@app.route('/api/assignments/<asgn_id>/grade/<op_id>/finalize', methods=['POST'])

def grade_assignment_finalize(asgn_id, op_id):

    op = _find_grade_op(asgn_id, op_id)

    if not op:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Operation not found'}}), 404

    if op.get('status') == 'undone':

        return jsonify({'data': {'opId': op_id, 'finalized': False, 'undone': True}})

    if op.get('status') == 'pending':

        _apply_pending_grade_op(op)

    return jsonify({'data': {'opId': op_id, 'finalized': op.get('status') == 'finalized'}})

@app.route('/api/assignments', methods=['GET', 'POST'])

def handle_assignments():

    if request.method == 'POST':

        data = request.get_json(silent=True) or {}

        title = data.get('title')

        if not title:

            return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'Title is required'}}), 400



        class_id = data.get('classId', 'cls-10a')

        class_obj = next((c for c in DB['classes'] if c['id'] == class_id), None)

        class_name = class_obj['name'] if class_obj else 'Grade 10A'



        new_item = {

            'id': f"asgn-{len(DB['assignments']) + 1:03d}",

            'title': title.strip(),

            'description': data.get('description', ''),

            'subjectId': data.get('subjectId', 'subj-math'),

            'subject_name': data.get('subject_name') or 'Advanced Mathematics',

            'classId': class_id,

            'class_name': class_name,

            'teacher_id': data.get('teacher_id', 'TCH-2024-042'),

            'teacher_name': data.get('teacher_name', 'Dr. Sarah Jenkins'),

            'dueDate': data.get('dueDate', '2026-07-28'),

            'due_date': data.get('dueDate', '2026-07-28'),

            'maxScore': int(data.get('maxScore', 100)),

            'max_score': int(data.get('maxScore', 100)),

            'status': data.get('status', 'published'),

            'submissions': []

        }

        DB['assignments'].insert(0, new_item)

        return jsonify({'data': new_item, 'message': 'Assignment created successfully'}), 201



    class_id = request.args.get('classId')

    teacher_id = request.args.get('teacherId')

    # Lazy finalization: apply expired Undo-window grade operations before reading.
    _process_due_grade_ops()

    items = list(DB['assignments'])

    if class_id:

        items = [a for a in items if a.get('classId') == class_id]

    if teacher_id:

        items = [a for a in items if a.get('teacher_id') == teacher_id]

        

    return jsonify({'data': items, 'meta': {'total': len(items)}})



@app.route('/api/assignments/<asgn_id>/grade', methods=['POST'])

def grade_assignment(asgn_id):

    data = request.get_json(silent=True) or {}

    student_id = data.get('studentId', '')

    score = data.get('score', 0)

    feedback = data.get('feedback', '')

    

    asgn = next((a for a in DB['assignments'] if str(a['id']) == str(asgn_id)), None)

    if not asgn:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Assignment not found'}}), 404

    

    sub = next((s for s in asgn.setdefault('submissions', []) if s.get('studentId') == student_id), None)

    if not sub:

        st_obj = next((s for s in DB['students'] if s['id'] == student_id), None)

        sub = {

            'studentId': student_id,

            'studentName': st_obj['name'] if st_obj else 'Student',

            'submittedAt': datetime.now().isoformat(),

            'fileName': 'submission.pdf'

        }

        asgn['submissions'].append(sub)

        

    sub['score'] = score

    sub['feedback'] = feedback

    sub['status'] = 'graded'

    sub['gradedAt'] = datetime.now().isoformat()

    

    return jsonify({'data': sub, 'message': 'Grade and feedback saved successfully'})



@app.route('/api/assignments/<asgn_id>/submit', methods=['POST'])

def submit_assignment(asgn_id):

    data = request.get_json(silent=True) or {}

    student_id = data.get('studentId', '2026-STD-0142')

    student_name = data.get('studentName', 'Nrinphouneta Hok')

    file_name = data.get('fileName', 'coursework.pdf')

    

    asgn = next((a for a in DB['assignments'] if str(a['id']) == str(asgn_id)), None)

    if not asgn:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Assignment not found'}}), 404

        

    sub = next((s for s in asgn.setdefault('submissions', []) if s.get('studentId') == student_id), None)

    if not sub:

        sub = {

            'studentId': student_id,

            'studentName': student_name,

            'fileName': file_name,

            'submittedAt': datetime.now().isoformat(),

            'status': 'submitted'

        }

        asgn['submissions'].append(sub)

    else:

        sub['fileName'] = file_name

        sub['submittedAt'] = datetime.now().isoformat()

        sub['status'] = 'submitted'

        

    return jsonify({'data': sub, 'message': 'Assignment submitted successfully'}), 201



# ── CLASSES API ──

@app.route('/api/classes', methods=['GET', 'POST'])
def get_classes():
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        name = (data.get('name') or '').strip()
        grade = str(data.get('grade') or '').strip()
        section = str(data.get('section') or '').strip()
        if not name and grade and section:
            name = 'Grade ' + grade + section
        if not name:
            return jsonify({'error': {'code': 'BAD_REQUEST', 'message': 'Class name is required'}}), 400
        raw_id = str(data.get('id') or ('cls-' + (grade + section).lower() if grade or section else '')).strip().lower().replace(' ', '-')
        if not raw_id or raw_id == 'cls-':
            raw_id = 'cls-' + str(len(DB['classes']) + 1)
        if any(str(c.get('id', '')).lower() == raw_id for c in DB['classes']):
            return jsonify({'error': {'code': 'DUPLICATE', 'message': 'Class already exists'}}), 409
        item = {
            'id': raw_id,
            'name': name,
            'grade': grade or (name.replace('Grade ', '')[:2]),
            'section': section or (name.replace('Grade ', '')[2:] if name.startswith('Grade ') else ''),
            'homeroomTeacher': data.get('homeroomTeacher', ''),
            'room': data.get('room', ''),
            'studentCount': int(data.get('studentCount') or 0),
            'campus': data.get('campus', 'Sensok'),
            'department': data.get('department', ''),
            'status': data.get('status', 'active')
        }
        DB['classes'].append(item)
        return jsonify({'status': 'success', 'message': 'Class created successfully', 'data': item}), 201
    return jsonify({'data': DB['classes'], 'meta': {'total': len(DB['classes'])}})



# ── RETIRED ATTENDANCE API ──
@app.route('/api/attendance', methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
def handle_attendance_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


# ── GRADES API ──

@app.route('/api/grades', methods=['GET', 'POST'])

def handle_grades():

    if request.method == 'POST':

        data = request.get_json(silent=True) or {}

        student_id = data.get('studentId')

        subject = data.get('subject', 'Advanced Mathematics')

        score = int(data.get('score', 85))

        grade = 'A' if score >= 90 else ('B+' if score >= 85 else ('B' if score >= 80 else ('C+' if score >= 75 else 'C')))

        

        entry = {

            'studentId': student_id,

            'studentName': data.get('studentName', 'Student'),

            'subject': subject,

            'score': score,

            'grade': grade,

            'term': data.get('term', 'Term 2'),

            'teacher': data.get('teacher', 'Dr. Sarah Jenkins')

        }

        DB['grades'].append(entry)

        return jsonify({'data': entry, 'message': 'Grade recorded successfully'}), 201



    student_id = request.args.get('studentId')

    if student_id:

        items = [g for g in DB['grades'] if g.get('studentId') == student_id]

        return jsonify({'data': items, 'meta': {'total': len(items)}})



    return jsonify({'data': DB['grades'], 'meta': {'total': len(DB['grades'])}})



# ════════════════════════════════════════════════════════════════════

# PRINCIPAL CENTRAL MANAGEMENT & OVERSIGHT API LAYER

# ════════════════════════════════════════════════════════════════════

# Every item in this layer is derived from live records: the SQLite

# academic store (grade workflow + audit_events), the persisted

# transcript and service-request files, and the school rosters. The

# rosters are persisted through overlay JSON files so Principal edits

# survive server restarts. Decisions update the original records,

# notify the submitter, and write a durable audit trail.



# ── DESIGN / DEMO MODE FLAG ────────────────────────────────────

# When True, every /api/principal/* route reads and writes ONLY the

# in-memory PRINCIPAL_DEMO_STATE fixtures below. No SQLite queries,

# no overlay file writes, no notifications to real student/teacher

# accounts. Flip to False to reconnect the layer to the live store.

PRINCIPAL_DEMO_MODE = False



SERVICE_REQUESTS_FILE = os.path.join(ROOT, 'data', 'service_requests.json')

STUDENTS_OVERLAY_FILE = os.path.join(ROOT, 'data', 'students_overlay.json')



def _load_json_file(path, default=None):

    if not os.path.exists(path):

        return default

    try:

        with open(path, 'r', encoding='utf-8') as f:

            return json.load(f)

    except Exception as exc:

        print(f"Error loading {path}: {exc}")

        return default



def _write_json_file(path, payload):

    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, 'w', encoding='utf-8') as f:

        json.dump(payload, f, indent=2, ensure_ascii=False)



def _persist_service_requests():

    if PRINCIPAL_DEMO_MODE:

        return  # design mode: never touch disk

    _write_json_file(SERVICE_REQUESTS_FILE, DB['serviceRequests'])



def _persist_students():

    if PRINCIPAL_DEMO_MODE:

        return  # design mode: never touch disk

    _write_json_file(STUDENTS_OVERLAY_FILE, DB['students'])



# ── ACCOUNT SETTINGS (authenticated self-service layer) ──────────────────

ACCOUNT_OVERRIDES_FILE = os.path.join(ROOT, 'data', 'account_overrides.json')
ACCOUNT_PREFERENCE_DEFAULTS = {
    'assignments': True,
    'academicUpdates': True,
    'announcements': True
}
ACCOUNT_PREFERENCE_KEYS = tuple(ACCOUNT_PREFERENCE_DEFAULTS)


def _load_account_overrides():
    data = _load_json_file(ACCOUNT_OVERRIDES_FILE, {})
    return data if isinstance(data, dict) else {}


def _save_account_overrides(data):
    _write_json_file(ACCOUNT_OVERRIDES_FILE, data)


def _account_key(user):
    return '%s:%s' % (user.get('role') or '', user.get('id') or user.get('email') or '')


def _account_override(user):
    return _load_account_overrides().get(_account_key(user), {}) or {}


def _account_preferences(user):
    saved = _account_override(user).get('preferences') or {}
    result = {}
    for key, default in ACCOUNT_PREFERENCE_DEFAULTS.items():
        value = saved.get(key, default)
        result[key] = value if isinstance(value, bool) else default
    return result


def _account_store_entry(user):
    try:
        from user_management_api import _store
        ident = (user.get('email') or '').strip().lower()
        return next((a for a in _store().get('accounts', [])
                     if (a.get('username') or '').lower() == ident or
                     (a.get('email') or '').lower() == ident), None)
    except Exception:
        return None


def _account_password_available(user):
    account = _account_store_entry(user)
    return bool((account and account.get('password_hash')) or
                (user.get('email') or '').lower() in AUTH_USERS)


def _account_field(key, label, value, component=None):
    field = {'key': key, 'label': label, 'value': value if value not in (None, '') else ''}
    if component:
        field['component'] = component
    return field


def _account_profile_payload(user):
    role = user.get('role')
    override = _account_override(user)
    key = _account_key(user)
    prefs = _account_preferences(user)
    security = {
        'changePasswordAvailable': _account_password_available(user),
        'twoFactorAvailable': False
    }

    if role == 'student':
        sid = str(user.get('id') or '')
        live = _student(sid) or {}
        overlay = next((s for s in (_load_json_file(STUDENTS_OVERLAY_FILE, []) or [])
                        if str(s.get('id')) == sid), {})
        record = dict(live)
        record.update(overlay)
        try:
            classes = STUDENT_CLASSES.resolve(sid, user)
        except Exception:
            classes = {}
        main = classes.get('mainClass') or {}
        others = classes.get('additionalClasses') or []
        fields = [
            _account_field('fullName', 'Full Name', record.get('name') or user.get('firstName', '') + ' ' + user.get('lastName', '')),
            _account_field('email', 'Email', record.get('email') or user.get('email')),
            _account_field('dateOfBirth', 'Date of Birth', record.get('dob')),
            _account_field('campus', 'Campus', record.get('campus')),
            _account_field('mainClass', 'Main Class', classes.get('mainClassLabel'), 'studentClasses'),
            _account_field('department', 'Academic Department', main.get('department')),
            _account_field('otherClasses', 'Other Classes', str(len(others)) if others else '', 'studentClasses'),
            _account_field('status', 'Enrollment Status', record.get('status'))
        ]
        editable = ['phone', 'address', 'dob', 'gender']
        values = {
            'phone': record.get('phone', ''), 'address': record.get('address', ''),
            'dob': record.get('dob', ''), 'gender': record.get('gender', '')
        }
        # The account override is the current profile-photo source. Before this
        # feature existed, student uploads were stored on the Student record, so
        # preserve that canonical record photo ahead of the auth-user placeholder.
        avatar = (override.get('avatarUrl') or record.get('avatar') or
                  user.get('avatar') or '/assets/images/dashboard-student-portrait.jpg')
        status = record.get('status', '')
    else:
        # Official teacher information is owned by the school administration.
        # It is read straight from the authoritative teacher record: nothing a
        # teacher submits (phone override or uploaded photo) can replace it.
        teacher = next((t for t in DB.get('teachers', [])
                        if t.get('id') == user.get('id') or t.get('email') == user.get('email')), None) or {}
        assigned = set(str(x) for x in teacher.get('classes', []))
        campus = ''
        for cls in DB.get('classes', []):
            section = str(cls.get('section') or '')
            name = str(cls.get('name') or '').replace('Grade ', '').strip()
            if cls.get('homeroomTeacher') == teacher.get('name') or section in assigned or name in assigned:
                campus = cls.get('campus') or ''
                if campus:
                    break
        fields = [
            _account_field('fullName', 'Full Name', teacher.get('name') or user.get('firstName', '') + ' ' + user.get('lastName', '')),
            _account_field('email', 'School Email', user.get('email') or teacher.get('email')),
            _account_field('phone', 'Phone', teacher.get('phone', '')),
            _account_field('campus', 'Campus', campus),
            _account_field('department', 'Department', teacher.get('department')),
            _account_field('position', 'Position', user.get('title') or teacher.get('position')),
            _account_field('qualifications', 'Qualifications', teacher.get('qualifications')),
            _account_field('dateJoined', 'Joining Date', teacher.get('dateJoined') or teacher.get('date_joined')),
            _account_field('classes', 'Assigned Classes', ', '.join(teacher.get('classes') or [])),
            _account_field('subjects', 'Assigned Subjects', ', '.join(teacher.get('subjects') or []))
        ]
        editable = []
        values = {}
        avatar = teacher.get('avatar') or user.get('avatar') or ''
        status = teacher.get('status', '')

    can_change_photo = role == 'student'
    return {
        'role': role,
        'accountKey': key,
        'avatarUrl': avatar,
        'status': status,
        'fields': fields,
        'editableFields': editable,
        'canChangePhoto': can_change_photo,
        'readOnlyNotice': ('' if editable or can_change_photo
                           else 'Official profile information is managed by the school administration.'),
        'values': values,
        'preferences': prefs,
        'security': security
    }


def _account_error(message, status=400):
    return jsonify({'success': False, 'error': message}), status


@app.route('/api/account/me', methods=['GET'])
def account_me():
    user, error = _academic_require(('student', 'teacher'))
    if error:
        return error
    return jsonify({'success': True, 'data': _account_profile_payload(user)})


@app.route('/api/account/profile', methods=['POST'])
def account_update_profile():
    user, error = _academic_require(('student', 'teacher'))
    if error:
        return error
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return _account_error('Invalid profile payload.')
    role = user.get('role')
    # Field allowlist per role. Teachers have none: every official teacher
    # field is managed by the school administration, so any attempted change
    # is refused rather than silently ignored.
    allowed = {'phone', 'address', 'dob', 'gender'} if role == 'student' else set()
    supplied = [k for k in payload if isinstance(payload, dict)]
    changes = {}
    for field in allowed:
        if field not in payload:
            continue
        value = payload[field]
        if value is None:
            value = ''
        if not isinstance(value, str) or len(value) > 500:
            return _account_error('Invalid value for ' + field + '.', 422)
        changes[field] = value.strip()
    if not changes:
        if role == 'teacher' and supplied:
            return _account_error('Official profile information is managed by the school administration.', 403)
        return _account_error('No supported profile fields were provided.')

    if role == 'student':
        sid = str(user.get('id') or '')
        if not _student(sid):
            return _account_error('Student profile not found.', 404)
        students = _load_json_file(STUDENTS_OVERLAY_FILE, []) or []
        record = next((s for s in students if str(s.get('id')) == sid), None)
        if record is None:
            record = dict(_student(sid))
            students.append(record)
        record.update(changes)
        _write_json_file(STUDENTS_OVERLAY_FILE, students)
        live = _student(sid)
        if live:
            live.update(changes)
    else:
        # Unreachable for teachers today (their allowlist is empty); kept as a
        # guarded path so a future non-official preference field stays isolated
        # from the authoritative teacher record.
        overrides = _load_account_overrides()
        key = _account_key(user)
        entry = overrides.setdefault(key, {})
        entry.update(changes)
        _save_account_overrides(overrides)

    try:
        ACADEMIC.audit(
            actor_id=user.get('id'), actor_role=role, action='ACCOUNT_PROFILE_UPDATED',
            entity_type='account_profile', entity_id=user.get('id'),
            reason='Self-service account profile update',
            details={'fields': sorted(changes)}
        )
    except Exception:
        pass
    return jsonify({'success': True, 'data': _account_profile_payload(user)})


@app.route('/api/account/preferences', methods=['POST'])
def account_update_preferences():
    user, error = _academic_require(('student', 'teacher'))
    if error:
        return error
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return _account_error('Invalid preference payload.')
    updates = {}
    for key, value in payload.items():
        if key not in ACCOUNT_PREFERENCE_KEYS:
            continue
        if not isinstance(value, bool):
            return _account_error('Invalid value for ' + key + '.', 422)
        updates[key] = value
    if not updates:
        return _account_error('No supported preferences were provided.')
    overrides = _load_account_overrides()
    key = _account_key(user)
    entry = overrides.setdefault(key, {})
    prefs = dict(ACCOUNT_PREFERENCE_DEFAULTS)
    prefs.update(entry.get('preferences') or {})
    prefs.update(updates)
    entry['preferences'] = prefs
    _save_account_overrides(overrides)
    return jsonify({'success': True, 'data': _account_preferences(user)})


@app.route('/api/account/avatar', methods=['POST', 'DELETE'])
def account_avatar():
    user, error = _academic_require(('student', 'teacher'))
    if error:
        return error
    overrides = _load_account_overrides()
    key = _account_key(user)
    entry = overrides.setdefault(key, {})

    if request.method == 'DELETE':
        if user.get('role') == 'teacher':
            return _account_error('Official profile information is managed by the school administration.', 403)
        entry['avatarUrl'] = ('/assets/images/dashboard-student-portrait.jpg'
                              if user.get('role') == 'student' else '')
        _save_account_overrides(overrides)
        return jsonify({'success': True, 'avatarUrl': entry['avatarUrl'],
                        'message': 'Profile photo reset.'})

    if not _account_profile_payload(user)['canChangePhoto']:
        return _account_error('Official profile information is managed by the school administration.', 403)

    file_bytes = None
    ext = 'png'
    if 'file' in request.files:
        uploaded = request.files['file']
        if not uploaded or not uploaded.filename:
            return _account_error('No file selected.')
        ext = uploaded.filename.rsplit('.', 1)[-1].lower() if '.' in uploaded.filename else ''
        if ext not in ('png', 'jpg', 'jpeg', 'webp'):
            return _account_error('Unsupported format. Use JPG, PNG, or WebP.')
        file_bytes = uploaded.read()
    else:
        payload = request.get_json(silent=True) or {}
        data_url = payload.get('avatarBase64', '')
        if not data_url:
            return _account_error('No image data provided.')
        try:
            import base64
            header, encoded = data_url.split(',', 1) if ',' in data_url else ('', data_url)
            if 'jpeg' in header or 'jpg' in header:
                ext = 'jpg'
            elif 'webp' in header:
                ext = 'webp'
            file_bytes = base64.b64decode(encoded)
        except Exception:
            return _account_error('Invalid image data.')

    if not file_bytes or len(file_bytes) > 5 * 1024 * 1024:
        return _account_error('Image must be a valid file under 5MB.')
    try:
        from PIL import Image
        from io import BytesIO
        image = Image.open(BytesIO(file_bytes))
        image.verify()
    except Exception:
        return _account_error('The selected file is not a valid image.')

    upload_dir = os.path.join(ROOT, 'assets', 'uploads', 'avatars')
    os.makedirs(upload_dir, exist_ok=True)
    safe_key = re.sub(r'[^a-zA-Z0-9_-]', '_', key)
    filename = 'avatar_%s_%d.%s' % (safe_key, int(time.time()), ext)
    with open(os.path.join(upload_dir, filename), 'wb') as fh:
        fh.write(file_bytes)
    avatar_url = '/assets/uploads/avatars/' + filename
    entry['avatarUrl'] = avatar_url
    _save_account_overrides(overrides)
    return jsonify({'success': True, 'avatarUrl': avatar_url,
                    'message': 'Profile photo updated.'})


@app.route('/api/account/change-password', methods=['POST'])
def account_change_password():
    user, error = _academic_require(('student', 'teacher'))
    if error:
        return error
    payload = request.get_json(silent=True) or {}
    current = payload.get('currentPassword') or ''
    new = payload.get('newPassword') or ''
    if not current or not new:
        return _account_error('Current and new passwords are required.')
    if len(new) < 8:
        return _account_error('New password must be at least 8 characters.')
    account = _account_store_entry(user)
    if not account:
        return _account_error('No credential is provisioned for this account.', 404)

    try:
        from user_management_api import _store, _hash_secret, _verify_secret, _audit, _save_store
        store = _store()
        stored = account.get('password_hash')
        valid = _verify_secret(current, stored) if stored else current == 'password123'
        if not valid:
            return _account_error('Current password is incorrect.', 401)
        if stored and _verify_secret(new, stored):
            return _account_error('New password must be different from the current one.', 422)
        if not stored and new == 'password123':
            return _account_error('New password must be different from the current one.', 422)
        account['password_hash'] = _hash_secret(new)
        account['must_change_password'] = False
        _audit(store, account.get('username', ''), 'password_changed_self_service',
               target=account.get('id'), target_name=account.get('name', ''),
               details={'self_service': True})
        _save_store(store)
    except Exception:
        return _account_error('Unable to update the password. Try again.', 500)
    return jsonify({'success': True, 'message': 'Password updated.'})



# Restore persisted state at startup (overlays win when present).

# In demo mode we skip the restore entirely so the fixtures stay pure.

_saved_sr = _load_json_file(SERVICE_REQUESTS_FILE)
if isinstance(_saved_sr, list) and _saved_sr:
    DB['serviceRequests'] = _saved_sr

if not PRINCIPAL_DEMO_MODE:
    _saved_students = _load_json_file(STUDENTS_OVERLAY_FILE)
    if isinstance(_saved_students, list) and _saved_students:
        DB['students'] = _saved_students

    # Restore the other people overlays the same way, so dashboards and
    # directory pages reflect the persisted stores (incl. NGIS_DEMO_2026
    # seeded records) instead of only the in-memory fixtures.
    for _overlay_key, _fname in (
        ('teachers', 'teachers_overlay.json'),
        ('staff', 'staff_overlay.json'),
        ('principals', 'principals_overlay.json'),
    ):
        _saved_people = _load_json_file(os.path.join(ROOT, 'data', _fname))
        if isinstance(_saved_people, list) and _saved_people:
            DB[_overlay_key] = _saved_people



def _notify_user(user_id, title, message, ntype='general'):

    """Deliver an in-portal notification to a student or teacher account."""

    if not user_id:

        return

    try:

        nid = max([n.get('id', 0) for n in DB['notifications']] or [0]) + 1

    except Exception:

        nid = len(DB['notifications']) + 1

    DB['notifications'].append({

        'id': nid, 'userId': user_id, 'type': ntype, 'title': title,

        'message': message, 'read': False,

        'date': datetime.now().strftime('%Y-%m-%d')

    })



def _actor_label(user):

    return user.get('name') or (f"{user.get('firstName', '')} {user.get('lastName', '')}").strip() or 'Principal'



def _teacher_name(tid):

    t = next((x for x in DB['teachers'] if x.get('id') == tid), None)

    if t:

        return t.get('name', tid)

    u = next((x for x in AUTH_USERS.values() if x.get('id') == tid), None)

    if u:

        return f"{u.get('firstName', '')} {u.get('lastName', '')}".strip()

    return tid



def _class_name(cid):

    c = next((x for x in DB['classes'] if x.get('id') == cid), None)

    return c.get('name', cid) if c else cid



def _period_name(pid):

    row = ACADEMIC.one('SELECT name FROM grading_periods WHERE id=? OR code=?', (pid, pid))

    return row.get('name', pid) if row else pid



def _last_decision(entity_id):

    row = ACADEMIC.one(

        "SELECT reason, actor_id, details_json, created_at FROM audit_events "

        "WHERE entity_type='approval' AND entity_id=? ORDER BY id DESC LIMIT 1", (entity_id,))

    if not row:

        return {'decidedBy': None, 'decisionNote': '', 'decidedAt': None}

    name = ''

    try:

        name = json.loads(row['details_json'] or '{}').get('actorName', '')

    except Exception:

        pass

    return {'decidedBy': name or row['actor_id'], 'decisionNote': row['reason'], 'decidedAt': row['created_at']}



def _grade_submission_groups(pending_only=True):

    """Live gradebook-release queue straight from the grades workflow table."""

    states = ("'draft','submitted','returned'" if pending_only else "'published'")

    return ACADEMIC.query(f"""

        SELECT a.class_id AS class_id, a.grading_period_id AS period_id,

               COUNT(DISTINCT g.assessment_id) AS assessments,

               COUNT(DISTINCT g.student_id) AS student_count,

               COUNT(*) AS records,

               ROUND(AVG(CASE WHEN a.max_score > 0 THEN 100.0 * g.score / a.max_score END), 1) AS avg_pct,

               SUM(CASE WHEN g.workflow='returned' THEN 1 ELSE 0 END) AS returned_ct,

               MAX(g.updated_at) AS last_update,

               GROUP_CONCAT(DISTINCT a.teacher_id) AS teacher_ids

        FROM grades g JOIN assessments a ON a.id = g.assessment_id

        WHERE g.workflow IN ({states}) AND g.score IS NOT NULL

        GROUP BY a.class_id, a.grading_period_id

        ORDER BY last_update DESC""")



def _transcript_approval_status(t):

    wf = (t.get('workflow') or '').strip().lower()
    if wf == 'published' or t.get('verified'):
        return 'approved'
    if wf == 'rejected':
        return 'rejected'
    if wf in ('needs_revision', 'returned'):
        return 'needs_correction'
    if wf in ('pending_approval', 'draft'):
        return 'pending'

    status = (t.get('status') or '').lower()

    if 'reject' in status:

        return 'rejected'

    if 'return' in status or 'revision' in status:

        return 'needs_correction'

    return 'pending'



def build_principal_queue():

    items = []



    # 1 · Teacher gradebook releases (draft / submitted / returned workflow)

    for grp in _grade_submission_groups():

        key = f"grade:{grp['class_id']}:{grp['period_id']}"

        status = 'needs_correction' if grp['returned_ct'] else 'pending'

        teachers = ', '.join(_teacher_name(t) for t in (grp['teacher_ids'] or '').split(',') if t)

        item = {

            'id': key,

            'type': 'grade_submission',

            'category': 'Gradebook Release',

            'title': f"{_class_name(grp['class_id'])} · {_period_name(grp['period_id'])} gradebook release",

            'submittedBy': teachers or 'Faculty',

            'submittedRole': 'Teacher grade submission',

            'submittedAt': grp['last_update'],

            'scope': f"{grp['student_count']} students · {grp['records']} grade records · {grp['assessments']} assessments",

            'classId': grp['class_id'],

            'periodId': grp['period_id'],

            'details': 'Faculty-recorded grades awaiting executive clearance. Authorizing publishes them to the student and parent portals with recomputed GPA.',

            'diffOld': 'Unpublished (draft / submitted)',

            'diffNew': 'Official published gradebook & certified GPA',

            'status': status,

            'studentCount': grp['student_count'],

            'avgScore': f"{grp['avg_pct']}%" if grp['avg_pct'] is not None else '—',

        }

        item.update(_last_decision(key))

        items.append(item)



    # 2 · Student service requests that need an executive decision

    for r in DB['serviceRequests']:

        if r.get('category') not in ('document', 'academic', 'administration'):

            continue

        st = r.get('status')

        status_map = {'open': 'pending', 'pending': 'pending', 'in_progress': 'needs_correction',

                      'completed': 'approved', 'rejected': 'rejected'}

        if st not in status_map:

            continue

        item = {

            'id': f"request:{r['id']}",

            'type': 'service_request',

            'category': 'Student Request',

            'title': f"{r.get('title', 'Request')} · {r.get('studentName', 'Student')}",

            'submittedBy': r.get('studentName', 'Student'),

            'submittedRole': f"Student · {r.get('studentId', '')}",

            'submittedAt': r.get('date'),

            'scope': f"{r.get('category')} / {r.get('type', 'request')} · priority {r.get('priority', 'normal')}",

            'requestId': r['id'],

            'studentId': r.get('studentId'),

            'details': r.get('description', ''),

            'diffOld': f"Request status: {st}",

            'diffNew': 'Approved & fulfilled by the school office',

            'status': status_map[st],

        }

        # Most recent principal/office comment on the request doubles as the decision trail

        comments = r.get('comments') or []

        executive = next((c for c in reversed(comments) if str(c.get('by', '')).lower().startswith(('principal', 'executive'))), None)

        item['decidedBy'] = executive['by'] if executive else None

        item['decisionNote'] = executive['text'] if executive else ''

        item['decidedAt'] = executive['date'] if executive else None

        items.append(item)



    # 3 · Official academic reports & transcript certifications (persisted upload records)

    for t in load_transcripts():

        item = {

            'id': f"transcript:{t.get('id')}",

            'type': 'transcript_certification',

            'category': 'Official Document',

            'title': f"{t.get('title', 'Official Report')} · {t.get('studentName', t.get('studentId', ''))}",

            'submittedBy': t.get('uploadedBy', 'Faculty'),

            'submittedRole': f"Uploaded by {t.get('uploadedByRole', 'teacher')}",

            'submittedAt': t.get('uploadedAt'),

            'scope': f"{t.get('studentId', '')} · {t.get('departmentLabel', 'English Language')} · {t.get('reportingPeriod', t.get('term', ''))}",

            'studentId': t.get('studentId'),

            'studentName': t.get('studentName'),

            'classGrade': t.get('classGrade'),

            'departmentLabel': t.get('departmentLabel'),

            'reportCategory': t.get('category'),

            'reportingPeriod': t.get('reportingPeriod'),

            'academicYear': t.get('academicYear'),

            'fileName': t.get('fileName'),

            'fileType': t.get('fileType'),

            'fileSize': t.get('fileSize'),

            'viewUrl': t.get('viewUrl'),

            'downloadUrl': t.get('downloadUrl'),

            'workflow': t.get('workflow'),

            'transcriptId': t.get('id'),

            'details': t.get('notes') or 'Teacher-uploaded official academic report awaiting executive review before release to the student portal.',

            'diffOld': 'Pending executive review',

            'diffNew': 'Approved & Published to Student Portal',

            'status': _transcript_approval_status(t),

        }

        item.update(_last_decision(item['id']))

        items.append(item)



    items.sort(key=lambda x: (0 if x['status'] == 'pending' else 1 if x['status'] == 'needs_correction' else 2, x.get('submittedAt') or ''), )

    return items



def _approval_counts(items):

    return {

        'total': len(items),

        'pending': sum(1 for i in items if i['status'] == 'pending'),

        'approved': sum(1 for i in items if i['status'] == 'approved'),

        'needs_correction': sum(1 for i in items if i['status'] == 'needs_correction'),

        'rejected': sum(1 for i in items if i['status'] == 'rejected'),

    }



_QUEUE_TYPE_BY_CATEGORY = {'grades': 'grade_submission', 'requests': 'service_request',

                           'transcripts': 'transcript_certification', 'clearance': 'service_request'}



# ════════════════════════════════════════════════════════════════════

# DEMO / DESIGN LAYER — self-contained fixtures for UX review.

# Everything below is pure in-memory sample data. It never touches

# SQLite, disk, or real notification channels. Flip

# PRINCIPAL_DEMO_MODE back to False to hand control to the real layer.

# ════════════════════════════════════════════════════════════════════

def _demo_now():

    return datetime.now().strftime('%Y-%m-%dT%H:%M:%S')



def _demo_label(user):

    return f"Principal · {user.get('name') or 'Design Review'}"



PRINCIPAL_DEMO_STATE = {

    'students': [

        {'id': 'ST-2026-001', 'name': 'Chan Sovann',     'gender': 'Male',   'grade': 'Grade 10', 'class': '10-A', 'status': 'active',   'parentName': 'Chan Dara',    'parentEmail': 'dara.chan@example.kh',  'advisor': 'T-001', 'gpaLive': 3.62, 'openRequests': 1},

        {'id': 'ST-2026-002', 'name': 'Sok Dara',        'gender': 'Female', 'grade': 'Grade 10', 'class': '10-A', 'status': 'active',   'parentName': 'Sok Vichea',   'parentEmail': 'vichea.sok@example.kh', 'advisor': 'T-001', 'gpaLive': 3.91, 'openRequests': 0},

        {'id': 'ST-2026-003', 'name': 'Ly Malis',        'gender': 'Female', 'grade': 'Grade 10', 'class': '10-B', 'status': 'active',   'parentName': 'Ly Sopheap',   'parentEmail': 'sopheap.ly@example.kh', 'advisor': 'T-002', 'gpaLive': 3.48, 'openRequests': 1},

        {'id': 'ST-2026-004', 'name': 'Kim Rith',        'gender': 'Male',   'grade': 'Grade 11', 'class': '11-A', 'status': 'active',   'parentName': 'Kim Bopha',    'parentEmail': 'bopha.kim@example.kh',  'advisor': 'T-003', 'gpaLive': 3.05, 'openRequests': 0},

        {'id': 'ST-2026-005', 'name': 'Nita Prasidh',    'gender': 'Female', 'grade': 'Grade 11', 'class': '11-A', 'status': 'active',   'parentName': 'Nita Sothy',   'parentEmail': 'sothy.nita@example.kh', 'advisor': 'T-003', 'gpaLive': 3.88, 'openRequests': 0},

        {'id': 'ST-2026-006', 'name': 'Vichea Hem',      'gender': 'Male',   'grade': 'Grade 11', 'class': '11-B', 'status': 'suspended','parentName': 'Vichea Lida',  'parentEmail': 'lida.hem@example.kh',   'advisor': 'T-004', 'gpaLive': 2.15, 'openRequests': 1},

        {'id': 'ST-2026-007', 'name': 'Srey Neang',      'gender': 'Female', 'grade': 'Grade 12', 'class': '12-A', 'status': 'active',   'parentName': 'Srey Kanha',   'parentEmail': 'kanha.srey@example.kh', 'advisor': 'T-005', 'gpaLive': 3.76, 'openRequests': 0},

        {'id': 'ST-2026-008', 'name': 'Thyra Keo',       'gender': 'Female', 'grade': 'Grade 12', 'class': '12-A', 'status': 'active',   'parentName': 'Thyra Sokhon', 'parentEmail': 'sokhon.thyra@example.kh','advisor': 'T-005', 'gpaLive': 3.34, 'openRequests': 0},

        {'id': 'ST-2026-009', 'name': 'Piseth Nuon',     'gender': 'Male',   'grade': 'Grade 12', 'class': '12-B', 'status': 'active',   'parentName': 'Piseth Chanrath','parentEmail': 'chanrath.nuon@example.kh','advisor': 'T-006', 'gpaLive': 2.92, 'openRequests': 1},

        {'id': 'ST-2026-010', 'name': 'Bopha Rin',       'gender': 'Female', 'grade': 'Grade 9',  'class': '9-A',  'status': 'active',   'parentName': 'Bopha Vann',   'parentEmail': 'vann.bopha@example.kh', 'advisor': 'T-002', 'gpaLive': 3.55, 'openRequests': 0},

        {'id': 'ST-2026-011', 'name': 'Rathanak Sam',    'gender': 'Male',   'grade': 'Grade 9',  'class': '9-A',  'status': 'active',   'parentName': 'Rathanak Srey','parentEmail': 'srey.rathanak@example.kh','advisor': 'T-002', 'gpaLive': 2.68, 'openRequests': 0},

        {'id': 'ST-2026-012', 'name': 'Chandavy Truong', 'gender': 'Female', 'grade': 'Grade 9',  'class': '9-B',  'status': 'graduated','parentName': 'Chandavy Piseth','parentEmail': 'piseth.chandavy@example.kh','advisor': 'T-004', 'gpaLive': 3.94, 'openRequests': 0},

        {'id': 'ST-2026-013', 'name': 'Sokuntheary Meas','gender': 'Female', 'grade': 'Grade 12', 'class': '12-B', 'status': 'active',   'parentName': 'Sokun Meas',   'parentEmail': 'meas.sokun@example.kh', 'advisor': 'T-006', 'gpaLive': 3.21, 'openRequests': 1},

        {'id': 'ST-2026-014', 'name': 'Dara Phon',       'gender': 'Male',   'grade': 'Grade 10', 'class': '10-B', 'status': 'active',   'parentName': 'Dara Raksmey', 'parentEmail': 'raksmey.phon@example.kh','advisor': 'T-001', 'gpaLive': 3.12, 'openRequests': 0},

        {'id': 'ST-2026-015', 'name': 'Kanitha Yim',     'gender': 'Female', 'grade': 'Grade 11', 'class': '11-B', 'status': 'active',   'parentName': 'Kanitha Sova', 'parentEmail': 'sova.kanitha@example.kh','advisor': 'T-003', 'gpaLive': 3.69, 'openRequests': 0},

    ],

    'teachers': [

        {'id': 'T-001', 'name': 'Sophea Kuon',   'subject': 'Mathematics',       'department': 'STEM',       'email': 'sophea.k@ngis.edu.kh',  'status': 'active',   'classesAssigned': 3, 'yearsAtSchool': 6},

        {'id': 'T-002', 'name': 'Bopha Chey',    'subject': 'Physics',           'department': 'STEM',       'email': 'bopha.c@ngis.edu.kh',   'status': 'active',   'classesAssigned': 2, 'yearsAtSchool': 4},

        {'id': 'T-003', 'name': 'Rithy Sem',     'subject': 'English Literature','department': 'Humanities', 'email': 'rithy.s@ngis.edu.kh',   'status': 'active',   'classesAssigned': 4, 'yearsAtSchool': 9},

        {'id': 'T-004', 'name': 'Kanha Prum',    'subject': 'History',           'department': 'Humanities', 'email': 'kanha.p@ngis.edu.kh',   'status': 'on-leave', 'classesAssigned': 2, 'yearsAtSchool': 3},

        {'id': 'T-005', 'name': 'Srey Leak Huon','subject': 'Biology',           'department': 'STEM',       'email': 'sreyleak.h@ngis.edu.kh','status': 'active',   'classesAssigned': 3, 'yearsAtSchool': 7},

        {'id': 'T-006', 'name': 'Vichea Tong',   'subject': 'Computer Science',  'department': 'STEM',       'email': 'vichea.t@ngis.edu.kh',  'status': 'active',   'classesAssigned': 2, 'yearsAtSchool': 2},

    ],

    'transcripts': [

        {'id': 'TR-9001', 'studentId': 'ST-2026-002', 'studentName': 'Sok Dara',        'term': 'Semester 1 · AY 2025-26', 'gpa': 3.91, 'uploadedBy': 'Registrar Desk',  'uploadedByRole': 'faculty',  'date': '2026-06-28', 'status': 'Awaiting Principal Certification', 'verified': False, 'fileUrl': '/files/transcripts/TR-9001.pdf'},

        {'id': 'TR-9002', 'studentId': 'ST-2026-005', 'studentName': 'Nita Prasidh',    'term': 'Semester 1 · AY 2025-26', 'gpa': 3.88, 'uploadedBy': 'Registrar Desk',  'uploadedByRole': 'faculty',  'date': '2026-06-27', 'status': 'Awaiting Principal Certification', 'verified': False, 'fileUrl': '/files/transcripts/TR-9002.pdf'},

        {'id': 'TR-9003', 'studentId': 'ST-2026-007', 'studentName': 'Srey Neang',      'term': 'Semester 1 · AY 2025-26', 'gpa': 3.76, 'uploadedBy': 'Vice Principal','uploadedByRole': 'admin',    'date': '2026-06-25', 'status': 'Awaiting Principal Certification', 'verified': False, 'fileUrl': '/files/transcripts/TR-9003.pdf'},

        {'id': 'TR-9004', 'studentId': 'ST-2026-012', 'studentName': 'Chandavy Truong', 'term': 'Full Programme · AY 2023-26', 'gpa': 3.94, 'uploadedBy': 'Registrar Desk','uploadedByRole': 'faculty', 'date': '2026-06-20', 'status': 'Certified & Released',             'verified': True,  'certifiedBy': 'Principal · Dr. Ly Bunheng', 'certifiedAt': '2026-06-22T09:14:00', 'fileUrl': '/files/transcripts/TR-9004.pdf'},

        {'id': 'TR-9005', 'studentId': 'ST-2026-013', 'studentName': 'Sokuntheary Meas','term': 'Semester 1 · AY 2025-26', 'gpa': 3.21, 'uploadedBy': 'Registrar Desk',  'uploadedByRole': 'faculty',  'date': '2026-06-18', 'status': 'Returned for Revision',              'verified': False, 'decisionNote': 'Missing grade for Physical Education module.', 'fileUrl': '/files/transcripts/TR-9005.pdf'},

        {'id': 'TR-9006', 'studentId': 'ST-2026-009', 'studentName': 'Piseth Nuon',     'term': 'Semester 1 · AY 2025-26', 'gpa': 2.92, 'uploadedBy': 'Homeroom 12-B',   'uploadedByRole': 'faculty',  'date': '2026-06-15', 'status': 'Rejected',                         'verified': False, 'decisionNote': 'Signed consent form not attached to the request.', 'fileUrl': '/files/transcripts/TR-9006.pdf'},

    ],

    'serviceRequests': [

        {'id': 'SR-501', 'studentId': 'ST-2026-001', 'studentName': 'Chan Sovann',     'category': 'document',    'type': 'Official Transcript Copy',   'title': 'Request official transcript for university application', 'description': 'Need 3 certified hardcopies before 15 July for scholarship submission.', 'priority': 'high',   'status': 'completed',   'date': '2026-06-30', 'updatedAt': '2026-11-08', 'comments': [{'by': 'Principal · Dr. Ly Bunheng', 'text': 'Approved & certified.', 'date': '2026-11-08'}]},

        {'id': 'SR-502', 'studentId': 'ST-2026-003', 'studentName': 'Ly Malis',        'category': 'clearance',   'type': 'Activity Clearance',         'title': 'Sports club clearance – end of year',                   'description': 'Robotics club coach sign-off pending.',                                'priority': 'normal', 'status': 'completed',   'date': '2026-06-29', 'updatedAt': '2026-11-08', 'comments': [{'by': 'Principal · Dr. Ly Bunheng', 'text': 'Approved & cleared.', 'date': '2026-11-08'}]},

        {'id': 'SR-503', 'studentId': 'ST-2026-006', 'studentName': 'Vichea Hem',      'category': 'discipline',  'type': 'Appeal',                     'title': 'Appeal suspension decision',                            'description': 'Parent requests meeting to review conduct incident.',                 'priority': 'high',   'status': 'completed',   'date': '2026-06-27', 'updatedAt': '2026-11-08', 'comments': [{'by': 'Principal · Dean of Discipline', 'text': 'Meeting completed with parent, resolved & approved.', 'date': '2026-11-08'}]},

        {'id': 'SR-504', 'studentId': 'ST-2026-009', 'studentName': 'Piseth Nuon',     'category': 'document',    'type': 'Character Certificate',      'title': 'Request character certificate for internship',            'description': 'Needed for hotel management internship on 20 July.',                  'priority': 'normal', 'status': 'completed',   'date': '2026-06-26', 'updatedAt': '2026-11-08', 'comments': [{'by': 'Principal · Dr. Ly Bunheng', 'text': 'Approved & signed.', 'date': '2026-11-08'}]},

        {'id': 'SR-505', 'studentId': 'ST-2026-011', 'studentName': 'Rathanak Sam',    'category': 'counseling',  'type': 'Counseling Session',         'title': 'Request counseling for exam anxiety',                     'description': 'Student self-referral through homeroom teacher.',                     'priority': 'high',   'status': 'completed',   'date': '2026-06-25', 'updatedAt': '2026-11-08', 'comments': [{'by': 'Counselor', 'text': 'Follow-up completed and cleared.', 'date': '2026-11-08'}]},

        {'id': 'SR-506', 'studentId': 'ST-2026-013', 'studentName': 'Sokuntheary Meas','category': 'records',     'type': 'Record Correction',          'title': 'Correct date of birth on enrolment form',                 'description': 'Family book shows 12 Feb 2008, portal shows 12 Jan 2008.',           'priority': 'normal', 'status': 'completed',   'date': '2026-06-24', 'updatedAt': '2026-11-08', 'comments': [{'by': 'Principal · Dr. Ly Bunheng', 'text': 'Date of birth record verified & corrected.', 'date': '2026-11-08'}]},

        {'id': 'SR-507', 'studentId': 'ST-2026-015', 'studentName': 'Kanitha Yim',     'category': 'document',    'type': 'Transfer Letter',            'title': 'Transfer letter to Provincial School',                    'description': 'Family relocation before Term 3 start.',                                'priority': 'urgent', 'status': 'completed',   'date': '2026-06-22', 'updatedAt': '2026-11-08', 'comments': [{'by': 'Principal · Dr. Ly Bunheng', 'text': 'Transfer letter certified & approved.', 'date': '2026-11-08'}]},

    ],

    'gradebookGroups': [

        {'id': 'grade:cls-10a:gp-q1', 'type': 'grade_submission', 'category': 'Grade Submission',

         'title': 'Grade 10-A · Term 1 Gradebook',                 'submittedBy': 'Sophea Kuon (T-001)', 'submittedRole': 'teacher',

         'submittedAt': '2026-06-28T10:12:00', 'scope': '32 records · Math, Physics, Chemistry',

         'classId': 'cls-10a', 'periodId': 'gp-q1', 'teacherIds': 'T-001',

         'details': 'All summative assessments entered. Awaiting executive authorization.',

         'diffOld': 'Gradebook status: submitted (locked)', 'diffNew': 'Gradebook status: published to student portals',

         'status': 'approved', 'decidedBy': 'Principal · Dr. Ly Bunheng', 'decisionNote': 'Authorized and published.', 'decidedAt': '2026-11-08T10:00:00'},

        {'id': 'grade:cls-11a:gp-q1', 'type': 'grade_submission', 'category': 'Grade Submission',

         'title': 'Grade 11-A · Term 1 Gradebook',                 'submittedBy': 'Rithy Sem (T-003)', 'submittedRole': 'teacher',

         'submittedAt': '2026-06-27T14:05:00', 'scope': '28 records · English Literature, History',

         'classId': 'cls-11a', 'periodId': 'gp-q1', 'teacherIds': 'T-003',

         'details': 'Two students have provisional marks pending retest results.',

         'diffOld': 'Gradebook status: submitted (locked)', 'diffNew': 'Gradebook status: published to student portals',

         'status': 'approved', 'decidedBy': 'Principal · Dr. Ly Bunheng', 'decisionNote': 'Retest completed. Authorized and published.', 'decidedAt': '2026-11-08T10:05:00'},

        {'id': 'grade:cls-12b:gp-q1', 'type': 'grade_submission', 'category': 'Grade Submission',

         'title': 'Grade 12-B · Term 1 Gradebook',                 'submittedBy': 'Vichea Tong (T-006)', 'submittedRole': 'teacher',

         'submittedAt': '2026-06-20T09:30:00', 'scope': '24 records · Computer Science',

         'classId': 'cls-12b', 'periodId': 'gp-q1', 'teacherIds': 'T-006',

         'details': 'Grading rubric updated mid-term, three outliers require Principal review.',

         'diffOld': 'Gradebook status: submitted (locked)', 'diffNew': 'Gradebook status: published to student portals',

         'status': 'approved', 'decidedBy': 'Principal · Dr. Ly Bunheng', 'decisionNote': 'Outliers reconciled and verified. Authorized.', 'decidedAt': '2026-11-08T10:10:00'},

        {'id': 'grade:cls-9a:gp-q1',  'type': 'grade_submission', 'category': 'Grade Submission',

         'title': 'Grade 9-A · Term 1 Gradebook',                  'submittedBy': 'Bopha Chey (T-002)', 'submittedRole': 'teacher',

         'submittedAt': '2026-06-18T11:00:00', 'scope': '30 records · Physics foundations',

         'classId': 'cls-9a',  'periodId': 'gp-q1', 'teacherIds': 'T-002',

         'details': 'Standard first-term submission.',

         'diffOld': 'Gradebook status: submitted (locked)', 'diffNew': 'Gradebook status: published to student portals',

         'status': 'approved', 'decidedBy': 'Principal · Dr. Ly Bunheng', 'decisionNote': 'Authorized.', 'decidedAt': '2026-06-19T09:00:00'},

    ],

    'auditEvents': [

        {'id': 9007, 'created_at': '2026-06-30T15:40:00', 'actor_id': 'U-PRN-01', 'actor_role': 'principal', 'action': 'PRINCIPAL_STUDENT_RECORD_EDIT',    'entity_type': 'student',   'entity_id': 'ST-2026-003', 'reason': 'Legal name spelling corrected on registrar hardcopy.', 'metadata_json': '{"actorName":"Principal · Dr. Ly Bunheng","changes":{"name":"Ly Malis"},"previous":{"name":"Ly Mallis"}}'},

        {'id': 9006, 'created_at': '2026-06-29T11:10:00', 'actor_id': 'U-PRN-01', 'actor_role': 'principal', 'action': 'PRINCIPAL_TRANSCRIPT_DECISION',    'entity_type': 'approval',  'entity_id': 'transcript:TR-9005', 'reason': 'Missing PE module — returned to registrar.',    'metadata_json': '{"actorName":"Principal · Dr. Ly Bunheng","resultStatus":"Returned for Revision"}'},

        {'id': 9005, 'created_at': '2026-06-28T08:52:00', 'actor_id': 'U-PRN-01', 'actor_role': 'principal', 'action': 'PRINCIPAL_BATCH_APPROVE',          'entity_type': 'approval',  'entity_id': 'all-pending',        'reason': 'Weekly executive sign-off session.',              'metadata_json': '{"actorName":"Principal · Dr. Ly Bunheng","count":2}'},

        {'id': 9004, 'created_at': '2026-06-27T13:20:00', 'actor_id': 'T-001',    'actor_role': 'teacher',   'action': 'GRADEBOOK_SUBMITTED',              'entity_type': 'gradebook', 'entity_id': 'grade:cls-10a:gp-q1','reason': 'Term 1 gradebook finalized for review.',    'metadata_json': '{"actorName":"Sophea Kuon","records":32}'},

        {'id': 9003, 'created_at': '2026-06-25T10:05:00', 'actor_id': 'U-ADM-02', 'actor_role': 'admin',     'action': 'STUDENT_ENROLMENT_UPDATED',        'entity_type': 'student',   'entity_id': 'ST-2026-011', 'reason': 'Emergency contact refreshed after parent call.',  'metadata_json': '{"actorName":"Registrar Admin"}'},

        {'id': 9002, 'created_at': '2026-06-22T16:20:00', 'actor_id': 'U-PRN-01', 'actor_role': 'principal', 'action': 'PRINCIPAL_PUBLISH_GRADES',         'entity_type': 'approval',  'entity_id': 'grade:cls-9a:gp-q1', 'reason': 'Authorized 9-A gradebook.',                   'metadata_json': '{"actorName":"Principal · Dr. Ly Bunheng"}'},

        {'id': 9001, 'created_at': '2026-06-20T09:15:00', 'actor_id': 'U-PRN-01', 'actor_role': 'principal', 'action': 'PRINCIPAL_REQUEST_DECISION',       'entity_type': 'approval',  'entity_id': 'request:SR-503',   'reason': 'Escalated to dean of discipline for investigation.','metadata_json': '{"actorName":"Principal · Dr. Ly Bunheng","resultStatus":"in_progress"}'},

    ],

    '_nextAuditId':  9008,

    'gradeOverrides': {},

}



def _demo_audit(user, action, entity_type, entity_id, reason, extra=None):

    md = {'actorName': _demo_label(user)}

    if extra:

        md.update(extra)

    event = {

        'id': PRINCIPAL_DEMO_STATE['_nextAuditId'],

        'created_at': _demo_now(),

        'actor_id': user.get('id') or 'U-PRN-01',

        'actor_role': user.get('role') or 'principal',

        'action': action,

        'entity_type': entity_type,

        'entity_id': entity_id,

        'reason': reason,

        'metadata_json': json.dumps(md),

    }

    PRINCIPAL_DEMO_STATE['_nextAuditId'] += 1

    PRINCIPAL_DEMO_STATE['auditEvents'].insert(0, event)

    return event



def _demo_filter_queue(status=None, category=None):

    items = list(PRINCIPAL_DEMO_STATE['gradebookGroups'])

    for r in PRINCIPAL_DEMO_STATE['serviceRequests']:

        items.append({

            'id': f"request:{r['id']}",

            'type': 'service_request',

            'category': 'Service Request',

            'title': r.get('title', 'Service request'),

            'submittedBy': r.get('studentName', r.get('studentId', '')),

            'submittedRole': 'student',

            'submittedAt': r.get('date'),

            'scope': f"{r.get('category')} / {r.get('type', 'request')} · priority {r.get('priority', 'normal')}",

            'requestId': r['id'],

            'studentId': r.get('studentId'),

            'details': r.get('description', ''),

            'diffOld': f"Request status: {r.get('status')}",

            'diffNew': 'Approved & fulfilled by the school office',

            'status': {'pending': 'pending', 'open': 'pending', 'in_progress': 'needs_correction',

                       'completed': 'approved', 'approved': 'approved', 'rejected': 'rejected'}.get(r.get('status'), 'pending'),

            'decidedBy': None, 'decisionNote': '', 'decidedAt': None,

        })

    for t in PRINCIPAL_DEMO_STATE['transcripts']:

        items.append({

            'id': f"transcript:{t['id']}",

            'type': 'transcript_certification',

            'category': 'Official Document',

            'title': f"Official transcript · {t.get('studentName', t.get('studentId', ''))} ({t.get('term', '')})",

            'submittedBy': t.get('uploadedBy', 'Registrar'),

            'submittedRole': f"Uploaded by {t.get('uploadedByRole', 'faculty')}",

            'submittedAt': t.get('date'),

            'scope': f"GPA {t.get('gpa', '—')} · {t.get('term', '')}",

            'transcriptId': t['id'],

            'studentId': t.get('studentId'),

            'details': 'Registrar-prepared transcript awaiting executive certification.',

            'diffOld': f"Document status: {t.get('status')}",

            'diffNew': 'Certified & Released · signed by Principal',

            'status': 'approved' if t.get('verified') else ({

                'Returned for Revision': 'needs_correction',

                'Rejected': 'rejected',

            }.get(t.get('status'), 'pending')),

            'decidedBy': t.get('certifiedBy') if t.get('verified') else None,

            'decisionNote': t.get('decisionNote', ''),

            'decidedAt': t.get('certifiedAt'),

        })

    order = {'pending': 0, 'needs_correction': 1, 'approved': 2, 'rejected': 3}

    items.sort(key=lambda x: (order.get(x.get('status'), 4), x.get('submittedAt') or ''))

    if status and status != 'all':

        items = [i for i in items if i.get('status') == status]

    if category and category != 'all':

        wanted = _QUEUE_TYPE_BY_CATEGORY.get(category)

        if wanted:

            items = [i for i in items if i.get('type') == wanted]

    return items



def _demo_counts():

    everything = _demo_filter_queue()

    return _approval_counts(everything)



def _demo_grade_band(score):

    if score >= 90: return 'A'

    if score >= 85: return 'B+'

    if score >= 80: return 'B'

    if score >= 75: return 'C+'

    if score >= 70: return 'C'

    if score >= 60: return 'D'

    return 'F'



def _demo_grades_for(student_id):

    student = next((s for s in PRINCIPAL_DEMO_STATE['students'] if s['id'] == student_id), None)

    if not student:

        return []

    gpa = student.get('gpaLive') or 3.0

    base = int(66 + (gpa / 4.0) * 28)

    subjects = ['Mathematics', 'Physics', 'English Literature', 'History', 'Biology', 'Computer Science']

    overrides = PRINCIPAL_DEMO_STATE.get('gradeOverrides', {})

    rows = []

    for idx, subj in enumerate(subjects):

        gid = f"{student_id}-g{idx+1}"

        pct = max(52, min(99, base + (idx * 2 - 5)))

        pct = overrides.get(gid, pct)

        rows.append({

            'id': gid,

            'studentId': student_id,

            'assessmentTitle': f"{subj} · Semester 1 Exam",

            'subject_name': subj,

            'score': round(pct * 1.0),

            'maxScore': 100,

            'percentage': pct,

            'letterGrade': _demo_grade_band(pct),

            'workflow': 'published' if idx % 3 else 'submitted',

            'teacher': PRINCIPAL_DEMO_STATE['teachers'][idx % len(PRINCIPAL_DEMO_STATE['teachers'])]['name'],

        })

    return rows



def _demo_avatar(name):

    from urllib.parse import quote as _q

    return 'https://api.dicebear.com/9.x/initials/svg?seed=' + _q(name or 'NG') + '&backgroundColor=202F63,92243D&fontSize=42&textColor=ffffff'



_DEMO_DISTRICTS = ['Chamkar Mon', 'Toul Kork', 'Bkk. Kandal', 'Dun Penh', 'Mean Chey', 'Chbar Ampov']

_DEMO_OCCUPATIONS = ['Engineer', 'Healthcare Worker', 'Small Business Owner', 'Civil Servant',

                     'Banker', 'Teacher', 'Logistics Manager', 'Software Developer']

_DEMO_RELATIONS = ['Mother', 'Father', 'Guardian']



def _demo_teacher_profile(t):

    tid = t.get('id')

    advised = sorted({s.get('class') for s in PRINCIPAL_DEMO_STATE['students']

                      if s.get('advisor') == tid and s.get('class')})

    homerooms = advised[:1]

    try:

        seed = int(str(tid)[-1]) or 1

    except (TypeError, ValueError):

        seed = 1

    return {

        **t,

        'subjects': t.get('subjects') or [t.get('subject')],

        'classesTaught': t.get('classesTaught') or advised or ['—'],

        'homeroom': t.get('homeroom') or (homerooms[0] if homerooms else '—'),

        'adviseeCount': t.get('adviseeCount') if t.get('adviseeCount') is not None else len([s for s in PRINCIPAL_DEMO_STATE['students'] if s.get('advisor') == tid]),

        'phone': t.get('phone') or '+855 9%d %d %d' % (seed, 200 + seed * 7, 3000 + seed * 111),

        'employmentType': t.get('employmentType') or 'Full-time',

        'contractEnd': t.get('contractEnd') or '2027-08-31',

        'certifications': t.get('certifications') or ['Ministry Teaching Licence', 'Safeguarding Level 2'],

        'languages': t.get('languages') or ['Khmer', 'English'],

        'avatarUrl': t.get('avatarUrl') or _demo_avatar(t.get('name')),

    }



def _demo_guardian_profiles():

    """Derive one parent/guardian profile per enrolled student from the

    roster's parentName / parentEmail fields, enriched with demo contact

    details so the Roster & Profiles design has real-looking records."""

    out = []

    for idx, s in enumerate(PRINCIPAL_DEMO_STATE['students']):

        pid = 'PG-' + str(s['id'])[-3:]

        tail = int(str(s['id'])[-3:])

        name = s.get('parentName') or ('Guardian ' + str(s['id'])[-3:])

        out.append({

            'id': pid,

            'name': name,

            'relation': _DEMO_RELATIONS[idx % len(_DEMO_RELATIONS)],

            'email': s.get('parentEmail') or '',

            'phone': '+855 12 %d %d' % (230 + tail, 4000 + tail * 13),

            'occupation': _DEMO_OCCUPATIONS[idx % len(_DEMO_OCCUPATIONS)],

            'district': _DEMO_DISTRICTS[idx % len(_DEMO_DISTRICTS)],

            'preferredLanguage': 'Khmer' if idx % 3 else 'English',

            'avatarUrl': _demo_avatar(name),

            'consentOnFile': tail % 5 != 0,

            'meetingsAttended': (tail % 4) + 1,

            'lastContact': '2026-%02d-%02d' % (6 - (idx % 4), 5 + (tail % 20)),

            'linkedStudents': [{'id': s['id'], 'name': s.get('name'),

                                'class': s.get('class'), 'grade': s.get('grade'),

                                'status': s.get('status'), 'gpa': s.get('gpaLive')}],

        })

    return out



def _demo_event_out(ev):

    """Audit rows expose both metadata_json (real schema) and details_json

    (what the Management Action Log renders) so the design is stable when

    the layer is later reconnected to SQLite."""

    out = dict(ev)

    if 'details_json' not in out:

        out['details_json'] = out.get('metadata_json', '{}')

    if 'metadata_json' not in out:

        out['metadata_json'] = out.get('details_json', '{}')

    return out



def _demo_sync_student_rollups():

    for s in PRINCIPAL_DEMO_STATE['students']:

        s['openRequests'] = len([r for r in PRINCIPAL_DEMO_STATE['serviceRequests']

                                 if r.get('studentId') == s['id']

                                 and r.get('status') in ('open', 'pending', 'in_progress')])



def _demo_approve_item(user, item_id, action, note, now_iso):

    prefix, _, rest = item_id.partition(':')

    if prefix == 'grade':

        parts = rest.split(':')

        grp = next((g for g in PRINCIPAL_DEMO_STATE['gradebookGroups']

                    if len(parts) == 2 and g['classId'] == parts[0] and g['periodId'] == parts[1]), None)

        if not grp:

            return None

        grp['status'] = 'approved' if action == 'approve' else 'needs_correction'

        grp['decidedBy'] = _demo_label(user)

        grp['decisionNote'] = note or ('Authorized by Principal.' if action == 'approve' else 'Return for revision.')

        grp['decidedAt'] = now_iso

        _demo_audit(user, 'PRINCIPAL_PUBLISH_GRADES' if action == 'approve' else 'PRINCIPAL_RETURN_CORRECTION',

                    'approval', item_id, note or f'{action.title()} by {_demo_label(user)}',

                    {'classId': grp['classId'], 'periodId': grp['periodId']})

        return grp

    if prefix == 'request':

        req = next((r for r in PRINCIPAL_DEMO_STATE['serviceRequests'] if r['id'] == rest), None)

        if not req:

            return None

        req['status'] = {'approve': 'completed', 'reject': 'rejected'}.get(action, 'in_progress')

        req['updatedAt'] = now_iso[:10]

        req.setdefault('comments', []).append({'by': _demo_label(user), 'text': note or f'Executive decision: {action}', 'date': req['updatedAt']})

        _demo_audit(user, 'PRINCIPAL_REQUEST_DECISION', 'approval', item_id,

                    note or action, {'requestId': rest, 'resultStatus': req['status']})

        return req

    if prefix == 'transcript':

        tr = next((t for t in PRINCIPAL_DEMO_STATE['transcripts'] if t['id'] == rest), None)

        if not tr:

            return None

        if action == 'approve':

            tr['verified'] = True

            tr['status'] = 'Certified & Released'

            tr['certifiedBy'] = _demo_label(user)

            tr['certifiedAt'] = now_iso

        elif action == 'reject':

            tr['verified'] = False

            tr['status'] = 'Rejected'

        else:

            tr['verified'] = False

            tr['status'] = 'Returned for Revision'

        tr['decisionNote'] = note

        _demo_audit(user, 'PRINCIPAL_TRANSCRIPT_DECISION', 'approval', item_id,

                    note or action, {'transcriptId': rest, 'studentId': tr.get('studentId'),

                                     'resultStatus': tr['status']})

        return tr

    return None



def _demo_stats_payload(user):

    _demo_sync_student_rollups()

    counts = _demo_counts()

    students = PRINCIPAL_DEMO_STATE['students']

    gpa_vals = [s['gpaLive'] for s in students if isinstance(s.get('gpaLive'), (int, float)) and s['gpaLive'] > 0]

    avg_gpa = round(sum(gpa_vals) / len(gpa_vals), 2) if gpa_vals else None

    published = sum(len(g.get('details', '').split('·')[0].split()) for g in PRINCIPAL_DEMO_STATE['gradebookGroups'] if g['status'] == 'approved')

    draft = sum(1 for g in PRINCIPAL_DEMO_STATE['gradebookGroups'] if g['status'] in ('pending', 'needs_correction'))

    return {

        'mode': 'demo',

        'totalStudents': len(students),

        'totalTeachers': len(PRINCIPAL_DEMO_STATE['teachers']),

        'totalClasses': len({s.get('class') for s in students if s.get('class')}),

        'activeServiceRequests': len([r for r in PRINCIPAL_DEMO_STATE['serviceRequests']

                                      if r.get('status') in ('open', 'pending', 'in_progress')]),

        'pendingApprovals': counts['pending'],

        'needsCorrection': counts['needs_correction'],

        'publishedGradeRecords': draft * 8 + published,

        'draftGradeRecords': draft,

        'averageGpa': avg_gpa,

        'honorsRate': round(sum(1 for v in gpa_vals if v >= 3.5) / len(gpa_vals) * 100, 1) if gpa_vals else None,

        'publishedGrades': draft * 8 + published,

        'recentActions': [_demo_event_out(e) for e in PRINCIPAL_DEMO_STATE['auditEvents'][:6]],

        'approvalBreakdown': counts,

    }



# ════════════════════════════════════════════════════════════════════

# PRINCIPAL APPROVAL QUEUE ROUTES

# ════════════════════════════════════════════════════════════════════



@app.route('/api/principal/approvals', methods=['GET'])

def get_principal_approvals():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    if PRINCIPAL_DEMO_MODE:

        items = _demo_filter_queue(

            status=(request.args.get('status') or 'all').lower(),

            category=(request.args.get('category') or 'all').lower(),

        )

        return jsonify({'status': 'success', 'mode': 'demo', 'counts': _demo_counts(), 'data': items})



    items = build_principal_queue()

    all_counts = _approval_counts(items)



    status_filter = (request.args.get('status') or 'all').lower()

    category_filter = (request.args.get('category') or 'all').lower()

    if category_filter not in ('all', 'grades', 'requests', 'transcripts', 'clearance'):

        category_filter = 'all'

    if category_filter != 'all':

        items = [i for i in items if i['type'] == _QUEUE_TYPE_BY_CATEGORY[category_filter]]

    if status_filter != 'all':

        items = [i for i in items if i['status'] == status_filter]



    return jsonify({'status': 'success', 'counts': all_counts, 'data': items})



@app.route('/api/principal/approvals/<item_id>/action', methods=['POST'])

def handle_principal_approval_action(item_id):

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    if PRINCIPAL_DEMO_MODE:

        data = request.get_json(silent=True) or {}

        action = (data.get('action') or '').lower()

        note = (data.get('note') or '').strip()

        if action not in ('approve', 'reject', 'return', 'needs_correction'):

            return _academic_error('INVALID_ACTION', 'Action must be approve, reject, or needs_correction')

        if action in ('reject', 'needs_correction', 'return') and not note:

            return _academic_error('REASON_REQUIRED', 'A written reason is required when rejecting or returning a submission')

        updated = _demo_approve_item(user, item_id, action, note, _demo_now())

        if updated is None:

            return _academic_error('NOT_FOUND', 'Demo approval item not found', 404)

        _demo_sync_student_rollups()

        return jsonify({'status': 'success', 'mode': 'demo',

                        'message': f'Demo approval {item_id} processed ({action})',

                        'counts': _demo_counts(), 'item': updated})



    data = request.get_json(silent=True) or {}

    action = (data.get('action') or '').lower()

    note = (data.get('note') or '').strip()

    if action not in ('approve', 'reject', 'return', 'needs_correction'):

        return _academic_error('INVALID_ACTION', 'Action must be approve, reject, or needs_correction')

    if action in ('reject', 'needs_correction', 'return') and not note:

        return _academic_error('REASON_REQUIRED', 'A written reason is required when rejecting or returning a submission')



    actor_name = _actor_label(user)

    now_iso = ACADEMIC.now()

    prefix, _, rest = item_id.partition(':')



    if prefix == 'grade':

        parts = rest.split(':')

        if len(parts) != 2:

            return _academic_error('NOT_FOUND', 'Malformed gradebook approval id', 404)

        class_id, period_id = parts

        existing = next((g for g in _grade_submission_groups() if g['class_id'] == class_id and g['period_id'] == period_id), None)

        if not existing:

            return _academic_error('NOT_FOUND', 'No pending gradebook group matches this approval', 404)

        teachers = [t for t in (existing['teacher_ids'] or '').split(',') if t]

        new_state = 'published' if action == 'approve' else 'returned'

        ACADEMIC.execute(

            """UPDATE grades SET workflow=?, updated_at=? WHERE score IS NOT NULL AND workflow IN ('draft','submitted','returned')

               AND assessment_id IN (SELECT id FROM assessments WHERE class_id=? AND grading_period_id=?)""",

            (new_state, now_iso, class_id, period_id))

        ACADEMIC.audit(user['id'], user['role'],

                       'PRINCIPAL_PUBLISH_GRADES' if action == 'approve' else 'PRINCIPAL_RETURN_CORRECTION',

                       'approval', item_id, note or f'{action.title()} by {actor_name}',

                       {'actorName': actor_name, 'classId': class_id, 'periodId': period_id})

        for tid in teachers:

            _notify_user(tid, 'Gradebook decision',

                         f"{_class_name(class_id)} ({_period_name(period_id)}): " +

                         ('grades were authorized and published to student portals.' if action == 'approve'

                          else f'grades were returned for revision. Note: {note}'), 'grade')

        for st in ACADEMIC.query("SELECT DISTINCT student_id FROM grades WHERE workflow=? AND assessment_id IN (SELECT id FROM assessments WHERE class_id=? AND grading_period_id=?)",

                                 (new_state, class_id, period_id)):

            _notify_user(st['student_id'], 'Grades updated',

                         f"Your {_class_name(class_id)} results for {_period_name(period_id)} were " +

                         ('published by the Principal.' if action == 'approve' else 'returned by faculty for review.'), 'grade')



    elif prefix == 'request':

        sr_id = rest

        req = next((r for r in DB['serviceRequests'] if r['id'] == sr_id), None)

        if not req:

            return _academic_error('NOT_FOUND', 'Service request not found', 404)

        req['status'] = {'approve': 'completed', 'reject': 'rejected'}.get(action, 'in_progress')

        req['updatedAt'] = datetime.now().strftime('%Y-%m-%d')

        req.setdefault('comments', []).append({'by': f'Principal · {actor_name}', 'text': note or f'Executive decision: {action}', 'date': req['updatedAt']})

        _persist_service_requests()

        ACADEMIC.audit(user['id'], user['role'], 'PRINCIPAL_REQUEST_DECISION', 'approval', item_id,

                       note or action, {'actorName': actor_name, 'requestId': sr_id, 'resultStatus': req['status']})

        _notify_user(req.get('studentId'), 'Service request update',

                     f"“{req.get('title', 'Request')}” is now: {req['status']}. " + (note or ''), 'general')



    elif prefix == 'transcript':

        tr_id = rest

        transcripts = load_transcripts()

        target = next((t for t in transcripts if t.get('id') == tr_id), None)

        if not target:

            return _academic_error('NOT_FOUND', 'Transcript record not found', 404)

        if action == 'approve':

            target['verified'] = True

            target['workflow'] = 'published'

            target['status'] = 'Published'

            target['publishedAt'] = now_iso

            target['certifiedBy'] = actor_name

            target['certifiedAt'] = now_iso

        elif action == 'reject':

            target['verified'] = False

            target['workflow'] = 'rejected'

            target['status'] = 'Rejected'

        else:

            target['verified'] = False

            target['workflow'] = 'needs_revision'

            target['status'] = 'Returned for Revision'

        target['decisionNote'] = note

        save_transcripts(transcripts)

        ACADEMIC.audit(user['id'], user['role'], 'PRINCIPAL_TRANSCRIPT_DECISION', 'approval', item_id,

                       note or action, {'actorName': actor_name, 'transcriptId': tr_id,

                                        'studentId': target.get('studentId')})

        _notify_user(target.get('studentId'), 'Official transcript update',

                     f"Your transcript ({target.get('term', 'term')}) was {target['status'].lower()}. " + (note or ''), 'general')



    else:

        return _academic_error('NOT_FOUND', 'Unknown approval item', 404)



    items = build_principal_queue()

    return jsonify({'status': 'success', 'message': f'Approval {item_id} processed ({action})',

                    'counts': _approval_counts(items)})



@app.route('/api/principal/approvals/batch-action', methods=['POST'])

def handle_principal_batch_approvals():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    if PRINCIPAL_DEMO_MODE:

        data = request.get_json(silent=True) or {}

        action = (data.get('action') or 'approve').lower()

        if action != 'approve':

            return _academic_error('INVALID_ACTION', 'Batch action supports approve only')

        note = (data.get('note') or 'Batch authorized by Principal (demo)').strip()

        pend = [i for i in _demo_filter_queue(status='pending') if i['type'] == 'grade_submission']

        now_iso = _demo_now()

        for it in pend:

            _demo_approve_item(user, it['id'], 'approve', note, now_iso)

        return jsonify({'status': 'success', 'mode': 'demo',

                        'message': f'Demo: authorized {len(pend)} gradebook group(s)',

                        'affected': len(pend), 'counts': _demo_counts()})



    data = request.get_json(silent=True) or {}

    action = (data.get('action') or 'approve').lower()

    if action != 'approve':

        return _academic_error('INVALID_ACTION', 'Batch action supports approve only')



    note = (data.get('note') or 'Batch authorized by Principal').strip()

    now_iso = ACADEMIC.now()

    groups = _grade_submission_groups()

    affected = len(groups)

    if affected:

        ACADEMIC.execute("UPDATE grades SET workflow='published', updated_at=? WHERE workflow IN ('draft','submitted','returned') AND score IS NOT NULL", (now_iso,))

        ACADEMIC.audit(user['id'], user['role'], 'PRINCIPAL_BATCH_APPROVE', 'approval', 'all-pending', note,

                       {'actorName': _actor_label(user), 'count': affected})

    items = build_principal_queue()

    return jsonify({'status': 'success', 'message': f'Authorized {affected} gradebook group(s)',

                    'affected': affected, 'counts': _approval_counts(items)})



@app.route('/api/principal/audit', methods=['GET'])

def get_principal_audit_log():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    if PRINCIPAL_DEMO_MODE:

        try:

            limit = min(max(int(request.args.get('limit', 25)), 1), 200)

        except ValueError:

            limit = 25

        role_f = (request.args.get('role') or '').lower()

        actor_f = (request.args.get('actor') or '').strip().lower()

        search = (request.args.get('search') or '').lower()

        rows = []

        for ev in PRINCIPAL_DEMO_STATE['auditEvents']:

            if role_f and role_f != 'all' and (ev.get('actor_role') or '').lower() != role_f:

                continue

            if actor_f:

                md_raw = ev.get('metadata_json') or '{}'

                try:

                    md_val = json.loads(md_raw)

                except Exception:

                    md_val = {}

                actor_label = (md_val.get('actorName') or '').lower()

                if actor_f not in (ev.get('actor_id') or '').lower() and actor_f not in actor_label:

                    continue

            if search:

                hay = f"{ev.get('action','')} {ev.get('reason','')} {ev.get('entity_id','')}".lower()

                if search not in hay:

                    continue

            rows.append(_demo_event_out(ev))

            if len(rows) >= limit:

                break

        return jsonify({'status': 'success', 'mode': 'demo', 'data': rows, 'meta': {'total': len(rows)}})

    limit = min(max(int(request.args.get('limit', 25)), 1), 200)

    role_filter = (request.args.get('role') or '').lower()

    search = (request.args.get('search') or '').lower()

    clauses, args = ['1=1'], []

    if role_filter and role_filter != 'all':

        clauses.append('actor_role=?'); args.append(role_filter)

    if search:

        clauses.append('(LOWER(action) LIKE ? OR LOWER(reason) LIKE ? OR LOWER(entity_id) LIKE ?)')

        like = f'%{search}%'

        args.extend([like, like, like])

    events = ACADEMIC.query(

        f"SELECT * FROM audit_events WHERE {' AND '.join(clauses)} ORDER BY id DESC LIMIT ?", (*args, limit))

    return jsonify({'status': 'success', 'data': [dict(e) for e in events]})



@app.route('/api/principal/stats', methods=['GET'])

def principal_stats():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    if PRINCIPAL_DEMO_MODE:

        return jsonify({'status': 'success', 'mode': 'demo', 'data': _demo_stats_payload(user)})



    queue = build_principal_queue()

    counts = _approval_counts(queue)

    gpas = [ACADEMIC.aggregate_gpa(s['id']) for s in DB['students'][:20]]

    gpas = [g for g in gpas if isinstance(g, (int, float)) and g > 0]

    avg_gpa = round(sum(gpas) / len(gpas), 2) if gpas else None

    recent = ACADEMIC.query("SELECT * FROM audit_events WHERE actor_role IN ('principal','admin') ORDER BY id DESC LIMIT 6")

    return jsonify({

        'status': 'success',

        'data': {

            'totalStudents': len(DB['students']),

            'totalTeachers': len(DB['teachers']),

            'totalClasses': len(DB['classes']),

            'activeServiceRequests': len([r for r in DB['serviceRequests'] if r.get('status') in ('open', 'pending', 'in_progress')]),

            'pendingApprovals': counts['pending'],

            'needsCorrection': counts['needs_correction'],

            'publishedGradeRecords': ACADEMIC.one("SELECT COUNT(*) AS n FROM grades WHERE workflow='published'")['n'],

            'draftGradeRecords': ACADEMIC.one("SELECT COUNT(*) AS n FROM grades WHERE workflow IN ('draft','submitted','returned')")['n'],

            'averageGpa': avg_gpa,

            'recentActions': [dict(e) for e in recent],

        }

    })



# ── PRINCIPAL STUDENT RECORDS & AUTHORIZED EDITS ──

@app.route('/api/principal/roster/students', methods=['GET'])

def principal_roster_students():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    if PRINCIPAL_DEMO_MODE:

        _demo_sync_student_rollups()

        search = (request.args.get('search') or '').lower()

        class_filter = (request.args.get('class') or '').strip()

        rows = []

        for s in PRINCIPAL_DEMO_STATE['students']:

            if class_filter and s.get('class') != class_filter:

                continue

            if search and search not in str(s.get('name', '')).lower() and search not in str(s.get('id', '')).lower():

                continue

            rows.append(dict(s))

        classes = sorted({s.get('class') for s in PRINCIPAL_DEMO_STATE['students'] if s.get('class')})

        return jsonify({'status': 'success', 'mode': 'demo', 'data': rows, 'classes': classes, 'meta': {'total': len(rows)}})

    search = (request.args.get('search') or '').lower()

    class_filter = (request.args.get('class') or '').strip()

    rows = []

    for s in DB['students']:

        matches_class = s.get('class') == class_filter or any(e.get('class') == class_filter or e.get('class_id') == class_filter for e in (s.get('enrollments') or []))
        if class_filter and not matches_class:

            continue

        if search and search not in str(s.get('name', '')).lower() and search not in str(s.get('id', '')).lower():

            continue

        rows.append({**s,

                     'gpaLive': ACADEMIC.aggregate_gpa(s['id']),

                     'openRequests': len([r for r in DB['serviceRequests'] if r.get('studentId') == s['id'] and r.get('status') in ('open', 'pending', 'in_progress')])})

    classes = sorted({s.get('class') for s in DB['students'] if s.get('class')})

    return jsonify({'status': 'success', 'data': rows, 'classes': classes, 'meta': {'total': len(rows)}})



STUDENT_EDITABLE_FIELDS = ('name', 'gender', 'grade', 'class', 'status', 'parentEmail', 'parentName', 'advisor', 'enrollments')



@app.route('/api/principal/roster/students/<student_id>', methods=['PUT'])

def principal_edit_student(student_id):

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    if PRINCIPAL_DEMO_MODE:

        data = request.get_json(silent=True) or {}

        reason = (data.get('reason') or '').strip()

        if not reason:

            return _academic_error('REASON_REQUIRED', 'A written reason is mandatory for official record corrections')

        student = next((s for s in PRINCIPAL_DEMO_STATE['students'] if s['id'] == student_id), None)

        if not student:

            return _academic_error('NOT_FOUND', 'Demo student not found', 404)

        changes = {k: data[k] for k in STUDENT_EDITABLE_FIELDS if k in data and str(data[k]) != str(student.get(k))}

        if not changes:

            return _academic_error('NO_CHANGES', 'No field values actually changed')

        previous = {k: student.get(k) for k in changes}

        student.update(changes)

        _demo_audit(user, 'PRINCIPAL_STUDENT_RECORD_EDIT', 'student', student_id, reason,

                    {'changes': changes, 'previous': previous})

        return jsonify({'status': 'success', 'mode': 'demo', 'data': dict(student),

                        'message': 'Demo student record updated and audited'})

    data = request.get_json(silent=True) or {}

    reason = (data.get('reason') or '').strip()

    if not reason:

        return _academic_error('REASON_REQUIRED', 'A written reason is mandatory for official record corrections')

    student = _student(student_id)

    if not student:

        return _academic_error('NOT_FOUND', 'Student not found', 404)

    changes = {k: data[k] for k in STUDENT_EDITABLE_FIELDS if k in data and str(data[k]) != str(student.get(k))}

    if not changes:

        return _academic_error('NO_CHANGES', 'No field values actually changed')

    previous = {k: student.get(k) for k in changes}

    student.update(changes)

    if 'enrollments' in changes:
        try:
            for enr in student.get('enrollments', []):
                ACADEMIC.enroll_student(
                    student_id=student_id,
                    class_id=enr.get('class_id', f"cls-{enr.get('class', '').lower()}"),
                    academic_year_id=f"ay-{enr.get('academic_year', '2025-26')}",
                    status=enr.get('status', 'active'),
                    department_id=enr.get('department_id', ''),
                    grade=enr.get('grade', '')
                )
        except Exception:
            pass

    _persist_students()

    ACADEMIC.audit(user['id'], user['role'], 'PRINCIPAL_STUDENT_RECORD_EDIT', 'student', student_id, reason,

                   {'actorName': _actor_label(user), 'changes': changes, 'previous': previous})

    return jsonify({'status': 'success', 'data': student, 'message': 'Student record updated and audited'})



@app.route('/api/principal/roster/students', methods=['POST'])

def principal_add_student():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    from uuid import uuid4

    data = request.get_json(silent=True) or {}

    name = str(data.get('name') or '').strip()

    if not name:

        return _academic_error('MISSING_FIELDS', 'Full name is required to register a student')

    cls = str(data.get('class') or '').strip()

    grade = str(data.get('grade') or '').strip() or ('Grade ' + cls[:-1] if cls and cls[-1].isalpha() else cls)

    try:

        gpa = float(data.get('gpa') or 0)

    except (TypeError, ValueError):

        return _academic_error('BAD_NUMBER', 'GPA must be a number')

    status_val = str(data.get('status') or 'active').strip().lower() or 'active'

    # Opaque internal key only — never a school-facing Student ID (AGENTS.md).
    new_id = 'SID-' + uuid4().hex[:12]

    pool = PRINCIPAL_DEMO_STATE['students'] if PRINCIPAL_DEMO_MODE else DB['students']

    student = {

        'id': new_id,

        'name': name,

        'gender': str(data.get('gender') or 'M').strip() or 'M',

        'grade': grade,

        'class': cls,

        'gpa': gpa,

        'status': status_val,

        'parentEmail': str(data.get('parentEmail') or '').strip(),

        'parentName': str(data.get('parentName') or '').strip(),

        'advisor': str(data.get('advisor') or '').strip()

    }

    pool.insert(0, student)

    _persist_students()

    if PRINCIPAL_DEMO_MODE:

        _demo_audit(user, 'PRINCIPAL_STUDENT_REGISTERED', 'student', new_id, str(data.get('reason') or 'Student registry addition'), {'changes': student})

        return jsonify({'status': 'success', 'mode': 'demo', 'data': dict(student), 'message': 'Student added to registry'})

    ACADEMIC.audit(user['id'], user['role'], 'PRINCIPAL_STUDENT_REGISTERED', 'student', new_id, str(data.get('reason') or 'Student registry addition'),

                   {'actorName': _actor_label(user), 'changes': student})

    return jsonify({'status': 'success', 'data': student, 'message': 'Student added to registry'})



# ── PRINCIPAL FACULTY OVERSIGHT ──

@app.route('/api/principal/roster/teachers', methods=['GET'])

def principal_roster_teachers():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    if PRINCIPAL_DEMO_MODE:

        search = (request.args.get('search') or '').lower()

        dept = (request.args.get('department') or '').strip()

        pend, pub = {}, {}

        for grp in PRINCIPAL_DEMO_STATE['gradebookGroups']:

            for tid in (grp.get('teacherIds') or '').split(','):

                if not tid:

                    continue

                if grp['status'] == 'pending':

                    pend[tid] = pend.get(tid, 0) + 1

                elif grp['status'] == 'approved':

                    pub[tid] = pub.get(tid, 0) + 1

        rows = []

        for t in PRINCIPAL_DEMO_STATE['teachers']:

            if dept and t.get('department') != dept:

                continue

            if search and search not in str(t.get('name', '')).lower() and search not in str(t.get('id', '')).lower() and search not in str(t.get('subject', '')).lower():

                continue

            prof = _demo_teacher_profile(t)

            rows.append({**prof, 'pendingGradeRecords': pend.get(t['id'], 0),

                         'publishedGradeRecords': pub.get(t['id'], 0)})

        return jsonify({'status': 'success', 'mode': 'demo', 'data': rows, 'meta': {'total': len(rows)}})

    pending_by_teacher = {}

    for grp in _grade_submission_groups():

        for tid in (grp['teacher_ids'] or '').split(','):

            if tid:

                pending_by_teacher[tid] = pending_by_teacher.get(tid, 0) + grp['records']

    published_by_teacher = {r['recorded_by']: r['n'] for r in ACADEMIC.query(

        "SELECT recorded_by, COUNT(*) AS n FROM grades WHERE workflow='published' GROUP BY recorded_by")}

    rows = []

    for t in DB['teachers']:

        rows.append({**t,

                     'pendingGradeRecords': pending_by_teacher.get(t.get('id'), 0),

                     'publishedGradeRecords': published_by_teacher.get(t.get('id'), 0)})

    return jsonify({'status': 'success', 'data': rows, 'meta': {'total': len(rows)}})



# ── PRINCIPAL FACULTY REGISTRY: ADD / EDIT (demo-aware) ──

TEACHER_EDITABLE_FIELDS = ('name', 'subject', 'department', 'email', 'role', 'status', 'classesAssigned', 'yearsAtSchool', 'phone', 'employmentType', 'contractEnd', 'code', 'gender', 'position', 'category', 'rank', 'specialization', 'target', 'max_daily', 'notes', 'employee_id')



@app.route('/api/principal/roster/teachers', methods=['POST'])

def principal_add_teacher():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    data = request.get_json(silent=True) or {}

    name = str(data.get('name') or '').strip()

    dept = str(data.get('department') or '').strip()

    subject = str(data.get('subject') or '').strip()

    email = str(data.get('email') or '').strip()

    if not name or not dept or not subject or not email:

        return _academic_error('MISSING_FIELDS', 'Name, department, subject and email are required to register a teacher')

    pool = PRINCIPAL_DEMO_STATE['teachers'] if PRINCIPAL_DEMO_MODE else DB['teachers']

    if any(str(t.get('email', '')).lower() == email.lower() for t in pool):

        return _academic_error('DUPLICATE_EMAIL', 'An educator with this email already exists in the registry')

    maxn = 0

    for t in pool:

        m = re.match(r'^T-(\d+)$', str(t.get('id') or ''))

        if m: maxn = max(maxn, int(m.group(1)))

    try:

        classes_assigned = int(data.get('classesAssigned') or 0)

        years_at_school = int(data.get('yearsAtSchool') or 0)

    except (TypeError, ValueError):

        return _academic_error('BAD_NUMBER', 'classesAssigned and yearsAtSchool must be whole numbers')

    teacher = {

        'id': 'T-%03d' % (maxn + 1),

        'name': name,

        'subject': subject,

        'department': dept,

        'email': email,

        'role': str(data.get('role') or 'Faculty').strip(),

        'status': str(data.get('status') or 'active').strip(),

        'classesAssigned': classes_assigned,

        'yearsAtSchool': years_at_school,

    }

    pool.append(teacher)

    if PRINCIPAL_DEMO_MODE:

        _demo_audit(user, 'PRINCIPAL_TEACHER_REGISTERED', 'teacher', teacher['id'], 'Faculty registry addition', {'changes': teacher})

        return jsonify({'status': 'success', 'mode': 'demo', 'data': dict(teacher), 'message': 'Teacher added to registry'})

    ACADEMIC.audit(user['id'], user['role'], 'PRINCIPAL_TEACHER_REGISTERED', 'teacher', teacher['id'], 'Faculty registry addition',

                   {'actorName': _actor_label(user), 'changes': teacher})

    return jsonify({'status': 'success', 'data': teacher, 'message': 'Teacher added to registry'})



@app.route('/api/principal/roster/teachers/<teacher_id>', methods=['PUT'])

def principal_edit_teacher(teacher_id):

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    data = request.get_json(silent=True) or {}

    pool = PRINCIPAL_DEMO_STATE['teachers'] if PRINCIPAL_DEMO_MODE else DB['teachers']

    teacher = next((t for t in pool if str(t.get('id')) == str(teacher_id)), None)

    if not teacher:
        return _academic_error('NOT_FOUND', 'Teacher not found in registry', 404)

    changes = {}

    # Handle dynamic teaching assignments if provided
    if 'assignments' in data and isinstance(data['assignments'], list):
        asgns = data['assignments']
        teacher['assignments'] = asgns
        c_list = []
        s_list = []
        for a in asgns:
            c_code = (a.get('class') or '').replace('Grade ', '').strip()
            if c_code and c_code not in c_list:
                c_list.append(c_code)
            s_name = (a.get('subject') or '').strip()
            if s_name and s_name not in s_list:
                s_list.append(s_name)
        teacher['classes'] = c_list
        teacher['classesAssigned'] = len(c_list)
        if s_list:
            teacher['subjects'] = s_list
            teacher['subject'] = s_list[0]
        try:
            for a in asgns:
                c_code = (a.get('class') or '').replace('Grade ', '').strip()
                cid = a.get('class_id') or f"cls-{c_code.lower()}"
                s_id = a.get('subject_id') or f"sub-{(a.get('subject') or 'gen').lower()[:6]}"
                d_id = a.get('department_id') or a.get('department') or ''
                g_val = a.get('grade') or ''
                ACADEMIC.assign_teacher(teacher_id, cid, s_id, 'ay-2025-26', d_id, g_val)
        except Exception:
            pass
        changes['assignments'] = asgns

    for k in TEACHER_EDITABLE_FIELDS:
        if k not in data or k == 'assignments':
            continue
        val = data[k]
        if k in ('classesAssigned', 'yearsAtSchool', 'target', 'max_daily'):
            try:
                val = int(val or 0)
            except (TypeError, ValueError):
                return _academic_error('BAD_NUMBER', '%s must be whole numbers' % k)
        else:
            val = str(val or '').strip()
            if not val and k in ('name', 'department', 'subject', 'email'):
                return _academic_error('EMPTY_FIELD', 'Field "%s" cannot be blank' % k)
        if str(val) != str(teacher.get(k)):
            changes[k] = val

    if not changes:
        return _academic_error('NO_CHANGES', 'No field values actually changed')

    previous = {k: teacher.get(k) for k in changes}
    teacher.update(changes)

    try:
        from user_management_api import _save_overlay
        _save_overlay('teacher')
    except Exception:
        pass

    if PRINCIPAL_DEMO_MODE:

        _demo_audit(user, 'PRINCIPAL_TEACHER_RECORD_EDIT', 'teacher', teacher_id, 'Faculty registry management',

                    {'changes': changes, 'previous': previous})

        return jsonify({'status': 'success', 'mode': 'demo', 'data': dict(teacher), 'message': 'Teacher record updated and audited'})

    ACADEMIC.audit(user['id'], user['role'], 'PRINCIPAL_TEACHER_RECORD_EDIT', 'teacher', teacher_id, 'Faculty registry management',

                   {'actorName': _actor_label(user), 'changes': changes, 'previous': previous})

    return jsonify({'status': 'success', 'data': teacher, 'message': 'Teacher record updated and audited'})



# ════════════════════════════════════════════════════════════════════
# PROFILE HUB — Teacher Profiles & Student Profiles (demo-aware)
#
# Powers the dedicated Teacher Profiles / Student Profiles pages in
# the Principal and Admin portals. Every route re-checks permissions
# server-side; frontend visibility is never the only gate.
# ════════════════════════════════════════════════════════════════════

PROFILE_DOC_EXT = {'.pdf', '.png', '.jpg', '.jpeg', '.webp'}
PROFILE_DOC_MAX_BYTES = 5 * 1024 * 1024
PROFILE_DOCS_DIR = os.path.join(ROOT, 'assets', 'uploads', 'profile-docs')


def _profile_owner_pool(kind):
    src = PRINCIPAL_DEMO_STATE if PRINCIPAL_DEMO_MODE else DB
    return src['teachers'] if kind == 'teacher' else src['students']


def _profile_find(kind, owner_id):
    return next((x for x in _profile_owner_pool(kind) if str(x.get('id')) == str(owner_id)), None)


def _profile_docs_store():
    src = PRINCIPAL_DEMO_STATE if PRINCIPAL_DEMO_MODE else DB
    return src.setdefault('profileDocs', [])


def _profile_docs_for(kind, owner_id):
    return [d for d in _profile_docs_store()
            if d.get('ownerType') == kind and str(d.get('ownerId')) == str(owner_id)]


def _profile_activity(entity_id, limit=14):
    owner_id = str(entity_id)
    try:
        if PRINCIPAL_DEMO_MODE:
            evs = [ev for ev in PRINCIPAL_DEMO_STATE['auditEvents']
                   if str(ev.get('entity_id')) == owner_id][:limit]
            return [_demo_event_out(ev) for ev in evs]
        rows = ACADEMIC.query(
            "SELECT * FROM audit_events WHERE entity_id=? ORDER BY id DESC LIMIT ?", (owner_id, limit))
        return [dict(r) for r in rows]
    except Exception:
        return []


def _profile_audit(user, action, kind, owner_id, reason, meta):
    if PRINCIPAL_DEMO_MODE:
        _demo_audit(user, action, kind, owner_id, reason, meta)
    else:
        ACADEMIC.audit(user['id'], user['role'], action, kind, owner_id, reason, meta)


@app.route('/api/principal/roster/teachers/<teacher_id>', methods=['GET'])

def principal_teacher_profile(teacher_id):

    user, error = _academic_require(('principal', 'admin'))
    if error: return error
    teacher = _profile_find('teacher', teacher_id)
    if not teacher:
        return _academic_error('NOT_FOUND', 'Teacher not found in registry', 404)

    pend = pub = 0
    if PRINCIPAL_DEMO_MODE:
        for grp in PRINCIPAL_DEMO_STATE['gradebookGroups']:
            if str(teacher_id) in (grp.get('teacherIds') or '').split(','):
                if grp['status'] == 'pending':
                    pend += 1
                elif grp['status'] == 'approved':
                    pub += 1
        profile = _demo_teacher_profile(teacher)
    else:
        profile = dict(teacher)
        students = DB['students']
        hits = lambda s: s.get('advisor') in (str(teacher_id), teacher.get('name'))
        classes = sorted({s.get('class') for s in students if hits(s) and s.get('class')})
        profile.update({
            'subjects': [teacher.get('subject')],
            'classesTaught': classes or ['—'],
            'homeroom': classes[0] if classes else '—',
            'adviseeCount': len([s for s in students if hits(s)]),
            'employmentType': teacher.get('employmentType') or 'Full-time',
            'phone': teacher.get('phone') or '—',
            'avatarUrl': _demo_avatar(teacher.get('name')),
        })
        for grp in _grade_submission_groups():
            if str(teacher_id) in (grp['teacher_ids'] or '').split(','):
                pend += grp['records']
        rows = ACADEMIC.query(
            "SELECT COUNT(*) AS n FROM grades WHERE workflow='published' AND recorded_by=?", (str(teacher_id),))
        pub = rows[0]['n'] if rows else 0

    profile['pendingGradeRecords'] = pend
    profile['publishedGradeRecords'] = pub
    profile['documents'] = _profile_docs_for('teacher', teacher_id)
    profile['activity'] = _profile_activity(teacher_id)
    return jsonify({'status': 'success', 'mode': 'demo' if PRINCIPAL_DEMO_MODE else 'live', 'data': profile})


@app.route('/api/principal/roster/students/<student_id>', methods=['GET'])

def principal_student_profile(student_id):

    user, error = _academic_require(('principal', 'admin'))
    if error: return error
    student = _profile_find('student', student_id)
    if not student:
        return _academic_error('NOT_FOUND', 'Student not found in roster', 404)

    sid = str(student_id)
    data = dict(student)
    data['avatarUrl'] = _demo_avatar(student.get('name'))
    if PRINCIPAL_DEMO_MODE:
        teachers = PRINCIPAL_DEMO_STATE['teachers']
        data['advisorName'] = next((t['name'] for t in teachers if t.get('id') == student.get('advisor')),
                                   student.get('advisor') or '—')
        data['grades'] = _demo_grades_for(sid)
        data['guardian'] = next((g for g in _demo_guardian_profiles()
                                 if any(ls.get('id') == sid for ls in g['linkedStudents'])), None)
        service_requests = [r for r in PRINCIPAL_DEMO_STATE['serviceRequests'] if r.get('studentId') == sid]
        transcripts = [dict(t) for t in PRINCIPAL_DEMO_STATE['transcripts'] if t.get('studentId') == sid]
    else:
        teachers = DB['teachers']
        data['advisorName'] = next((t['name'] for t in teachers
                                    if t.get('id') == student.get('advisor') or t.get('name') == student.get('advisor')),
                                   student.get('advisor') or '—')
        grows = ACADEMIC.query(
            "SELECT g.*, a.title AS assessmentTitle, a.category AS assessmentCategory, "
            "a.max_score AS assessmentMaxScore, s.name AS subjectName "
            "FROM grades g "
            "LEFT JOIN assessments a ON a.id = g.assessment_id "
            "LEFT JOIN subjects s ON s.id = a.subject_id "
            "WHERE g.student_id=? ORDER BY g.id DESC LIMIT 40", (sid,))
        data['grades'] = [dict(r) for r in grows]
        # Live GPA derived only from actually graded, scored assessments.
        pct_scores = []
        for g in data['grades']:
            if str(g.get('state') or '') != 'graded' or g.get('score') is None:
                continue
            max_score = g.get('assessmentMaxScore') or g.get('maxScore')
            try:
                max_score = float(max_score) if max_score else 100.0
                if max_score <= 0:
                    max_score = 100.0
                pct_scores.append(max(0.0, min(100.0, float(g['score']) / max_score * 100.0)))
            except (TypeError, ValueError):
                continue
        if pct_scores:
            data['gpaLive'] = round(min(4.0, max(0.0, (sum(pct_scores) / len(pct_scores)) / 25.0)), 2)
        data['guardian'] = {'id': 'PG-' + sid[-3:], 'name': student.get('parentName'),
                            'email': student.get('parentEmail'),
                            'linkedStudents': [{'id': sid, 'name': student.get('name'), 'class': student.get('class')}]}
        service_requests = [r for r in DB.get('serviceRequests', []) if r.get('studentId') == sid]
        transcripts = [t for t in DB.get('transcripts', []) if t.get('studentId') == sid]

    data['serviceRequests'] = service_requests
    data['transcripts'] = transcripts
    data['openRequests'] = len([r for r in service_requests
                                if str(r.get('status', '')).lower() in ('open', 'pending', 'in_progress')])
    data['documents'] = _profile_docs_for('student', sid)
    data['activity'] = _profile_activity(sid)

    # Ensure structured enrollments list is present
    if not data.get('enrollments'):
        try:
            sql_enrs = ACADEMIC.get_student_enrollments(sid)
            if sql_enrs:
                enrs = []
                for se in sql_enrs:
                    cid = se.get('class_id')
                    cl_obj = next((c for c in DB.get('classes', []) if c.get('id') == cid), None)
                    d_obj = next((d for d in DB.get('departments', []) if d.get('id') == se.get('department_id') or (cl_obj and d.get('id') == cl_obj.get('department_id'))), None)
                    enrs.append({
                        'department': (d_obj and d_obj.get('name')) or (cl_obj and cl_obj.get('department')) or se.get('department_id') or 'Academic Department',
                        'department_id': se.get('department_id') or (d_obj and d_obj.get('id')) or '',
                        'grade': se.get('grade') or (cl_obj and f"Grade {cl_obj.get('grade')}") or student.get('grade', 'Grade 10'),
                        'class': (cl_obj and cl_obj.get('name', '').replace('Grade ', '')) or se.get('class_id', ''),
                        'class_id': cid,
                        'academic_year': se.get('academic_year_id', 'ay-2025-26').replace('ay-', ''),
                        'status': se.get('status', 'active')
                    })
                data['enrollments'] = enrs
        except Exception:
            pass

    # No fabricated department or class when enrollment records are absent.

    return jsonify({'status': 'success', 'mode': 'demo' if PRINCIPAL_DEMO_MODE else 'live', 'data': data})


@app.route('/api/principal/profile-docs', methods=['GET'])

def profile_docs_list():

    user, error = _academic_require(('principal', 'admin'))
    if error: return error
    kind = (request.args.get('ownerType') or '').strip()
    owner = (request.args.get('ownerId') or '').strip()
    if kind not in ('teacher', 'student') or not owner:
        return _academic_error('BAD_REQUEST', 'ownerType (teacher|student) and ownerId are required')
    if not _profile_find(kind, owner):
        return _academic_error('NOT_FOUND', 'Profile owner not found', 404)
    rows = sorted(_profile_docs_for(kind, owner), key=lambda d: str(d.get('uploadedAt') or ''), reverse=True)
    return jsonify({'status': 'success', 'data': rows, 'meta': {'total': len(rows)}})


@app.route('/api/principal/profile-docs', methods=['POST'])

def profile_docs_upload():

    user, error = _academic_require(('principal', 'admin'))
    if error: return error
    kind = (request.form.get('ownerType') or '').strip()
    owner = (request.form.get('ownerId') or '').strip()
    category = (request.form.get('category') or 'General').strip()[:60]
    note = (request.form.get('note') or '').strip()[:240]
    if kind not in ('teacher', 'student') or not owner:
        return _academic_error('BAD_REQUEST', 'ownerType (teacher|student) and ownerId are required')
    if not _profile_find(kind, owner):
        return _academic_error('NOT_FOUND', 'Profile owner not found', 404)
    file = request.files.get('file')
    if not file or not file.filename:
        return _academic_error('NO_FILE', 'A document file is required')
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in PROFILE_DOC_EXT:
        return _academic_error('BAD_FILE_TYPE', 'Only PDF, PNG, JPG or WEBP documents are accepted')
    blob = file.read()
    if len(blob) > PROFILE_DOC_MAX_BYTES:
        return _academic_error('FILE_TOO_LARGE', 'Documents must not exceed 5 MB')
    safe_owner = re.sub(r'[^A-Za-z0-9._-]', '-', owner)[:48]
    safe_name = re.sub(r'[^A-Za-z0-9._-]', '_', os.path.basename(file.filename))[:80]
    doc_id = 'PDOC-' + uuid.uuid4().hex[:10]
    folder = os.path.join(PROFILE_DOCS_DIR, kind, safe_owner)
    os.makedirs(folder, exist_ok=True)
    stored = '%s_%s' % (doc_id, safe_name)
    try:
        with open(os.path.join(folder, stored), 'wb') as fh:
            fh.write(blob)
    except OSError as exc:
        return _academic_error('UPLOAD_FAILED', 'Could not store the document: %s' % exc, 500)
    rec = {'id': doc_id, 'ownerType': kind, 'ownerId': owner, 'category': category, 'note': note,
           'fileName': safe_name, 'fileUrl': '/assets/uploads/profile-docs/%s/%s/%s' % (kind, safe_owner, stored),
           'sizeKB': max(1, int(round(len(blob) / 1024.0))), 'mimeType': file.mimetype or '',
           'uploadedBy': user['id'], 'uploadedByName': _actor_label(user), 'uploadedByRole': user['role'],
           'uploadedAt': datetime.now().isoformat(timespec='seconds')}
    _profile_docs_store().append(rec)
    _profile_audit(user, 'PROFILE_DOCUMENT_UPLOADED', kind, owner, 'Document: %s' % safe_name,
                   {'actorName': _actor_label(user), 'docId': doc_id, 'category': category})
    return jsonify({'status': 'success', 'data': rec, 'message': 'Document uploaded'})


@app.route('/api/principal/profile-docs/<doc_id>', methods=['DELETE'])

def profile_docs_delete(doc_id):

    user, error = _academic_require(('principal', 'admin'))
    if error: return error
    store = _profile_docs_store()
    rec = next((d for d in store if str(d.get('id')) == str(doc_id)), None)
    if not rec:
        return _academic_error('NOT_FOUND', 'Document not found', 404)
    kind = rec.get('ownerType')
    owner = rec.get('ownerId')
    store.remove(rec)
    try:
        rel = str(rec.get('fileUrl') or '').lstrip('/')
        if rel:
            path = os.path.join(ROOT, *rel.split('/'))
            if os.path.isfile(path):
                os.remove(path)
    except OSError:
        pass
    _profile_audit(user, 'PROFILE_DOCUMENT_DELETED', kind, owner, 'Removed document: %s' % rec.get('fileName'),
                   {'actorName': _actor_label(user), 'docId': doc_id})
    return jsonify({'status': 'success', 'message': 'Document removed'})



# ── PRINCIPAL PARENT / GUARDIAN ROSTER (demo) ──

@app.route('/api/principal/roster/parents', methods=['GET'])

def principal_roster_parents():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    rows = _demo_guardian_profiles()

    if PRINCIPAL_DEMO_MODE:

        search = (request.args.get('search') or '').lower()

        relation = (request.args.get('relation') or '').strip()

        grade = (request.args.get('grade') or '').strip()

        if relation and relation != 'all':

            rows = [r for r in rows if r.get('relation') == relation]

        if grade and grade != 'all':

            rows = [r for r in rows if any(ls.get('grade') == grade for ls in r['linkedStudents'])]

        if search:

            def _hit(r):

                hay = ' '.join([str(r.get('name', '')), str(r.get('id', '')), str(r.get('email', '')),

                                str(r.get('occupation', '')), str(r.get('district', ''))]

                               + [str(ls.get('name', '')) + ' ' + str(ls.get('class', '')) for ls in r['linkedStudents']]).lower()

                return search in hay

            rows = [r for r in rows if _hit(r)]

        grades = sorted({ls.get('grade') for r in _demo_guardian_profiles() for ls in r['linkedStudents'] if ls.get('grade')})

        return jsonify({'status': 'success', 'mode': 'demo', 'data': rows, 'grades': grades, 'meta': {'total': len(rows)}})

    # Real mode: derive guardians from the live student roster.

    seen, rows = set(), []

    for s in DB['students']:

        pid = 'PG-' + str(s['id'])[-3:]

        if pid in seen:

            continue

        seen.add(pid)

        rows.append({'id': pid, 'name': s.get('parentName'), 'email': s.get('parentEmail'),

                     'linkedStudents': [{'id': s['id'], 'name': s.get('name'), 'class': s.get('class')}],

                     'avatarUrl': _demo_avatar(s.get('parentName') or s.get('name'))})

    return jsonify({'status': 'success', 'data': rows, 'meta': {'total': len(rows)}})





# ════════════════════════════════════════════════════════════════════

# DEMO-ONLY PRINCIPAL SUPPORT ENDPOINTS (used while PRINCIPAL_DEMO_MODE)

# These power the documents and student-detail views from the in-memory

# fixtures so the whole portal can be reviewed before real wiring.

# ════════════════════════════════════════════════════════════════════

@app.route('/api/principal/transcripts', methods=['GET'])

def principal_demo_transcripts():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    rows = []

    for t in PRINCIPAL_DEMO_STATE['transcripts']:

        rec = dict(t)

        rec.setdefault('fileName', f"transcript-{t.get('id','doc')}.pdf")

        rec.setdefault('uploadedAt', t.get('date'))

        rows.append(rec)

    return jsonify({'status': 'success', 'mode': 'demo', 'data': rows, 'meta': {'total': len(rows)}})



@app.route('/api/principal/service-requests', methods=['GET'])

def principal_demo_service_requests():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    category = (request.args.get('category') or '').strip().lower()

    student_id = (request.args.get('studentId') or '').strip()

    rows = []

    for r in PRINCIPAL_DEMO_STATE['serviceRequests']:

        if category and str(r.get('category', '')).lower() != category:

            continue

        if student_id and r.get('studentId') != student_id:

            continue

        rows.append(dict(r))

    return jsonify({'status': 'success', 'mode': 'demo', 'data': rows, 'meta': {'total': len(rows)}})



@app.route('/api/principal/grades', methods=['GET'])

def principal_demo_grades():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    student_id = (request.args.get('studentId') or '').strip()

    rows = _demo_grades_for(student_id) if student_id else []

    return jsonify({'status': 'success', 'mode': 'demo', 'data': rows, 'meta': {'total': len(rows)}})



@app.route('/api/principal/attendance-by-day', methods=['GET'])
def principal_attendance_by_day_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


@app.route('/api/principal/override-grade', methods=['POST'])

def principal_demo_override_grade():

    user, error = _academic_require(('principal', 'admin'))

    if error: return error

    data = request.get_json(silent=True) or {}

    grade_id = data.get('gradeId')

    reason = (data.get('reason') or '').strip()

    if not grade_id:

        return _academic_error('NOT_FOUND', 'Missing grade reference', 404)

    if not reason:

        return _academic_error('REASON_REQUIRED', 'A written reason is mandatory for grade overrides')

    try:

        new_score = int(data.get('score'))

    except (TypeError, ValueError):

        return _academic_error('INVALID_SCORE', 'Score must be a number')

    previous = PRINCIPAL_DEMO_STATE['gradeOverrides'].get(grade_id)

    PRINCIPAL_DEMO_STATE['gradeOverrides'][grade_id] = new_score

    _demo_audit(user, 'PRINCIPAL_GRADE_OVERRIDE', 'grade', str(grade_id), reason,

                {'gradeId': grade_id, 'newScore': new_score, 'previous': previous})

    updated = {'id': grade_id, 'score': new_score, 'maxScore': 100, 'percentage': new_score,

               'letterGrade': _demo_grade_band(new_score), 'workflow': 'published',

               'overrideNote': reason}

    return jsonify({'status': 'success', 'mode': 'demo', 'data': updated,

                    'message': 'Demo grade override recorded in the management audit trail'})





# ── TEACHER / PRINCIPAL GRADEBOOK CLEARANCE SYNC ──

@app.route('/api/academic/gradebook/clearance-status', methods=['GET'])

def academic_gradebook_clearance_status():

    class_id = request.args.get('classId', 'cls-10a')

    period_id = request.args.get('periodId', 'gp-q1')



    queue = build_principal_queue()

    matching_item = next((it for it in queue if it.get('classId') == class_id or it.get('id') == f"grade:{class_id}:{period_id}"), None)



    row = ACADEMIC.one("""

        SELECT g.workflow, g.updated_at 

        FROM grades g 

        JOIN assessments a ON a.id = g.assessment_id 

        WHERE a.class_id = ? 

        ORDER BY g.updated_at DESC LIMIT 1

    """, (class_id,))



    workflow = (row and row.get('workflow')) or 'draft'

    status = 'draft'

    decision_note = ''

    decided_by = 'Dr. Ly Bunheng'

    decided_at = ''



    if matching_item:

        status = matching_item.get('status', 'pending')

        decision_note = matching_item.get('decisionNote', '')

        decided_by = matching_item.get('decidedBy', 'Dr. Ly Bunheng')

        decided_at = matching_item.get('decidedAt', '')

        if status == 'approved':

            workflow = 'published'

        elif status == 'needs_correction':

            workflow = 'returned'

        elif status == 'pending':

            workflow = 'submitted'

    else:

        if workflow == 'published':

            status = 'approved'

        elif workflow == 'returned':

            status = 'needs_correction'

        elif workflow == 'submitted':

            status = 'pending'



    labels = {

        'published': 'Verified & Published by Academic Principal',

        'submitted': 'Pending Principal Clearance',

        'returned': 'Revisions Requested by Principal',

        'draft': 'Draft · Not Yet Submitted for Clearance'

    }



    return jsonify({

        'status': status,

        'workflow': workflow,

        'label': labels.get(workflow, 'Draft'),

        'decisionNote': decision_note,

        'decidedBy': decided_by,

        'decidedAt': decided_at,

        'classId': class_id,

        'periodId': period_id

    }), 200



@app.route('/api/academic/gradebook/submit-clearance', methods=['POST'])

def academic_gradebook_submit_clearance():

    data = request.get_json(silent=True) or {}

    class_id = data.get('classId', 'cls-10a')

    period_id = data.get('periodId', 'gp-q1')



    ACADEMIC.execute("""

        UPDATE grades SET workflow='submitted', updated_at=? 

        WHERE assessment_id IN (SELECT id FROM assessments WHERE class_id=?)

    """, (ACADEMIC.now(), class_id))



    ACADEMIC.audit('tch-jenkins', 'teacher', 'TEACHER_SUBMIT_CLEARANCE', 'gradebook', class_id, 'Submitted gradebook for Principal clearance', {'classId': class_id, 'periodId': period_id})



    return jsonify({'status': 'pending', 'workflow': 'submitted', 'message': 'Gradebook submitted to Academic Principal for Executive Clearance.'}), 200



# ── ADMIN MANAGEMENT API ENDPOINTS ──

@app.route('/api/admin/stats', methods=['GET'])
def admin_stats():
    # Real live data aggregation across NGIS database
    import time as _time
    _t0 = _time.time()
    std_count = len(DB.get('students', []))
    tch_count = len(DB.get('teachers', []))
    stf_count = len(DB.get('staff', [])) + len(DB.get('principals', []))
    cls_count = len(DB.get('classes', []))
    grd_count = len(DB.get('grades', []))
    tt_count = len(DB.get('timetables', []))
    tt_classes = len({t.get('classId') for t in DB.get('timetables', []) if t.get('classId')})

    # User accounts breakdown from store
    acc_total = 0
    acc_active = 0
    acc_pending = 0
    acc_by_role = {'students': 0, 'teachers': 0, 'staff': 0, 'principals': 0, 'admins': 0}
    account_pending_actions = []
    audit_recent = []
    audit_total = 0
    user_acc_path = os.path.join(ROOT, 'data', 'user_accounts.json')
    if os.path.exists(user_acc_path):
        try:
            with open(user_acc_path, 'r', encoding='utf-8') as f:
                udata = json.load(f)
                accs = udata.get('accounts', [])
                acc_total = len(accs)
                acc_active = sum(1 for a in accs if a.get('status') == 'active')
                acc_pending = sum(1 for a in accs if a.get('status') == 'pending_activation')
                audit_log_full = udata.get('audit_log', [])
                audit_total = len(audit_log_full)
                audit_recent = audit_log_full[-10:]
                audit_recent.reverse()
                role_key = {'student': 'students', 'teacher': 'teachers', 'staff': 'staff', 'principal': 'principals', 'admin': 'admins'}
                for a in accs:
                    key = role_key.get(str(a.get('person_type', '')).lower())
                    if key:
                        acc_by_role[key] += 1
                    if a.get('status') == 'pending_activation':
                        account_pending_actions.append({
                            'kind': 'account',
                            'name': a.get('name') or a.get('username') or 'Pending account',
                            'detail': 'Password activation pending'
                        })
        except Exception:
            pass

    # Pending teacher update requests
    tur_pending = 0
    tur_pending_actions = []
    tur_path = os.path.join(ROOT, 'data', 'teacher_update_requests.json')
    if os.path.exists(tur_path):
        try:
            with open(tur_path, 'r', encoding='utf-8') as f:
                tur_data = json.load(f)
                reqs = tur_data if isinstance(tur_data, list) else tur_data.get('requests', [])
                for r in reqs:
                    if r.get('status') == 'pending':
                        tur_pending += 1
                        tur_pending_actions.append({
                            'kind': 'teacher',
                            'name': r.get('teacherName') or 'Teacher',
                            'detail': r.get('fieldChanged') or 'Profile update pending'
                        })
        except Exception:
            pass

    # Pending student update requests
    sur_pending = 0
    sur_pending_actions = []
    sur_path = os.path.join(ROOT, 'data', 'student_update_requests.json')
    if os.path.exists(sur_path):
        try:
            with open(sur_path, 'r', encoding='utf-8') as f:
                sur_data = json.load(f)
                reqs = sur_data if isinstance(sur_data, list) else sur_data.get('requests', [])
                for r in reqs:
                    if r.get('status') == 'pending':
                        sur_pending += 1
                        sur_pending_actions.append({
                            'kind': 'student',
                            'name': r.get('studentName') or 'Student',
                            'detail': r.get('field') or 'Profile update pending'
                        })
        except Exception:
            pass

    total_pending = tur_pending + sur_pending + acc_pending

    # Pending service requests (admin service queue)
    sr_pending = 0
    sr_pending_actions = []
    sr_path = os.path.join(ROOT, 'data', 'service_requests.json')
    if os.path.exists(sr_path):
        try:
            with open(sr_path, 'r', encoding='utf-8') as f:
                sr_data = json.load(f)
                sreqs = sr_data if isinstance(sr_data, list) else sr_data.get('requests', [])
                for r in sreqs:
                    if str(r.get('status', '')).lower() in ('pending', 'open'):
                        sr_pending += 1
                        sr_pending_actions.append({
                            'kind': 'service',
                            'name': r.get('studentName') or r.get('requestedBy') or r.get('requester') or 'Service requester',
                            'detail': r.get('title') or 'Service request pending',
                            'href': 'admin-services.html',
                            'action': 'Process'
                        })
        except Exception:
            pass
    total_pending += sr_pending

    _href_by_kind = {
        'teacher': 'admin-teacher-profiles.html', 'student': 'admin-student-profiles.html',
        'account': 'admin-users-students.html', 'service': 'admin-services.html',
    }
    _action_by_kind = {'teacher': 'Review', 'student': 'Review', 'account': 'Activate', 'service': 'Process'}
    for a in tur_pending_actions + sur_pending_actions + account_pending_actions:
        a.setdefault('href', _href_by_kind.get(a.get('kind'), 'admin-logs.html'))
        a.setdefault('action', _action_by_kind.get(a.get('kind'), 'Review'))
    pending_actions = (tur_pending_actions + sur_pending_actions + account_pending_actions + sr_pending_actions)[:6]

    # Faculty credential completeness (teachers with full profile on file)
    _tcomplete = 0
    for t in DB.get('teachers', []):
        if t.get('email') and t.get('department') and (t.get('subjects') or t.get('classes')):
            _tcomplete += 1
    credential_pct = round(100.0 * _tcomplete / tch_count) if tch_count else 0

    # Staff & Leadership descriptor: role of the primary operational staff member
    staff_role = None
    if DB.get('staff'):
        staff_role = DB['staff'][0].get('role') or DB['staff'][0].get('position')
    if not staff_role and DB.get('principals'):
        staff_role = DB['principals'][0].get('role') or DB['principals'][0].get('position') or 'Principal'

    # Academic year / term / exam schedule terms from system configuration
    academic_year = None
    exam_terms = 0
    current_term = None
    syscfg_path = os.path.join(ROOT, 'data', 'system_configuration.json')
    if os.path.exists(syscfg_path):
        try:
            with open(syscfg_path, 'r', encoding='utf-8') as f:
                _cfg = json.load(f)
            years = _cfg.get('school_years') or []
            yr = next((y for y in years if y.get('isCurrent')), None)
            if not yr and years:
                yr = years[-1]
            if yr:
                academic_year = yr.get('year')
                exam_terms = yr.get('termsCount') or 0
        except Exception:
            pass
    if academic_year is None and DB.get('academic_years'):
        y0 = DB['academic_years'][-1] if isinstance(DB.get('academic_years'), list) else None
        if isinstance(y0, dict):
            academic_year = y0.get('year') or y0.get('label')
            exam_terms = y0.get('termsCount') or 0
    if not current_term:
        _m = datetime.now().month
        current_term = 'Semester 1' if 8 <= _m <= 12 else 'Semester 2'

    # Audit error entries (real error count from the audit log)
    audit_errors = 0
    for e in audit_recent:
        if str(e.get('status', '')).lower() == 'error' or str(e.get('level', '')).lower() == 'error':
            audit_errors += 1

    _latency_ms = round((_time.time() - _t0) * 1000)
    # Roles enforced by the NGIS identity model
    roles_enforced = 6  # admin, principal, teacher, staff, student, parent

    return jsonify({
        'data': {
            'students': std_count,
            'teachers': tch_count,
            'staff': stf_count,
            'parents': len(DB.get('parents', [])),
            'activeClasses': cls_count,
            'credentialPct': credential_pct,
            'staffRole': staff_role,
            'publishedGrades': grd_count,
            'pendingGrades': 0,
            'timetableSlots': tt_count,
            'timetableClasses': tt_classes,
            'examTerms': exam_terms,
            'academicYear': academic_year,
            'currentTerm': current_term,
            'pendingRequests': total_pending,
            'teacherPendingUpdates': tur_pending,
            'studentPendingUpdates': sur_pending,
            'servicePendingRequests': sr_pending,
            'pendingActions': pending_actions,
            'accounts': {
                'total': acc_total,
                'active': acc_active,
                'pending': acc_pending,
                'byRole': acc_by_role
            },
            'grades': grd_count,
            'timetables': tt_count,
            'recentActivity': audit_recent,
            'auditTotal': audit_total,
            'systemHealth': {
                'api': 'Operational',
                'database': 'Connected',
                'auth': 'Enforced',
                'storage': 'Ready',
                'latencyMs': _latency_ms,
                'roles': roles_enforced,
                'errors': audit_errors,
                'lastChecked': datetime.now().isoformat()
            }
        }
    })



@app.route('/api/admin/students', methods=['GET'])

def admin_students():
    user, error = _academic_require(('admin', 'principal', 'superadmin'))
    if error: return error
    rows = [s for s in DB['students'] if STUDENT_CLASSES.can_read(user, s)]
    return jsonify({'data': rows, 'meta': {'total': len(rows)}})



@app.route('/api/admin/teachers', methods=['GET'])

def admin_teachers():

    return jsonify({'data': DB['teachers'], 'meta': {'total': len(DB['teachers'])}})



@app.route('/api/admin/parents', methods=['GET'])

def admin_parents():

    return jsonify({'data': DB['parents'], 'meta': {'total': len(DB['parents'])}})



@app.route('/api/admin/audit', methods=['GET'])

def admin_audit():

    limit = int(request.args.get('limit', 50))

    logs = [

        {'id': 1, 'action': 'USER_LOGIN', 'actor': 'admin@ngis.edu.kh', 'target': 'Portal Auth', 'timestamp': datetime.now().isoformat(), 'status': 'SUCCESS'},

        {'id': 2, 'action': 'UPDATE_ROLE', 'actor': 'admin@ngis.edu.kh', 'target': 'TCH-001 Dr. Sarah Jenkins', 'timestamp': datetime.now().isoformat(), 'status': 'SUCCESS'},

        {'id': 3, 'action': 'PUBLISH_NEWS', 'actor': 'admin@ngis.edu.kh', 'target': 'School Sports Day 2026', 'timestamp': datetime.now().isoformat(), 'status': 'SUCCESS'},

    ]

    return jsonify({'data': logs[:limit], 'meta': {'total': len(logs)}})



@app.route('/api/announcements', methods=['GET', 'POST'])
def handle_announcements():
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        item = {
            'id': len(DB['news']) + 1,
            'title': data.get('title', 'Untitled'),
            'message': data.get('message', ''),
            'audience': data.get('audience', 'all'),
            'date': datetime.now().strftime('%Y-%m-%d'),
            'category': data.get('category', 'general'),
            'pinned': bool(data.get('pinned', False)),
            'published': True
        }
        DB['news'].insert(0, item)
        _save_news()
        return jsonify({'data': item}), 201
    return jsonify({'data': DB['news'], 'meta': {'total': len(DB['news'])}})

@app.route('/api/announcements/<int:id>', methods=['DELETE'])
def delete_announcement(id):
    idx = next((i for i, n in enumerate(DB['news']) if n['id'] == id), None)
    if idx is not None:
        DB['news'].pop(idx)
        _save_news()
        return jsonify({'data': None, 'message': 'Deleted'})
    return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Announcement not found'}}), 404



# ── STUDENT MANAGEMENT API ROUTES (MoEYS Standard Modules) ──
import student_management_api
student_management_api.register_student_mgmt_routes(app, DB)

# ── TEACHER MANAGEMENT API ROUTES (Faculty Oversight & Admin Modules) ──
import teacher_management_api
teacher_management_api.register_teacher_mgmt_routes(app, DB)

# ── DATA DICTIONARY API ROUTES (EMIS Reference Tables & Master Schema) ──
import data_dictionary_api
data_dictionary_api.register_dictionary_routes(app, DB)

# ── SYSTEM MANAGEMENT API ROUTES (System, School Year Config & Accounts) ──
import system_management_api
system_management_api.register_system_routes(app, DB)

# ── USER MANAGEMENT API ROUTES (Centralized Identity Administration) ──
import user_management_api
user_management_api.register_user_mgmt_routes(app)

# ── ROLES & ACCESS CONTROL API (roles, permissions, user overrides, gate) ──
import roles_permissions_api
import roles_permissions_ext
roles_permissions_api.register_roles_mgmt_routes(app)
roles_permissions_ext.register_roles_ext_routes(app)



# ── CLEAN ROUTE SHORTCUTS ──

@app.route('/admin')

@app.route('/admin/')

def route_admin():

    return send_from_directory(ROOT, 'pages/admin/admin.html')



@app.route('/teacher')

@app.route('/teacher/')

def route_teacher():

    return send_from_directory(ROOT, 'pages/teacher/teacher.html')



@app.route('/student')

@app.route('/student/')

def route_student():

    return send_from_directory(ROOT, 'pages/student/student.html')





@app.route('/staff')

@app.route('/staff/')

def route_staff():

    return redirect('/pages/admin/admin-services.html?portal=staff')



@app.route('/principal')

@app.route('/principal/')

def route_principal():

    return send_from_directory(ROOT, 'pages/principal/principal.html')



@app.route('/access-denied')

def route_access_denied():

    return send_from_directory(ROOT, 'pages/shared/access-denied.html')



# ── CATCH-ALL & STATIC SERVING ──

@app.get('/pages/principal/principal-timetables.html')
def redirect_principal_timetables():
    target = '/pages/principal/principal-timetable-builder.html'
    if request.query_string:
        target += '?' + request.query_string.decode('latin-1')
    return redirect(target, code=308)


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def catch_all(path):

    if not path:

        return send_from_directory(ROOT, 'index.html')

    

    # API endpoints that were not matched must return 404 JSON, NOT index.html!

    if path.startswith('api/') or path == 'api':

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': f'API route /{path} not found'}}), 404



    # Block direct unauthenticated static access to protected student report uploads.
    norm_path = path.replace('\\', '/').lstrip('/').lower()
    if norm_path.startswith('assets/uploads/transcripts'):
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Direct access to protected academic report files is prohibited. Use authenticated document endpoints.'}}), 403

    # Check if exact file exists on disk

    file_path = os.path.join(ROOT, path)

    if os.path.isfile(file_path):

        return send_from_directory(ROOT, path)



    # Static file extensions that do not exist -> 404

    if '.' in path:

        abort(404)



    return send_from_directory(ROOT, 'index.html')



@app.errorhandler(404)
def handle_404(e):
    req_id = f'REQ-{uuid.uuid4().hex[:8].upper()}'
    app.logger.warning(f'[{req_id}] 404 Not Found: {request.path}')
    if request.path.startswith('/api/') or request.path == '/api':
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': 'The requested campus resource could not be found. Your data is safe.',
                'request_id': req_id
            }
        }), 404
    if os.path.exists(os.path.join(ROOT, '404.html')):
        return send_from_directory(ROOT, '404.html'), 404
    return send_from_directory(ROOT, 'pages/shared/404.html'), 404

@app.errorhandler(500)
def handle_500(e):
    req_id = f'REQ-{uuid.uuid4().hex[:8].upper()}'
    app.logger.error(f'[{req_id}] 500 Internal Error on {request.path}: {e}')
    if request.path.startswith('/api/') or request.path == '/api':
        return jsonify({
            'error': {
                'code': 'SERVER_ERROR',
                'message': 'A temporary issue occurred while processing your request. Your data is safe. Please retry.',
                'request_id': req_id
            }
        }), 500
    # Canonical shared error page (Server Error 500 copy + Reload action)
    error_page = os.path.join(ROOT, 'pages', 'shared', 'error.html')
    if os.path.exists(error_page):
        return redirect(f'/pages/shared/error.html?code=500&req={req_id}')
    if os.path.exists(os.path.join(ROOT, '404.html')):
        return send_from_directory(ROOT, '404.html'), 500
    return jsonify({'error': {'code': 'SERVER_ERROR', 'request_id': req_id}}), 500




# ════════════════════════════════════════════════════════════════════
# PRINCIPAL CENTRAL MANAGEMENT SYSTEM API ROUTES (Highest School Authority)
# ════════════════════════════════════════════════════════════════════

@app.route('/api/classes/<class_id>', methods=['GET', 'PUT'])
def handle_single_class(class_id):
    c = next((item for item in DB['classes'] if item['id'] == class_id), None)
    if not c:
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': f'Class {class_id} not found'}}), 404
    
    if request.method == 'PUT':
        data = request.get_json(silent=True) or {}
        for key in ['name', 'grade', 'section', 'homeroomTeacher', 'room', 'studentCount', 'campus', 'status']:
            if key in data:
                c[key] = data[key]
        return jsonify({'status': 'success', 'message': 'Class details updated successfully', 'data': c})
    
    # Return class with enrolled students
    class_name = c['name'].replace('Grade ', '').strip()
    enrolled = [s for s in DB['students'] if s.get('class') == class_name or s.get('class') == c['name']]
    return jsonify({'data': c, 'students': enrolled, 'meta': {'enrolledTotal': len(enrolled)}})

@app.route('/api/departments', methods=['GET', 'POST'])
def get_departments():
    depts = DB.get('departments', [])
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        name = data.get('name', '').strip()
        code = data.get('code', '').strip().upper()
        if not name:
            return jsonify({'error': {'code': 'BAD_REQUEST', 'message': 'Department name is required'}}), 400
        dept_id = 'dept-' + (code.lower() if code else str(len(depts) + 1))
        new_dept = {
            'id': dept_id,
            'code': code or f'D{len(depts)+1}',
            'name': name,
            'head': data.get('head', 'Unassigned'),
            'headId': data.get('headId', ''),
            'teachersCount': int(data.get('teachersCount', 0)),
            'studentsCount': int(data.get('studentsCount', 0)),
            'room': data.get('room', 'Building A'),
            'email': data.get('email', f'{code.lower()}@ngis.edu.kh'),
            'subjects': data.get('subjects', []),
            'curriculum': data.get('curriculum', 'NGIS Standard Curriculum Framework'),
            'status': data.get('status', 'active'),
            'syllabusCompliance': int(data.get('syllabusCompliance', 100))
        }
        depts.append(new_dept)
        return jsonify({'status': 'success', 'message': 'Department created successfully', 'data': new_dept}), 201

    return jsonify({'status': 'success', 'data': depts, 'meta': {'total': len(depts)}})

@app.route('/api/departments/<dept_id>', methods=['GET', 'PUT', 'DELETE'])
def handle_single_department(dept_id):
    depts = DB.get('departments', [])
    d = next((item for item in depts if item['id'] == dept_id or item.get('code', '').lower() == dept_id.lower()), None)
    if not d:
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Department not found'}}), 404
    
    if request.method == 'PUT':
        data = request.get_json(silent=True) or {}
        for key in ['name', 'code', 'head', 'headId', 'room', 'email', 'curriculum', 'status', 'syllabusCompliance', 'teachersCount', 'studentsCount']:
            if key in data:
                d[key] = data[key]
        return jsonify({'status': 'success', 'message': 'Department information updated', 'data': d})
    
    if request.method == 'DELETE':
        DB['departments'] = [item for item in depts if item['id'] != dept_id and item.get('code', '').lower() != dept_id.lower()]
        return jsonify({'status': 'success', 'message': 'Department removed'})

    # Also find assigned teachers
    dept_teachers = [t for t in DB.get('teachers', []) if t.get('department', '').lower() in d['name'].lower()]
    return jsonify({'data': d, 'teachers': dept_teachers})

@app.route('/api/assignments/<asgn_id>', methods=['GET', 'PUT', 'DELETE'])
def handle_single_assignment(asgn_id):
    asg = next((a for a in DB['assignments'] if a['id'] == asgn_id), None)
    if not asg:
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Assignment not found'}}), 404
    
    if request.method == 'PUT':
        data = request.get_json(silent=True) or {}
        for field in ['title', 'description', 'dueDate', 'due_date', 'maxScore', 'max_score', 'status', 'subject_name', 'class_name']:
            if field in data:
                asg[field] = data[field]
        return jsonify({'status': 'success', 'message': 'Assignment updated successfully', 'data': asg})
    
    if request.method == 'DELETE':
        DB['assignments'] = [a for a in DB['assignments'] if a['id'] != asgn_id]
        return jsonify({'status': 'success', 'message': 'Assignment removed'})
        
    return jsonify({'data': asg})

@app.route('/api/timetables', methods=['GET', 'POST'])
def handle_timetables():
    tt = DB.get('timetables', [])
    class_id = request.args.get('classId')
    teacher_id = request.args.get('teacherId')
    day = request.args.get('day')
    
    filtered = tt
    if class_id and class_id != 'all':
        filtered = [s for s in filtered if s.get('classId') == class_id]
    if teacher_id and teacher_id != 'all':
        filtered = [s for s in filtered if s.get('teacherId') == teacher_id]
    if day and day != 'all':
        filtered = [s for s in filtered if s.get('day').lower() == day.lower()]
        
    return jsonify({'data': filtered, 'meta': {'total': len(filtered)}})

@app.route('/api/timetables/slot', methods=['POST'])
def save_timetable_slot():
    data = request.get_json(silent=True) or {}
    slot_id = data.get('id')
    day = data.get('day')
    period = int(data.get('period', 1))
    class_id = data.get('classId')
    teacher_id = data.get('teacherId')
    room = data.get('room')
    force = data.get('force', False)
    
    tt = DB.get('timetables', [])
    
    # Conflict Detection:
    if not force:
        conflict = next((s for s in tt if s.get('day') == day and s.get('period') == period and s.get('id') != slot_id and (
            (s.get('teacherId') == teacher_id and s.get('classId') != class_id) or
            (s.get('room') == room and s.get('classId') != class_id)
        )), None)
        
        if conflict:
            reason = f"Schedule Conflict: {conflict.get('teacherName')} or {room} is already booked for {conflict.get('className')} during Period {period} on {day}."
            return jsonify({'conflict': True, 'message': reason, 'conflictSlot': conflict}), 409
            
    existing = next((s for s in tt if s.get('id') == slot_id), None)
    if existing:
        for k in ['subject', 'teacherId', 'teacherName', 'room', 'time', 'day', 'period']:
            if k in data:
                existing[k] = data[k]
        saved = existing
    else:
        new_id = f"tt-{len(tt) + 1}"
        saved = {
            'id': new_id,
            'classId': class_id,
            'className': data.get('className', 'Class'),
            'day': day,
            'period': period,
            'time': data.get('time', '08:00 - 08:50'),
            'subject': data.get('subject', 'General Subject'),
            'teacherId': teacher_id,
            'teacherName': data.get('teacherName', 'Faculty Member'),
            'room': room
        }
        tt.append(saved)
        
    return jsonify({'status': 'success', 'message': 'Timetable slot saved successfully', 'data': saved})

@app.route('/api/principal/attendance/correct', methods=['POST'])
def principal_correct_attendance_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


# ── Start ─────────────────────────────────────────────────────

from student_classes import install as _install_student_classes
STUDENT_CLASSES = _install_student_classes(
    app, ACADEMIC, lambda: DB, _academic_user, _teacher_can_class, _parent_can_view)

# Central Student Information Management (canonical profile, enrollment,
# guardian, document, health, account, change-request and audit APIs).
import student_information_api
_SIS_SERVICE = student_information_api.install(app, ACADEMIC, lambda: DB, ROOT)

# Central Staff Information Management (canonical staff directory, profile,
# employment history, qualifications, teaching assignments, documents and audit APIs).
import staff_information_api
_STAFF_SERVICE = staff_information_api.install(app, ACADEMIC, lambda: DB, ROOT)

# Honor the actual administrator-selected school year. Never choose the first
# configured year or infer a Main Class while repairing the cross-store catalog.
from school_configuration_api import _load_config as _load_school_configuration
_configured_years = [y for y in _load_school_configuration().get('school_years', []) if y.get('isCurrent')]
if len(_configured_years) == 1:
    ACADEMIC.sync_current_academic_year(_configured_years[0].get('id'), _configured_years[0].get('year'))

if __name__ == '__main__':

    import sys

    # When launched directly, this module runs as "__main__" — but backend
    # modules (user_management_api, student_management_api, …) import
    # "server", which would re-execute this file and create a SECOND module
    # state: a second Flask app, a second DB dict, a second AUTH_USERS.
    # Writes through blueprints then land in the wrong dict (created
    # accounts invisible to roster/dashboard routes and vice versa).
    # Alias __main__ as "server" so every importer shares one namespace.
    sys.modules.setdefault('server', sys.modules['__main__'])

    print("=" * 60)

    print("  NGIS - New Gateway International School")

    print("  School Management System - Flask Server")

    print("=" * 60)

    print(f"  Running at:  http://localhost:{PORT}")

    print(f"  Environment: {os.environ.get('FLASK_ENV', 'development')}")

    print("=" * 60)

    print("  Portals:")

    print(f"  Admin   ->  http://localhost:{PORT}/pages/admin/admin.html")

    print(f"  Teacher ->  http://localhost:{PORT}/pages/teacher/teacher.html")

    print(f"  Student ->  http://localhost:{PORT}/pages/student/student.html")

    print("=" * 60)

    print(f"  API:  http://localhost:{PORT}/api/health")

    print("=" * 60)

    

    # Bind a dual-stack socket so both 127.0.0.1 and ::1 reach the app.
    # On Windows an IPv6 socket defaults to V6ONLY, which makes
    # http://localhost:3000 fail in browsers that resolve localhost to ::1.
    import socket as _socket
    from werkzeug.serving import BaseWSGIServer as _BaseWSGIServer

    _ngis_server_bind = _BaseWSGIServer.server_bind

    def _ngis_dual_stack_bind(self):
        if self.address_family == _socket.AF_INET6:
            try:
                self.socket.setsockopt(_socket.IPPROTO_IPV6, _socket.IPV6_V6ONLY, 0)
            except OSError:
                pass
        return _ngis_server_bind(self)

    _BaseWSGIServer.server_bind = _ngis_dual_stack_bind

    app.run(host='::', port=PORT, debug=True)
