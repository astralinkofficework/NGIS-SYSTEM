"""
============================================================
NGIS School Management System — Examination Management API
New Gateway International School · 2026
============================================================
Unified, persistent, four-portal Examination Management Engine.
Powers:
  1. Student Portal   — View assigned exams, prep materials, schedules, and authorized published results
  2. Teacher Portal   — Create exams, manage assigned classes, conflict check, record attendance, enter marks, submit results
  3. Principal Portal — Review exam proposals, approve/correct/reject, monitor results, authorize publication
  4. Admin Portal     — Institutional scheduling, conflict resolution, room capacity & readiness, audit logs
============================================================
"""

import io
import os
import re
import json
import uuid
import time
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from flask import Blueprint, request, jsonify, send_file, Response

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("NGIS_ACADEMIC_DB", str(ROOT / ".data" / "academic.sqlite3")))
_LOCK = threading.RLock()

exam_bp = Blueprint('exam_mgmt', __name__)

# Simplified examination scheduling (student-visible timetable only).
# These are the only exam categories exposed by the four portal workspaces.
EXAM_TYPES = {
    'monthly': 'Monthly Examination',
    'midterm': 'Midterm Examination',
    'semester': 'Semester Examination',
    'final': 'Final Examination',
    'class_test': 'Class Test',
}
EXAM_TYPE_ALIASES = {
    'monthly examination': 'monthly', 'monthly': 'monthly',
    'midterm examination': 'midterm', 'mid-term': 'midterm', 'midterm': 'midterm',
    'semester examination': 'semester', 'semester': 'semester',
    'final examination': 'final', 'final': 'final',
    'class test': 'class_test', 'class-test': 'class_test', 'class_test': 'class_test',
    # Legacy demo records are displayed as Class Test without mutating stored data.
    'mock': 'class_test', 'practical': 'class_test', 'quiz': 'class_test',
}
STAFF_ROLES = ('teacher', 'principal', 'admin', 'superadmin')
ACADEMIC_APPROVER_ROLES = ('principal', 'superadmin')

def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def _read_json(relative_path, fallback):
    path = ROOT / relative_path
    try:
        if path.exists():
            with open(path, 'r', encoding='utf-8') as fh:
                return json.load(fh)
    except Exception:
        pass
    return fallback

def _normalise_role(value):
    role = str(value or '').strip().lower()
    if role in ('super_admin', 'super-admin'):
        return 'superadmin'
    if role == 'editor':
        return 'admin'
    return role

DEPARTMENT_NAMES = {
    'dept-eng': 'English Department', 'english': 'English Department', 'eng': 'English Department',
    'dept-mat': 'Mathematics Department', 'math': 'Mathematics Department', 'maths': 'Mathematics Department',
    'dept-sci': 'Science Department', 'science': 'Science Department', 'phys': 'Science Department',
    'dept-khm': 'Khmer Department', 'khmer': 'Khmer Department',
    'dept-chn': 'Chinese Department', 'chinese': 'Chinese Department',
    'dept-hum': 'Social Studies Department', 'history': 'Social Studies Department',
    'dept-art': 'Fine Arts Department', 'art': 'Fine Arts Department',
    'dept-ict': 'ICT Department', 'ict': 'ICT Department',
}

CANONICAL_DEPARTMENT_IDS = {
    'dept-eng': 'dept-eng', 'english': 'dept-eng', 'eng': 'dept-eng',
    'dept-mat': 'dept-mat', 'math': 'dept-mat', 'maths': 'dept-mat', 'mathematics': 'dept-mat',
    'dept-sci': 'dept-sci', 'science': 'dept-sci', 'phys': 'dept-sci', 'physics': 'dept-sci',
    'dept-khm': 'dept-khm', 'khmer': 'dept-khm',
    'dept-chn': 'dept-chn', 'chinese': 'dept-chn',
    'dept-hum': 'dept-hum', 'history': 'dept-hum', 'social': 'dept-hum', 'social studies': 'dept-hum',
    'dept-art': 'dept-art', 'art': 'dept-art', 'fine arts': 'dept-art',
    'dept-ict': 'dept-ict', 'ict': 'dept-ict',
}

def _canonical_department_id(value):
    raw = str(value or '').strip()
    key = raw.lower()
    if key in CANONICAL_DEPARTMENT_IDS:
        return CANONICAL_DEPARTMENT_IDS[key]
    for dept_id, dept_name in DEPARTMENT_NAMES.items():
        if key == dept_name.lower():
            return CANONICAL_DEPARTMENT_IDS.get(dept_id, dept_id)
    return raw

def _department_name(dept_id, fallback=''):
    key = str(dept_id or '').strip().lower()
    return DEPARTMENT_NAMES.get(key) or fallback or key

def _canonical_exam_type(value):
    key = str(value or '').strip().lower().replace('_', ' ').replace('-', ' ')
    if key in EXAM_TYPE_ALIASES:
        return EXAM_TYPE_ALIASES[key]
    compact = key.replace(' ', '_')
    return compact if compact in EXAM_TYPES else 'class_test'

def _exam_type_label(value):
    return EXAM_TYPES.get(_canonical_exam_type(value), 'Class Test')

STATUS_LABELS = {
    'draft': 'Draft', 'submitted': 'Pending review', 'pending': 'Pending review',
    'needs_correction': 'Changes requested', 'rejected': 'Rejected',
    'approved': 'Approved', 'published': 'Published', 'cancelled': 'Cancelled',
    'completed': 'Completed', 'results_processing': 'Results Processing',
    'results_published': 'Completed',
}

def _status_label(status, row=None):
    if row and str(row.get('status') or '') == 'cancelled':
        return 'Cancelled'
    return STATUS_LABELS.get(str(status or '').lower(), str(status or 'Draft').replace('_', ' ').title())

def _identity_index():
    data = _read_json('data/user_accounts.json', {})
    accounts = data.get('accounts', []) if isinstance(data, dict) else []
    index = {}
    for account in accounts:
        if not isinstance(account, dict):
            continue
        for key in (account.get('email'), account.get('username')):
            if key:
                index[str(key).strip().lower()] = account
    return index

def _resolve_identity(value):
    """Resolve a browser actor (email/username) to a real academic person record."""
    account = _identity_index().get(str(value or '').strip().lower())
    if not account:
        return None
    role = _normalise_role(account.get('role') or account.get('display_role'))
    person_id = str(account.get('person_id') or account.get('id') or '')
    student_ids = set()
    try:
        conn = _conn()
        student_ids = {r['student_id'] for r in conn.execute('SELECT student_id FROM enrollments')}
        conn.close()
    except Exception:
        pass
    if role == 'student' and person_id not in student_ids:
        # Demo student account has no person_id; use the canonical enrolled id.
        person_id = '2026-STD-0142'
    return {
        'id': person_id or str(account.get('id') or ''),
        'role': role,
        'name': account.get('name') or person_id,
        'email': str(account.get('email') or value).strip().lower(),
        'campus': account.get('campus') or '',
        'department': account.get('department') or '',
    }

def _directory_maps(conn):
    """Build department / subject / class / campus lookup data from real stores."""
    config = _read_json('data/system_configuration.json', {})
    campuses = [
        {'id': c.get('id'), 'name': c.get('name')}
        for c in (config.get('campuses') or []) if isinstance(c, dict) and c.get('id')
    ]
    departments = []
    seen = set()
    assignments = conn.execute(
        "SELECT DISTINCT department_id, grade, class_id FROM teacher_assignments "
        "WHERE status='active' OR status='' OR status IS NULL"
    ).fetchall()
    for row in assignments:
        did = _canonical_department_id(row['department_id'])
        if did and did not in seen:
            seen.add(did)
            departments.append({'id': did, 'name': _department_name(did)})
    if not departments:
        departments = [{'id': k, 'name': v} for k, v in DEPARTMENT_NAMES.items() if k.startswith('dept-')]

    subjects = []
    for row in conn.execute("SELECT id, code, name FROM subjects WHERE status='active' OR status='' ORDER BY name"):
        subjects.append({'id': row['id'], 'code': row['code'] or '', 'name': row['name']})

    classes = {}
    for row in assignments:
        cid = row['class_id']
        if not cid:
            continue
        grade = row['grade'] or ''
        label = grade if grade.lower().startswith('grade') else ''
        if not label:
            m = re.match(r'cls-(?:eng-|khm-|chn-|art-|sci-)?(\d+)([a-z]+)', cid, re.I)
            label = ('Grade ' + m.group(1) + m.group(2).upper()) if m else cid
        classes.setdefault(cid, {'id': cid, 'name': label, 'department_id': _canonical_department_id(row['department_id'])})
    for row in conn.execute("SELECT DISTINCT class_id FROM enrollments"):
        cid = row['class_id']
        if cid and cid not in classes:
            classes[cid] = {'id': cid, 'name': cid.upper(), 'department_id': ''}
    return {
        'departments': departments,
        'subjects': subjects,
        'classes': sorted(classes.values(), key=lambda x: x['name']),
        'campuses': campuses,
    }

def _teacher_assignments(conn, teacher_id):
    rows = conn.execute(
        "SELECT class_id, subject_id, department_id, grade FROM teacher_assignments "
        "WHERE teacher_id=? AND (status='active' OR status='' OR status IS NULL)",
        (teacher_id,),
    ).fetchall()
    return {
        'pairs': {(r['subject_id'], r['class_id']) for r in rows},
        'subjects': {r['subject_id'] for r in rows},
        'classes': {r['class_id'] for r in rows},
        'departments': {_canonical_department_id(r['department_id']) for r in rows if r['department_id']},
    }

def _extract_room_badge(room_name, room_id=''):
    raw = str(room_name or room_id or '').strip()
    if not raw:
        return 'Room'
    m = re.search(r'\b(Lab\s*\d+|\d{2,4}[A-Z]?)\b', raw, re.I)
    if m:
        return m.group(1).strip()
    m_hall = re.search(r'\bHall\s+([A-Z0-9]+)\b', raw, re.I)
    if m_hall:
        return 'Hall ' + m_hall.group(1).upper()
    return raw.split('—')[0].split('·')[0].strip()[:8] or 'Room'


def _student_exam_view(row):
    """Full student-safe examination schedule & document payload (excludes internal notes)."""
    d = dict(row)
    base = _simplified_exam(row)
    class_names = base.get('classes') or []
    room_name = d.get('room_name') or ''
    room_id = d.get('room_id') or ''
    dur_mins = int(d.get('duration_mins') or 0)
    if dur_mins <= 0 and base.get('start_time') and base.get('end_time'):
        try:
            t1 = datetime.strptime(base['start_time'], '%H:%M')
            t2 = datetime.strptime(base['end_time'], '%H:%M')
            dur_mins = max(0, int((t2 - t1).total_seconds() // 60))
        except Exception:
            dur_mins = 90

    raw_atts = _json_list(d.get('attachments_json'))
    attachments = []
    exam_id = base['id']
    for att in raw_atts:
        if not isinstance(att, dict):
            continue
        fname = os.path.basename(str(att.get('name') or att.get('filename') or '').strip())
        if not fname:
            continue
        attachments.append({
            'name': fname,
            'size': att.get('size') or '',
            'type': 'image' if fname.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')) else 'pdf',
            'view_url': f'/api/exams/student/{exam_id}/attachments/{fname}',
            'download_url': f'/api/exams/student/{exam_id}/attachments/{fname}?download=1',
        })

    base.update({
        'academic_year_id': d.get('academic_year_id') or 'ay-2025-26',
        'term': d.get('term') or 'Semester 2',
        'room_id': room_id,
        'room_name': room_name or 'TBA',
        'room_badge': _extract_room_badge(room_name, room_id),
        'duration_mins': dur_mins,
        'grade': class_names[0] if class_names else 'Assigned Class',
        'instructions': d.get('instructions') or '',
        'syllabus': d.get('syllabus') or '',
        'required_materials': _json_list(d.get('prep_resources_json')),
        'attachments': attachments,
        'seating_capacity': int(d.get('seating_capacity') or 0),
    })
    return base


def _simplified_exam(row, conflict=False):
    """Project a stored exam row to the small schedule shape used by the UI."""
    d = dict(row)
    class_ids = _json_list(d.get('class_ids'))
    class_names = _json_list(d.get('class_names'))
    dept_id = _canonical_department_id(d.get('department_id') or '')
    exam_id = d.get('id')
    raw_atts = _json_list(d.get('attachments_json'))
    attachments = []
    for att in raw_atts:
        if not isinstance(att, dict):
            continue
        fname = os.path.basename(str(att.get('name') or att.get('filename') or '').strip())
        if not fname:
            continue
        attachments.append({
            'name': fname,
            'size': att.get('size') or '',
            'type': 'image' if fname.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')) else 'pdf',
            'view_url': f'/api/exams/student/{exam_id}/attachments/{fname}',
            'download_url': f'/api/exams/student/{exam_id}/attachments/{fname}?download=1',
        })
    return {
        'id': exam_id,
        'title': d.get('title') or (d.get('subject_name', '') + ' — ' + _exam_type_label(d.get('exam_type'))),
        'subject_id': d.get('subject_id') or '',
        'subject': d.get('subject_name') or '',
        'exam_type': _canonical_exam_type(d.get('exam_type')),
        'exam_type_label': _exam_type_label(d.get('exam_type')),
        'department_id': dept_id,
        'department': d.get('department_name') or _department_name(dept_id),
        'class_ids': class_ids,
        'classes': class_names,
        'exam_date': d.get('exam_date') or '',
        'start_time': d.get('start_time') or '',
        'end_time': d.get('end_time') or '',
        'room_id': d.get('room_id') or '',
        'room_name': d.get('room_name') or '',
        'room_badge': _extract_room_badge(d.get('room_name'), d.get('room_id')),
        'instructions': d.get('instructions') or '',
        'attachments': attachments,
        'status': d.get('status') or 'draft',
        'status_label': _status_label(d.get('status'), d),
        'academic_status': d.get('academic_status') or '',
        'result_status': d.get('result_status') or 'not_started',
        'teacher_id': d.get('teacher_id') or '',
        'teacher': d.get('teacher_name') or '',
        'campus_id': d.get('campus_id') or '',
        'campus': d.get('campus_name') or '',
        'correction_notes': d.get('correction_notes') or '',
        'created_at': d.get('created_at') or '',
        'updated_at': d.get('updated_at') or '',
        'published_at': d.get('published_at') or '',
        'conflict': bool(conflict),
    }

def _json_list(value):
    if isinstance(value, (list, tuple)):
        return list(value)
    try:
        parsed = json.loads(value or '[]')
        return parsed if isinstance(parsed, list) else []
    except Exception:
        return []

# ── DATABASE SCHEMA INITIALIZATION & MIGRATIONS ─────────────────────────────
def init_exam_schema():
    with _LOCK:
        conn = _conn()
        try:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS exams (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                exam_type TEXT NOT NULL DEFAULT 'midterm',
                academic_year_id TEXT NOT NULL DEFAULT 'ay-2025-26',
                term TEXT NOT NULL DEFAULT 'Semester 2',
                campus_id TEXT NOT NULL DEFAULT 'cam-tk',
                campus_name TEXT NOT NULL DEFAULT 'Tuol Kork Main Campus',
                department_id TEXT NOT NULL,
                department_name TEXT NOT NULL,
                subject_id TEXT NOT NULL,
                subject_name TEXT NOT NULL,
                teacher_id TEXT NOT NULL,
                teacher_name TEXT NOT NULL,
                class_ids TEXT NOT NULL,
                class_names TEXT NOT NULL,
                exam_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                duration_mins INTEGER NOT NULL DEFAULT 90,
                room_id TEXT NOT NULL DEFAULT 'room-hall-b',
                room_name TEXT NOT NULL DEFAULT 'Hall B · Desk #42',
                seating_capacity INTEGER NOT NULL DEFAULT 40,
                instructions TEXT NOT NULL DEFAULT '',
                max_marks REAL NOT NULL DEFAULT 100.0,
                passing_marks REAL NOT NULL DEFAULT 60.0,
                weight_pct REAL NOT NULL DEFAULT 30.0,
                syllabus TEXT NOT NULL DEFAULT '',
                prep_resources_json TEXT NOT NULL DEFAULT '[]',
                attachments_json TEXT NOT NULL DEFAULT '[]',
                status TEXT NOT NULL DEFAULT 'draft',
                academic_status TEXT NOT NULL DEFAULT 'draft',
                operational_status TEXT NOT NULL DEFAULT 'pending',
                result_status TEXT NOT NULL DEFAULT 'not_started',
                correction_notes TEXT NOT NULL DEFAULT '',
                internal_notes TEXT NOT NULL DEFAULT '',
                created_by TEXT NOT NULL,
                updated_by TEXT NOT NULL,
                approved_by TEXT NOT NULL DEFAULT '',
                approved_at TEXT NOT NULL DEFAULT '',
                published_by TEXT NOT NULL DEFAULT '',
                published_at TEXT NOT NULL DEFAULT '',
                results_published_by TEXT NOT NULL DEFAULT '',
                results_published_at TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """)

            conn.execute("""
            CREATE TABLE IF NOT EXISTS exam_student_results (
                id TEXT PRIMARY KEY,
                exam_id TEXT NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
                student_id TEXT NOT NULL,
                student_name TEXT NOT NULL,
                class_id TEXT NOT NULL,
                class_name TEXT NOT NULL,
                attendance_status TEXT NOT NULL DEFAULT 'present',
                score REAL,
                max_marks REAL NOT NULL DEFAULT 100.0,
                percentage REAL,
                letter_grade TEXT NOT NULL DEFAULT '',
                gpa_points REAL DEFAULT 0.0,
                teacher_feedback TEXT NOT NULL DEFAULT '',
                correction_history_json TEXT NOT NULL DEFAULT '[]',
                is_locked INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(exam_id, student_id)
            );
            """)

            conn.execute("""
            CREATE TABLE IF NOT EXISTS exam_audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                exam_id TEXT NOT NULL,
                actor_id TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                actor_name TEXT NOT NULL,
                action TEXT NOT NULL,
                previous_state TEXT NOT NULL DEFAULT '',
                new_state TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                details_json TEXT NOT NULL DEFAULT '{}',
                timestamp TEXT NOT NULL
            );
            """)

            conn.execute("""
            CREATE TABLE IF NOT EXISTS exam_locations (
                id TEXT PRIMARY KEY,
                campus_id TEXT NOT NULL,
                campus_name TEXT NOT NULL,
                name TEXT NOT NULL,
                building TEXT NOT NULL DEFAULT '',
                floor TEXT NOT NULL DEFAULT '',
                capacity INTEGER NOT NULL DEFAULT 35,
                is_active INTEGER NOT NULL DEFAULT 1,
                amenities TEXT NOT NULL DEFAULT ''
            );
            """)

            conn.execute("CREATE INDEX IF NOT EXISTS idx_exams_dept ON exams(department_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_exams_date ON exams(exam_date);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_exams_status ON exams(status);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_exam_res_student ON exam_student_results(student_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_exam_audit_exam ON exam_audit_log(exam_id);")

            # Seed Locations if empty
            loc_count = conn.execute("SELECT COUNT(*) FROM exam_locations").fetchone()[0]
            if loc_count == 0:
                _seed_locations(conn)

            # Seed Exams if empty
            exam_count = conn.execute("SELECT COUNT(*) FROM exams").fetchone()[0]
            if exam_count == 0:
                _seed_exams(conn)

            # Seed realistic Semester 1 / Nov-Dec 2026 published exam schedule once
            _seed_nov_dec_exams(conn)

        finally:
            conn.close()

def _seed_locations(conn: sqlite3.Connection):
    locations = [
        ('room-hall-a', 'cam-tk', 'Tuol Kork Main Campus', 'Hall A — Main Auditorium', 'Academic Wing A', 'Ground Floor', 120, 'AV Equipment, Dual Projectors, Air Conditioned, Sound System'),
        ('room-hall-b', 'cam-tk', 'Tuol Kork Main Campus', 'Hall B — Examination Hall', 'Academic Wing A', '1st Floor', 80, 'Audio Broadcast, Individual Desks, Air Conditioned'),
        ('room-101', 'cam-tk', 'Tuol Kork Main Campus', 'Room 101 — Bilingual Classroom', 'Building B', '1st Floor', 35, 'Projector, Whiteboard, Air Conditioned'),
        ('room-102', 'cam-tk', 'Tuol Kork Main Campus', 'Room 102 — Bilingual Classroom', 'Building B', '1st Floor', 35, 'Projector, Whiteboard, Air Conditioned'),
        ('room-201', 'cam-tk', 'Tuol Kork Main Campus', 'Room 201 — Science Lab', 'Science Building', '2nd Floor', 30, 'Lab Benches, Chemical Safety Station, Projector'),
        ('room-202', 'cam-tk', 'Tuol Kork Main Campus', 'Room 202 — Physics & Optics Lab', 'Science Building', '2nd Floor', 30, 'Optics Equipment, Power Outlets, Smart Board'),
        ('room-301', 'cam-tk', 'Tuol Kork Main Campus', 'Room 301 — Humanities Lecture Room', 'Academic Wing C', '3rd Floor', 35, 'Smart TV, Air Conditioned, Whiteboard'),
        ('room-302', 'cam-tk', 'Tuol Kork Main Campus', 'Room 302 — Mathematics Wing', 'Academic Wing C', '3rd Floor', 35, 'Scientific Graphing Calculators, Individual Desks'),
        ('room-304', 'cam-stem', 'STEM & Robotics Innovation Hub', 'Room 304 — Computer Lab', 'Innovation Tower', '3rd Floor', 32, 'Workstations, High-Speed LAN, Power Backup'),
        ('room-401', 'cam-ckm', 'Chamkarmon High School Branch', 'Room 401 — Language Lab', 'East Wing', '4th Floor', 30, 'Audio Headsets, Recording Stations, Air Conditioned'),
    ]
    for loc in locations:
        conn.execute("""
            INSERT OR REPLACE INTO exam_locations (id, campus_id, campus_name, name, building, floor, capacity, amenities)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, loc)

def _calc_grade_and_points(score, max_marks):
    if score is None or max_marks <= 0:
        return 0.0, 'N/A', 0.0
    pct = round((score / max_marks) * 100.0, 1)
    if pct >= 93: return pct, 'A', 4.0
    if pct >= 90: return pct, 'A-', 3.7
    if pct >= 87: return pct, 'B+', 3.3
    if pct >= 83: return pct, 'B', 3.0
    if pct >= 80: return pct, 'B-', 2.7
    if pct >= 77: return pct, 'C+', 2.3
    if pct >= 73: return pct, 'C', 2.0
    if pct >= 70: return pct, 'C-', 1.7
    if pct >= 65: return pct, 'D+', 1.3
    if pct >= 60: return pct, 'D', 1.0
    return pct, 'F', 0.0

def _seed_exams(conn: sqlite3.Connection):
    now_ts = _now()

    # 1. English Literature Mid-Term (Published with Results Published)
    # Student 2026-STD-0142 is in Grade 10A (cls-10a)
    exam_1_id = "EXM-2026-ENG-01"
    conn.execute("""
        INSERT OR REPLACE INTO exams (
            id, title, exam_type, academic_year_id, term, campus_id, campus_name,
            department_id, department_name, subject_id, subject_name,
            teacher_id, teacher_name, class_ids, class_names,
            exam_date, start_time, end_time, duration_mins,
            room_id, room_name, seating_capacity, instructions,
            max_marks, passing_marks, weight_pct, syllabus,
            prep_resources_json, attachments_json,
            status, academic_status, operational_status, result_status,
            correction_notes, internal_notes,
            created_by, updated_by, approved_by, approved_at,
            published_by, published_at, results_published_by, results_published_at,
            created_at, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?
        )
    """, (
        exam_1_id,
        "English Literature — Mid-Term Examination",
        "midterm", "ay-2025-26", "Semester 2", "cam-tk", "Tuol Kork Main Campus",
        "english", "English Department", "subj-eng", "English Literature",
        "TCH-2024-042", "Dr. Sarah Jenkins", json.dumps(["cls-10a", "cls-11b"]), json.dumps(["Grade 10A", "Grade 11B"]),
        "2026-07-14", "08:30", "10:30", 120,
        "room-hall-a", "Hall A — Main Auditorium", 120,
        "Two comparative essays of 800 and 1000 words. Section A: Victorian Poetry (40 marks). Section B: Modern Drama (60 marks). Closed-book examination. Blue or black ink pens only.",
        100.0, 60.0, 30.0,
        "Units 4–8: Victorian Poetic Movements, Post-Colonial Drama & Critical Analysis.",
        json.dumps([
            {"id": "lit-syllabus", "title": "English Literature Exam Syllabus", "type": "syllabus", "size": "1.8 MB"},
            {"id": "past-paper-2025", "title": "Past Examination Paper (AY 2024-25)", "type": "past_paper", "size": "2.4 MB"},
            {"id": "rubric-marking", "title": "Essay Grading Rubric & Band Descriptors", "type": "rubric", "size": "780 KB"}
        ]),
        json.dumps([
            {"name": "ENG_Lit_Midterm_Paper_Spec.pdf", "size": "420 KB"}
        ]),
        "results_published", "approved", "confirmed", "published",
        "", "All academic quality benchmarks met for Cambridge Secondary alignment.",
        "TCH-2024-042", "PRN-2024-002", "PRN-2024-002", "2026-06-10T08:00:00Z",
        "ADM-2024-001", "2026-06-12T09:30:00Z", "PRN-2024-002", "2026-07-16T14:00:00Z",
        "2026-06-01T08:00:00Z", now_ts
    ))

    # Seed student results for Exam 1
    students_10a = [
        ("2026-STD-0142", "Nrinphouneta Hok", 92.5, "present", "Excellent comparative textual analysis and sustained critical perspective throughout both essays."),
        ("2026-STD-0144", "Vicheka Meas", 86.0, "present", "Strong synthesis of poetic devices. Work on transitions in Section B."),
        ("2026-STD-0145", "Virak Heng", 78.5, "present", "Good understanding of core themes; provide more specific citations from the text."),
        ("2026-STD-0148", "Kosal Rith Mony", 88.0, "present", "Very cohesive essays with thoughtful thematic structure."),
        ("2026-STD-0151", "Sreylin Vuth", 94.0, "present", "Outstanding thesis argument and stylistic maturity."),
        ("2026-STD-0155", "Heng Piseth", 74.0, "present", "Satisfactory effort. Needs closer adherence to the comparative prompt."),
        ("2026-STD-0160", "Emily Jenkins", 96.0, "present", "Exemplary critical essay. Masterful engagement with literary context."),
        ("2026-STD-0168", "Linda Chea", 89.5, "present", "Well-argued interpretations supported by direct textual evidence."),
    ]
    for st_id, st_name, score, att, fback in students_10a:
        pct, letter, pts = _calc_grade_and_points(score, 100.0)
        conn.execute("""
            INSERT OR REPLACE INTO exam_student_results (
                id, exam_id, student_id, student_name, class_id, class_name,
                attendance_status, score, max_marks, percentage, letter_grade, gpa_points,
                teacher_feedback, is_locked, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            f"res-{exam_1_id}-{st_id}", exam_1_id, st_id, st_name, "cls-10a", "Grade 10A",
            att, score, 100.0, pct, letter, pts, fback, 1, "2026-07-15T10:00:00Z", now_ts
        ))

    # 2. Physics Mid-Term Examination (Upcoming Next Exam - Published)
    exam_2_id = "EXM-2026-PHY-02"
    conn.execute("""
        INSERT OR REPLACE INTO exams (
            id, title, exam_type, academic_year_id, term, campus_id, campus_name,
            department_id, department_name, subject_id, subject_name,
            teacher_id, teacher_name, class_ids, class_names,
            exam_date, start_time, end_time, duration_mins,
            room_id, room_name, seating_capacity, instructions,
            max_marks, passing_marks, weight_pct, syllabus,
            prep_resources_json, attachments_json,
            status, academic_status, operational_status, result_status,
            correction_notes, internal_notes,
            created_by, updated_by, approved_by, approved_at,
            published_by, published_at, results_published_by, results_published_at,
            created_at, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?
        )
    """, (
        exam_2_id,
        "Physics — Mid-Term Examination",
        "midterm", "ay-2025-26", "Semester 2", "cam-tk", "Tuol Kork Main Campus",
        "science", "Science Department", "subj-phys", "Physics & Lab",
        "TCH-2024-042", "Dr. Sarah Jenkins", json.dumps(["cls-10a", "cls-11b"]), json.dumps(["Grade 10A", "Grade 11B"]),
        "2026-06-29", "09:00", "11:30", 150,
        "room-hall-b", "Hall B · Desk #42", 80,
        "Paper 1 (Multiple Choice, 40 marks, 45 mins) & Paper 2 (Structured Theory & Lab Data, 60 marks, 105 mins). Scientific non-programmable calculators permitted. Formula sheet provided.",
        100.0, 60.0, 30.0,
        "Senior Secondary STEM • Waves, Wave Optics, Mechanics & Classical Dynamics.",
        json.dumps([
            {"id": "physics-formulae", "title": "Formulae & Physical Constants Sheet", "type": "formula_sheet", "size": "850 KB"},
            {"id": "physics-past-paper", "title": "Physics Specimen Paper 2026", "type": "specimen", "size": "3.1 MB"},
            {"id": "physics-lab-guide", "title": "Practical Lab Data Analysis Revision Guide", "type": "guide", "size": "1.2 MB"}
        ]),
        json.dumps([
            {"name": "PHY_Exam_Permitted_Calculators_List.pdf", "size": "190 KB"}
        ]),
        "published", "approved", "confirmed", "not_started",
        "", "Approved by Academic Committee for STEM senior track.",
        "TCH-2024-042", "ADM-2024-001", "PRN-2024-002", "2026-06-05T10:00:00Z",
        "ADM-2024-001", "2026-06-08T11:00:00Z", "", "",
        "2026-05-28T09:00:00Z", now_ts
    ))

    # 3. Advanced Mathematics Mid-Term (Upcoming - Approved & Published)
    exam_3_id = "EXM-2026-MTH-03"
    conn.execute("""
        INSERT OR REPLACE INTO exams (
            id, title, exam_type, academic_year_id, term, campus_id, campus_name,
            department_id, department_name, subject_id, subject_name,
            teacher_id, teacher_name, class_ids, class_names,
            exam_date, start_time, end_time, duration_mins,
            room_id, room_name, seating_capacity, instructions,
            max_marks, passing_marks, weight_pct, syllabus,
            prep_resources_json, attachments_json,
            status, academic_status, operational_status, result_status,
            correction_notes, internal_notes,
            created_by, updated_by, approved_by, approved_at,
            published_by, published_at, results_published_by, results_published_at,
            created_at, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?
        )
    """, (
        exam_3_id,
        "Advanced Mathematics — Mid-Term Evaluation",
        "midterm", "ay-2025-26", "Semester 2", "cam-tk", "Tuol Kork Main Campus",
        "math", "Mathematics Department", "subj-math", "Advanced Mathematics",
        "TCH-2024-042", "Dr. Sarah Jenkins", json.dumps(["cls-10a"]), json.dumps(["Grade 10A"]),
        "2026-07-02", "08:30", "10:30", 120,
        "room-302", "Room 302 — Mathematics Wing", 35,
        "Chapters 7–10: Calculus Theorems, Series Convergence & Differential Equations. Standard approved graphing calculators permitted.",
        100.0, 60.0, 25.0,
        "Advanced Differential Calculus & Integration Methods.",
        json.dumps([
            {"id": "maths-formulae", "title": "Calculus & Series Formula Booklet", "type": "formula_sheet", "size": "650 KB"},
            {"id": "maths-practice-set", "title": "Comprehensive Mock Problem Set #4", "type": "practice_set", "size": "1.5 MB"}
        ]),
        json.dumps([]),
        "published", "approved", "confirmed", "not_started",
        "", "Mathematics faculty consensus approval.",
        "TCH-2024-042", "ADM-2024-001", "PRN-2024-002", "2026-06-12T14:00:00Z",
        "ADM-2024-001", "2026-06-15T09:00:00Z", "", "",
        "2026-06-02T11:00:00Z", now_ts
    ))

    # 4. Khmer Literature Final Written Test (Submitted & Pending Principal Review)
    exam_4_id = "EXM-2026-KHM-04"
    conn.execute("""
        INSERT OR REPLACE INTO exams (
            id, title, exam_type, academic_year_id, term, campus_id, campus_name,
            department_id, department_name, subject_id, subject_name,
            teacher_id, teacher_name, class_ids, class_names,
            exam_date, start_time, end_time, duration_mins,
            room_id, room_name, seating_capacity, instructions,
            max_marks, passing_marks, weight_pct, syllabus,
            prep_resources_json, attachments_json,
            status, academic_status, operational_status, result_status,
            correction_notes, internal_notes,
            created_by, updated_by, approved_by, approved_at,
            published_by, published_at, results_published_by, results_published_at,
            created_at, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?
        )
    """, (
        exam_4_id,
        "Khmer Literature — Semester Written Examination",
        "final", "ay-2025-26", "Semester 2", "cam-tk", "Tuol Kork Main Campus",
        "khmer", "Khmer Department", "subj-khm-lit", "Khmer Literature",
        "TCH-2024-023", "Mr. Chea Sophea", json.dumps(["cls-10a", "cls-11b"]), json.dumps(["Grade 10A", "Grade 11B"]),
        "2026-07-09", "08:00", "10:30", 150,
        "room-101", "Room 101 — Bilingual Classroom", 35,
        "Essay questions on Tum Teav and Classical Khmer Epics. MoEYS national standards applied.",
        100.0, 60.0, 40.0,
        "Khmer Literary Classics, Poetry Analysis & Essay Composition.",
        json.dumps([
            {"id": "khmer-lit-guide", "title": "Khmer Poetry Metrical Analysis Guide", "type": "guide", "size": "950 KB"}
        ]),
        json.dumps([
            {"name": "Khmer_Literature_Question_Matrix.pdf", "size": "340 KB"}
        ]),
        "submitted", "pending", "pending", "not_started",
        "", "Awaiting Executive clearance and curriculum alignment verification from Principal Dr. Ly Bunheng.",
        "TCH-2024-023", "TCH-2024-023", "", "",
        "", "", "", "",
        "2026-06-18T14:30:00Z", now_ts
    ))

    # 5. Chinese HSK Level 3 Mock Exam (Grades Submitted & Awaiting Principal Approval)
    exam_5_id = "EXM-2026-CHN-05"
    conn.execute("""
        INSERT OR REPLACE INTO exams (
            id, title, exam_type, academic_year_id, term, campus_id, campus_name,
            department_id, department_name, subject_id, subject_name,
            teacher_id, teacher_name, class_ids, class_names,
            exam_date, start_time, end_time, duration_mins,
            room_id, room_name, seating_capacity, instructions,
            max_marks, passing_marks, weight_pct, syllabus,
            prep_resources_json, attachments_json,
            status, academic_status, operational_status, result_status,
            correction_notes, internal_notes,
            created_by, updated_by, approved_by, approved_at,
            published_by, published_at, results_published_by, results_published_at,
            created_at, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?
        )
    """, (
        exam_5_id,
        "Chinese Language — HSK Level 3 Benchmark Mock Examination",
        "mock", "ay-2025-26", "Semester 2", "cam-tk", "Tuol Kork Main Campus",
        "chinese", "Chinese Department", "subj-chn-lang", "Chinese Language",
        "TCH-2026-096", "Ms. Lin Meiling", json.dumps(["cls-10a"]), json.dumps(["Grade 10A"]),
        "2026-07-20", "13:00", "14:30", 90,
        "room-401", "Room 401 — Language Lab", 30,
        "Listening section (35 mins) & Reading section (55 mins). Audio played through central laboratory headsets.",
        100.0, 60.0, 20.0,
        "HSK 3 Standard Vocabulary (600 characters) & Grammatical Sentence Patterns.",
        json.dumps([
            {"id": "hsk3-vocab", "title": "HSK 3 Complete Vocabulary List & Audio Reference", "type": "vocab", "size": "2.2 MB"}
        ]),
        json.dumps([]),
        "results_processing", "approved", "confirmed", "submitted",
        "", "Teacher completed grading. Marks submitted for Principal executive review and release authorization.",
        "TCH-2026-096", "TCH-2026-096", "PRN-2024-002", "2026-06-20T10:00:00Z",
        "ADM-2024-001", "2026-06-22T08:00:00Z", "", "",
        "2026-06-15T09:00:00Z", now_ts
    ))

    # Seed unapproved grades for Exam 5 (students awaiting publication)
    students_chn = [
        ("2026-STD-0142", "Nrinphouneta Hok", 88.0, "present", "Excellent auditory comprehension in dialogue sections."),
        ("2026-STD-0144", "Vicheka Meas", 81.5, "present", "Sound vocabulary; improve reading speed on longer paragraphs."),
        ("2026-STD-0145", "Virak Heng", 76.0, "present", "Good listening retention. Review measure words."),
        ("2026-STD-0148", "Kosal Rith Mony", 91.0, "present", "High accuracy across both listening and reading portions."),
        ("2026-STD-0151", "Sreylin Vuth", 95.0, "present", "Near-perfect score; commended for accurate character recognition."),
    ]
    for st_id, st_name, score, att, fback in students_chn:
        pct, letter, pts = _calc_grade_and_points(score, 100.0)
        conn.execute("""
            INSERT OR REPLACE INTO exam_student_results (
                id, exam_id, student_id, student_name, class_id, class_name,
                attendance_status, score, max_marks, percentage, letter_grade, gpa_points,
                teacher_feedback, is_locked, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            f"res-{exam_5_id}-{st_id}", exam_5_id, st_id, st_name, "cls-10a", "Grade 10A",
            att, score, 100.0, pct, letter, pts, fback, 0, "2026-07-21T11:00:00Z", now_ts
        ))

    # 6. World History Examination (Needs Correction - Principal Requested Change)
    exam_6_id = "EXM-2026-HIS-06"
    conn.execute("""
        INSERT OR REPLACE INTO exams (
            id, title, exam_type, academic_year_id, term, campus_id, campus_name,
            department_id, department_name, subject_id, subject_name,
            teacher_id, teacher_name, class_ids, class_names,
            exam_date, start_time, end_time, duration_mins,
            room_id, room_name, seating_capacity, instructions,
            max_marks, passing_marks, weight_pct, syllabus,
            prep_resources_json, attachments_json,
            status, academic_status, operational_status, result_status,
            correction_notes, internal_notes,
            created_by, updated_by, approved_by, approved_at,
            published_by, published_at, results_published_by, results_published_at,
            created_at, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?
        )
    """, (
        exam_6_id,
        "World History — Modern Geopolitical Systems Evaluation",
        "midterm", "ay-2025-26", "Semester 2", "cam-tk", "Tuol Kork Main Campus",
        "history", "Social Studies Department", "subj-hum-hist", "World History",
        "TCH-2024-042", "Dr. Sarah Jenkins", json.dumps(["cls-10a", "cls-11b"]), json.dumps(["Grade 10A", "Grade 11B"]),
        "2026-07-24", "10:00", "12:00", 120,
        "room-301", "Room 301 — Humanities Lecture Room", 35,
        "Part A: Source Document Analysis (30 marks). Part B: Evaluative Essay on Cold War Treaties (70 marks).",
        100.0, 60.0, 25.0,
        "20th Century Treaties, Decolonization & Global Institutions.",
        json.dumps([]),
        json.dumps([]),
        "needs_correction", "needs_correction", "pending", "not_started",
        "Please provide the full primary source document appendix and revise Section B question phrasing to specify the rubric weighting for historical evidence.",
        "Returned to Dr. Sarah Jenkins for document appendix addition.",
        "TCH-2024-042", "PRN-2024-002", "", "",
        "", "", "", "",
        "2026-06-10T11:00:00Z", now_ts
    ))

    # 7. Chemistry Practicum Evaluation (Teacher Draft)
    exam_7_id = "EXM-2026-CHM-07"
    conn.execute("""
        INSERT OR REPLACE INTO exams (
            id, title, exam_type, academic_year_id, term, campus_id, campus_name,
            department_id, department_name, subject_id, subject_name,
            teacher_id, teacher_name, class_ids, class_names,
            exam_date, start_time, end_time, duration_mins,
            room_id, room_name, seating_capacity, instructions,
            max_marks, passing_marks, weight_pct, syllabus,
            prep_resources_json, attachments_json,
            status, academic_status, operational_status, result_status,
            correction_notes, internal_notes,
            created_by, updated_by, approved_by, approved_at,
            published_by, published_at, results_published_by, results_published_at,
            created_at, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?
        )
    """, (
        exam_7_id,
        "Chemistry Practicum & Titration Lab Exam",
        "practical", "ay-2025-26", "Semester 2", "cam-tk", "Tuol Kork Main Campus",
        "science", "Science Department", "subj-chem", "Chemistry Practicum",
        "TCH-2024-042", "Dr. Sarah Jenkins", json.dumps(["cls-10a"]), json.dumps(["Grade 10A"]),
        "2026-07-28", "08:30", "10:30", 120,
        "room-201", "Room 201 — Science Lab", 30,
        "Acid-base titration lab stations. Lab goggles, closed-toe shoes, and lab notebooks mandatory.",
        50.0, 30.0, 20.0,
        "Volumetric Analysis, Stoichiometric Calculations & Laboratory Safety Protocols.",
        json.dumps([]),
        json.dumps([]),
        "draft", "draft", "pending", "not_started",
        "", "Draft in preparation by Dr. Sarah Jenkins.",
        "TCH-2024-042", "TCH-2024-042", "", "",
        "", "", "", "",
        "2026-06-25T15:00:00Z", now_ts
    ))

    # Seed Initial Audit Log
    audit_events = [
        (exam_1_id, "TCH-2024-042", "teacher", "Dr. Sarah Jenkins", "create", "", "draft", "Draft examination created.", now_ts),
        (exam_1_id, "TCH-2024-042", "teacher", "Dr. Sarah Jenkins", "submit", "draft", "submitted", "Submitted to Principal for academic review.", now_ts),
        (exam_1_id, "PRN-2024-002", "principal", "Dr. Ly Bunheng", "approve", "submitted", "approved", "Approved academic syllabus and exam specifications.", now_ts),
        (exam_1_id, "ADM-2024-001", "admin", "Sok Panha Heng", "confirm_operations", "pending", "confirmed", "Hall A reservation and audio broadcast verified.", now_ts),
        (exam_1_id, "ADM-2024-001", "admin", "Sok Panha Heng", "publish_exam", "approved", "published", "Official exam schedule published to student and teacher portals.", now_ts),
        (exam_1_id, "TCH-2024-042", "teacher", "Dr. Sarah Jenkins", "submit_grades", "draft", "submitted", "Entered student marks and submitted for results clearance.", now_ts),
        (exam_1_id, "PRN-2024-002", "principal", "Dr. Ly Bunheng", "publish_results", "submitted", "published", "Authorized publication of student marks and feedback.", now_ts),
        (exam_4_id, "TCH-2024-023", "teacher", "Mr. Chea Sophea", "submit", "draft", "submitted", "Submitted Khmer Literature final test for review.", now_ts),
        (exam_6_id, "PRN-2024-002", "principal", "Dr. Ly Bunheng", "request_correction", "submitted", "needs_correction", "Requested primary source document appendix.", now_ts),
    ]
    for ev in audit_events:
        conn.execute("""
            INSERT INTO exam_audit_log (exam_id, actor_id, actor_role, actor_name, action, previous_state, new_state, notes, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, ev)


def _seed_nov_dec_exams(conn: sqlite3.Connection):
    """Ensure current-term (Nov-Dec 2026) published examinations exist once."""
    already = conn.execute(
        "SELECT 1 FROM exam_audit_log WHERE exam_id='EXM-2026-MTH-11' LIMIT 1"
    ).fetchone()
    if already:
        return

    now_ts = _now()
    rows = [
        (
            "EXM-2026-BIO-11", "Biology — Monthly Practical Evaluation", "monthly",
            "ay-2025-26", "Semester 1", "cam-tk", "Tuol Kork Main Campus",
            "science", "Science Department", "subj-ap-bio", "Biology",
            "TCH-2024-042", "Dr. Sarah Jenkins", json.dumps(["cls-10a"]), json.dumps(["Grade 10A"]),
            "2026-11-18", "08:30", "10:00", 90,
            "room-201", "Room 201 — Bio Lab", 30,
            "Lab coat required. Microscopy identification & cellular respiration short-answer responses.",
            100.0, 60.0, 15.0,
            "Cell Organelles, Mitosis & Aerobic Respiration.",
            json.dumps([
                {"id": "bio-lab-manual", "title": "Microscopy Lab Manual & Safety Sheet", "type": "guide", "size": "640 KB"}
            ]),
            json.dumps([{"name": "BIO_Nov_Practical_Guidelines.pdf", "size": "215 KB"}]),
            "completed", "approved", "confirmed", "not_started",
            "", "Completed monthly biology evaluation.", "TCH-2024-042", "PRN-2024-002",
            "PRN-2024-002", "2026-11-05T08:00:00Z", "PRN-2024-002", "2026-11-06T09:00:00Z",
            "", "", "2026-11-01T08:00:00Z", now_ts
        ),
        (
            "EXM-2026-MTH-11", "Mathematics — Midterm Examination", "midterm",
            "ay-2025-26", "Semester 1", "cam-tk", "Tuol Kork Main Campus",
            "math", "Mathematics Department", "subj-math", "Mathematics",
            "TCH-2024-042", "Dr. Sarah Jenkins", json.dumps(["cls-10a", "cls-11b"]), json.dumps(["Grade 10A", "Grade 11B"]),
            "2026-11-25", "08:00", "09:30", 90,
            "room-302", "Room 302", 35,
            "Solve all Section A algebraic equations and Section B geometry proofs. Show clear intermediate steps.",
            100.0, 60.0, 25.0,
            "Quadratic Functions, Coordinate Geometry & Trigonometric Identities.",
            json.dumps([
                {"id": "mth-nov-calc", "title": "Non-programmable scientific calculator & geometry set", "type": "material", "size": "Required"},
                {"id": "mth-nov-formula", "title": "Trigonometric Identities Formula Sheet", "type": "formula_sheet", "size": "480 KB"}
            ]),
            json.dumps([{"name": "MATH_Midterm_Syllabus_Formula_Sheet.pdf", "size": "310 KB"}]),
            "published", "approved", "confirmed", "not_started",
            "", "Approved midterm schedule.", "TCH-2024-042", "PRN-2024-002",
            "PRN-2024-002", "2026-11-10T09:00:00Z", "PRN-2024-002", "2026-11-12T08:30:00Z",
            "", "", "2026-11-08T08:00:00Z", now_ts
        ),
        (
            "EXM-2026-PHY-11", "Physics — Mechanics & Optics Exam", "midterm",
            "ay-2025-26", "Semester 1", "cam-tk", "Tuol Kork Main Campus",
            "science", "Science Department", "subj-phys", "Physics",
            "TCH-2024-042", "Dr. Sarah Jenkins", json.dumps(["cls-10a"]), json.dumps(["Grade 10A"]),
            "2026-11-25", "10:00", "11:30", 90,
            "room-303", "Room 303", 30,
            "Section A: Kinematics & Forces (40 marks). Section B: Geometric Optics & Refraction Lab Data (60 marks).",
            100.0, 60.0, 25.0,
            "Newtonian Mechanics, Momentum Conservation & Snell's Law Refraction.",
            json.dumps([
                {"id": "phy-nov-calc", "title": "Scientific calculator, transparent 30cm ruler & blue/black ink pen", "type": "material", "size": "Required"}
            ]),
            json.dumps([{"name": "PHY_Formula_Reference_Sheet.pdf", "size": "285 KB"}]),
            "published", "approved", "confirmed", "not_started",
            "", "Approved physics midterm.", "TCH-2024-042", "PRN-2024-002",
            "PRN-2024-002", "2026-11-10T09:15:00Z", "PRN-2024-002", "2026-11-12T08:30:00Z",
            "", "", "2026-11-08T09:00:00Z", now_ts
        ),
        (
            "EXM-2026-ENG-11", "English Literature — Analytical Essay", "midterm",
            "ay-2025-26", "Semester 1", "cam-tk", "Tuol Kork Main Campus",
            "english", "English Department", "subj-eng", "English Literature",
            "TCH-2024-042", "Ms. Eleanor Vance", json.dumps(["cls-10a"]), json.dumps(["Grade 10A"]),
            "2026-11-26", "08:00", "09:30", 90,
            "room-305", "Room 305", 35,
            "Closed-book critical commentary on unseen prose excerpt and one comparative essay on assigned poetry.",
            100.0, 60.0, 30.0,
            "Critical Prose Analysis, Poetic Imagery & Academic Essay Composition.",
            json.dumps([
                {"id": "eng-nov-pens", "title": "Blue or black ink pens (no electronic dictionaries permitted)", "type": "material", "size": "Required"}
            ]),
            json.dumps([{"name": "ENG_Lit_Essay_Guidelines.pdf", "size": "240 KB"}]),
            "published", "approved", "confirmed", "not_started",
            "", "Approved English Literature evaluation.", "TCH-2024-042", "PRN-2024-002",
            "PRN-2024-002", "2026-11-11T10:00:00Z", "PRN-2024-002", "2026-11-12T08:45:00Z",
            "", "", "2026-11-09T08:00:00Z", now_ts
        ),
        (
            "EXM-2026-KHM-11", "Khmer Literature — National Curriculum Exam", "semester",
            "ay-2025-26", "Semester 1", "cam-tk", "Tuol Kork Main Campus",
            "khmer", "Khmer Department", "subj-khm-lit", "Khmer Literature",
            "TCH-2024-023", "Mr. Chea Sophea", json.dumps(["cls-10a"]), json.dumps(["Grade 10A"]),
            "2026-11-27", "08:00", "10:00", 120,
            "room-102", "Room 302", 35,
            "Classical Khmer verse analysis and structured thematic essay following MoEYS examination standards.",
            100.0, 60.0, 35.0,
            "Classical Khmer Literature, Grammar & Essay Composition.",
            json.dumps([
                {"id": "khm-nov-kit", "title": "Blue/black pens and correction tape (no outside anthologies)", "type": "material", "size": "Required"}
            ]),
            json.dumps([]),
            "published", "approved", "confirmed", "not_started",
            "", "Approved Khmer Literature exam.", "TCH-2024-023", "PRN-2024-002",
            "PRN-2024-002", "2026-11-11T14:00:00Z", "PRN-2024-002", "2026-11-12T09:00:00Z",
            "", "", "2026-11-09T10:00:00Z", now_ts
        ),
        (
            "EXM-2026-CHM-11", "Chemistry — Stoichiometry & Lab Practical", "class_test",
            "ay-2025-26", "Semester 1", "cam-tk", "Tuol Kork Main Campus",
            "science", "Science Department", "subj-chem", "Chemistry",
            "TCH-2024-042", "Dr. Sarah Jenkins", json.dumps(["cls-10a"]), json.dumps(["Grade 10A"]),
            "2026-11-27", "10:15", "11:45", 90,
            "room-201", "Room Lab 2", 30,
            "Quantitative stoichiometry calculations and volumetric titration observation.",
            100.0, 60.0, 20.0,
            "Molarity, Titration Curves & Acid-Base Neutralization.",
            json.dumps([
                {"id": "chm-nov-pt", "title": "Safety goggles, closed-toe shoes & non-programmable calculator", "type": "material", "size": "Required"}
            ]),
            json.dumps([]),
            "published", "approved", "confirmed", "not_started",
            "", "Approved Chemistry Lab evaluation.", "TCH-2024-042", "PRN-2024-002",
            "PRN-2024-002", "2026-11-11T15:00:00Z", "PRN-2024-002", "2026-11-12T09:15:00Z",
            "", "", "2026-11-09T11:00:00Z", now_ts
        ),
        (
            "EXM-2026-CHN-11", "Mandarin Chinese — HSK 3 Assessment", "semester",
            "ay-2025-26", "Semester 1", "cam-tk", "Tuol Kork Main Campus",
            "chinese", "Chinese Department", "subj-chn-lang", "Mandarin Chinese",
            "TCH-2026-096", "Ms. Lin Meiling", json.dumps(["cls-11c"]), json.dumps(["Grade 11C"]),
            "2026-11-30", "09:00", "10:30", 90,
            "room-301", "Room 301", 30,
            "Listening comprehension (30 mins) via lab audio system followed by character recognition and reading comprehension.",
            100.0, 60.0, 30.0,
            "HSK Level 3 Core Characters, Sentence Patterns & Reading.",
            json.dumps([
                {"id": "chn-nov-2b", "title": "2B pencil, eraser, and Student ID for listening lab check-in", "type": "material", "size": "Required"}
            ]),
            json.dumps([{"name": "CHN_HSK3_Listening_Protocol.pdf", "size": "175 KB"}]),
            "published", "approved", "confirmed", "not_started",
            "", "Approved Chinese assessment for Grade 11C cohort.", "TCH-2026-096", "PRN-2024-002",
            "PRN-2024-002", "2026-11-12T08:00:00Z", "PRN-2024-002", "2026-11-13T09:00:00Z",
            "", "", "2026-11-10T08:00:00Z", now_ts
        ),
        (
            "EXM-2026-HIS-12", "World History — Semester Evaluation", "semester",
            "ay-2025-26", "Semester 1", "cam-tk", "Tuol Kork Main Campus",
            "history", "Social Studies Department", "subj-hum-hist", "World History",
            "TCH-2024-042", "Mr. John Vance", json.dumps(["cls-10a"]), json.dumps(["Grade 10A"]),
            "2026-12-03", "08:30", "10:30", 120,
            "room-301", "Room 301", 35,
            "Source document evaluation and structured essay on 20th-century international institutions.",
            100.0, 60.0, 30.0,
            "Modern Treaties, Post-War Reconstruction & Global Trade.",
            json.dumps([
                {"id": "his-dec-pens", "title": "Blue/black ink pens and Student ID", "type": "material", "size": "Required"}
            ]),
            json.dumps([]),
            "published", "approved", "confirmed", "not_started",
            "", "Approved World History semester exam.", "TCH-2024-042", "PRN-2024-002",
            "PRN-2024-002", "2026-11-15T10:00:00Z", "PRN-2024-002", "2026-11-16T09:00:00Z",
            "", "", "2026-11-14T08:00:00Z", now_ts
        ),
    ]

    for row in rows:
        conn.execute("""
            INSERT OR IGNORE INTO exams (
                id, title, exam_type, academic_year_id, term, campus_id, campus_name,
                department_id, department_name, subject_id, subject_name,
                teacher_id, teacher_name, class_ids, class_names,
                exam_date, start_time, end_time, duration_mins,
                room_id, room_name, seating_capacity, instructions,
                max_marks, passing_marks, weight_pct, syllabus,
                prep_resources_json, attachments_json,
                status, academic_status, operational_status, result_status,
                correction_notes, internal_notes,
                created_by, updated_by, approved_by, approved_at,
                published_by, published_at, results_published_by, results_published_at,
                created_at, updated_at
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?
            )
        """, row)

    conn.execute("""
        INSERT INTO exam_audit_log (exam_id, actor_id, actor_role, actor_name, action, previous_state, new_state, notes, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, ("EXM-2026-MTH-11", "PRN-2024-002", "principal", "Dr. Ly Bunheng", "publish", "approved", "published", "Seeded Nov-Dec 2026 semester exam timetable.", now_ts))

DEMO_ROLE_EMAILS = {
    'admin': 'admin@ngis.edu.kh', 'principal': 'principal@ngis.edu.kh',
    'teacher': 'teacher@ngis.edu.kh', 'student': 'student@ngis.edu.kh',
    'parent': 'parent@ngis.edu.kh', 'staff': 'staff@ngis.edu.kh',
}

# Identity presented to callers that offer no verifiable session at all. It can
# only reach the read-only student demo view; every staff role check rejects it.
ANONYMOUS_ACTOR = {
    'id': '2026-STD-0142', 'role': 'student', 'name': 'Nrinphouneta Hok',
    'email': '', 'campus': '', 'department': '', 'anonymous': True,
}


def _bearer_token(req):
    header = req.headers.get('Authorization', '') or ''
    if header.startswith('Bearer '):
        return header[7:].strip()
    return (req.cookies.get('ngis_token') or '').strip()


def _session_from_token(token):
    """Resolve a bearer token to the signed-in account. None when invalid."""
    token = (token or '').strip()
    if not token:
        return None
    if token.startswith('mock-jwt-token-'):
        # Built-in demo accounts (same convention as the portal auth service).
        role = _normalise_role(token[len('mock-jwt-token-'):])
        if not role:
            return None
        return {'role': role, 'email': DEMO_ROLE_EMAILS.get(role, role + '@ngis.edu.kh'), 'demo': True}
    if token.startswith('um-session-'):
        try:
            from user_management_api import resolve_store_session
            user = resolve_store_session(token[len('um-session-'):])
            return user if isinstance(user, dict) and user.get('role') else None
        except Exception:
            return None
    return None


def _get_current_actor(req):
    """Resolve the caller from a verified bearer token — never from a hint.

    The signed-in account decides the role. An ``X-Actor`` header, the
    ``ngis_actor`` cookie, an ``?actor=`` value, ``X-Actor-Role`` and the
    ``?portal=`` argument are untrusted input: a claimed identity is honoured
    only when it names the account that owns the token, and none of them can
    turn an anonymous request into a staff identity.
    """
    session = _session_from_token(_bearer_token(req))
    if not session:
        return dict(ANONYMOUS_ACTOR)

    account_email = str(session.get('email') or '').strip().lower()
    account_user = str(session.get('username') or '').strip().lower()
    claimed = str(
        req.headers.get('X-Actor') or req.cookies.get('ngis_actor') or req.args.get('actor') or ''
    ).strip().lower()
    if claimed and claimed not in (account_email, account_user):
        # The token and the claimed identity disagree: trust the token only.
        claimed = ''

    identity = _resolve_identity(claimed or account_email or account_user)
    if identity:
        # A resolved person record may refine the id/name, but the role always
        # follows the authenticated account.
        identity['role'] = _normalise_role(session.get('role')) or identity['role']
        identity.pop('anonymous', None)
        return identity

    return {
        'id': str(session.get('id') or ''),
        'role': _normalise_role(session.get('role')) or 'student',
        'name': session.get('name') or ' '.join(
            [str(session.get('firstName') or ''), str(session.get('lastName') or '')]).strip(),
        'email': account_email,
        'campus': session.get('campus') or '',
        'department': session.get('department') or '',
    }


@exam_bp.before_request
def _reject_anonymous_writes():
    """No examination may be created, changed or deleted without a session."""
    if request.method in ('GET', 'HEAD', 'OPTIONS'):
        return None
    if _get_current_actor(request).get('anonymous'):
        return jsonify({'success': False, 'code': 'UNAUTHORIZED',
                        'error': 'Authentication required.'}), 401
    return None
def _log_audit(exam_id, actor, action, prev_state, new_state, notes="", details=None):
    try:
        conn = _conn()
        conn.execute("""
            INSERT INTO exam_audit_log (exam_id, actor_id, actor_role, actor_name, action, previous_state, new_state, notes, details_json, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            exam_id, actor['id'], actor['role'], actor['name'],
            action, prev_state, new_state, notes,
            json.dumps(details or {}), _now()
        ))
        conn.close()
    except Exception as e:
        print(f"Error logging exam audit event: {e}")

# ── API ROUTES ──────────────────────────────────────────────────────────────

@exam_bp.route('/api/exams', methods=['GET'])
def list_exams():
    """Retrieve exams filtered by search, department, class, status, or role."""
    init_exam_schema()
    actor = _get_current_actor(request)
    dept = request.args.get('dept', '').strip().lower()
    status = request.args.get('status', '').strip().lower()
    campus = request.args.get('campus', '').strip().lower()
    q = request.args.get('q', '').strip().lower()

    conn = _conn()
    try:
        sql = "SELECT * FROM exams WHERE 1=1"
        args = []
        if status != 'deleted' or actor['role'] == 'student':
            sql += " AND status <> 'deleted'"

        # Role-based visibility
        if actor['role'] == 'student':
            # Students only see published, completed, results_processing, or results_published
            sql += " AND status IN ('published', 'completed', 'results_processing', 'results_published')"
        elif actor['role'] == 'teacher':
            # Teachers see exams they created or for classes/subjects they teach
            sql += " AND (teacher_id = ? OR class_ids LIKE ?)"
            args.extend([actor['id'], f'%"{actor["id"]}"%'])

        if dept and dept != 'all':
            sql += " AND (LOWER(department_id) = ? OR LOWER(department_name) LIKE ?)"
            args.extend([dept, f"%{dept}%"])

        if status and status != 'all':
            sql += " AND LOWER(status) = ?"
            args.append(status)

        if campus and campus != 'all':
            sql += " AND (LOWER(campus_id) = ? OR LOWER(campus_name) LIKE ?)"
            args.extend([campus, f"%{campus}%"])

        sql += " ORDER BY exam_date ASC, start_time ASC"
        rows = conn.execute(sql, args).fetchall()

        results = []
        for r in rows:
            d = dict(r)
            d['class_ids'] = json.loads(d.get('class_ids') or '[]')
            d['class_names'] = json.loads(d.get('class_names') or '[]')
            d['prep_resources'] = json.loads(d.get('prep_resources_json') or '[]')
            d['attachments'] = json.loads(d.get('attachments_json') or '[]')

            # Search filter
            if q:
                match_txt = f"{d['title']} {d['subject_name']} {d['department_name']} {d['room_name']}".lower()
                if q not in match_txt:
                    continue

            # Student guard: Don't leak raw marks unless results are officially published
            if actor['role'] == 'student' and d['result_status'] != 'published':
                d['has_published_results'] = False
            else:
                d['has_published_results'] = (d['result_status'] == 'published')

            results.append(d)

        # Overview statistics
        all_exams = conn.execute("SELECT status, academic_status, operational_status, result_status FROM exams").fetchall()
        stats = {
            'total': len(all_exams),
            'published': sum(1 for e in all_exams if e['status'] in ('published', 'completed', 'results_published')),
            'draft': sum(1 for e in all_exams if e['status'] == 'draft'),
            'pending_review': sum(1 for e in all_exams if e['academic_status'] == 'pending'),
            'needs_correction': sum(1 for e in all_exams if e['academic_status'] == 'needs_correction'),
            'awaiting_grading': sum(1 for e in all_exams if e['status'] in ('published', 'completed') and e['result_status'] in ('not_started', 'draft')),
            'results_pending_approval': sum(1 for e in all_exams if e['result_status'] == 'submitted'),
            'results_published': sum(1 for e in all_exams if e['result_status'] == 'published'),
            'conflicts': sum(1 for e in all_exams if e['operational_status'] == 'conflict_detected')
        }

        return jsonify({'success': True, 'data': results, 'stats': stats, 'actor': actor})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>', methods=['GET'])
def get_exam_detail(exam_id):
    """Retrieve full details, enrolled roster, grading, and audit log."""
    init_exam_schema()
    actor = _get_current_actor(request)
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': f"Exam '{exam_id}' not found."}), 404

        exam = dict(row)
        exam['class_ids'] = json.loads(exam.get('class_ids') or '[]')
        exam['class_names'] = json.loads(exam.get('class_names') or '[]')
        exam['prep_resources'] = json.loads(exam.get('prep_resources_json') or '[]')
        exam['attachments'] = json.loads(exam.get('attachments_json') or '[]')

        # Role restrictions
        if actor['role'] == 'student':
            if exam['status'] not in ('published', 'completed', 'results_processing', 'results_published'):
                return jsonify({'success': False, 'error': "This examination is not currently published."}), 403

        # Retrieve enrolled student results
        results_rows = conn.execute("""
            SELECT * FROM exam_student_results WHERE exam_id = ? ORDER BY class_name ASC, student_name ASC
        """, (exam_id,)).fetchall()

        if len(results_rows) == 0:
            cids = json.loads(exam.get('class_ids') or '[]')
            _populate_exam_roster(conn, exam_id, cids, float(exam.get('max_marks') or 100.0))
            results_rows = conn.execute("""
                SELECT * FROM exam_student_results WHERE exam_id = ? ORDER BY class_name ASC, student_name ASC
            """, (exam_id,)).fetchall()

        results_list = []
        for r in results_rows:
            rd = dict(r)
            rd['correction_history'] = json.loads(rd.get('correction_history_json') or '[]')

            # If actor is student, only return their own record, and only if results are published
            if actor['role'] == 'student':
                if rd['student_id'] == actor['id']:
                    if exam['result_status'] == 'published':
                        results_list.append(rd)
                    else:
                        # Redact marks if unpublished
                        rd['score'] = None
                        rd['percentage'] = None
                        rd['letter_grade'] = ''
                        rd['gpa_points'] = None
                        rd['teacher_feedback'] = ''
                        results_list.append(rd)
            else:
                results_list.append(rd)

        exam['results'] = results_list

        # Retrieve audit trail
        audit_rows = conn.execute("""
            SELECT * FROM exam_audit_log WHERE exam_id = ? ORDER BY id DESC
        """, (exam_id,)).fetchall()
        exam['audit_log'] = [dict(a) for a in audit_rows]

        return jsonify({'success': True, 'data': exam, 'actor': actor})
    finally:
        conn.close()

@exam_bp.route('/api/exams', methods=['POST'])
def create_exam():
    """Create a new exam (Teacher or Admin)."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ('teacher', 'admin', 'principal'):
        return jsonify({'success': False, 'error': "Permission denied: only teachers or administrators may create exams."}), 403

    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()
    if not title:
        return jsonify({'success': False, 'error': "Examination title is required."}), 400

    exam_date = data.get('exam_date') or ''
    start_time = data.get('start_time') or '09:00'
    end_time = data.get('end_time') or '10:30'
    room_id = data.get('room_id') or 'room-hall-b'
    room_name = data.get('room_name') or 'Hall B · Desk #42'
    class_ids = data.get('class_ids') or ['cls-10a']
    class_names = data.get('class_names') or ['Grade 10A']
    submit_for_review = bool(data.get('submit_for_review', False))

    # Conflict check
    conflict = _check_schedule_conflict(None, exam_date, start_time, end_time, room_id, class_ids)
    if conflict:
        return jsonify({'success': False, 'error': f"Scheduling conflict: {conflict}"}), 409

    now_ts = _now()
    exam_id = f"EXM-{datetime.now().year}-{data.get('department_id', 'GEN')[:3].upper()}-{int(datetime.now().timestamp()) % 100000:05d}"

    status = 'submitted' if submit_for_review else 'draft'
    academic_status = 'pending' if submit_for_review else 'draft'

    conn = _conn()
    try:
        conn.execute("""
            INSERT INTO exams (
                id, title, exam_type, academic_year_id, term, campus_id, campus_name,
                department_id, department_name, subject_id, subject_name,
                teacher_id, teacher_name, class_ids, class_names,
                exam_date, start_time, end_time, duration_mins,
                room_id, room_name, seating_capacity, instructions,
                max_marks, passing_marks, weight_pct, syllabus,
                prep_resources_json, attachments_json,
                status, academic_status, operational_status, result_status,
                correction_notes, internal_notes,
                created_by, updated_by, created_at, updated_at
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            exam_id, title, data.get('exam_type', 'midterm'),
            data.get('academic_year_id', 'ay-2025-26'), data.get('term', 'Semester 2'),
            data.get('campus_id', 'cam-tk'), data.get('campus_name', 'Tuol Kork Main Campus'),
            data.get('department_id', 'english'), data.get('department_name', 'English Department'),
            data.get('subject_id', 'subj-eng'), data.get('subject_name', 'English Literature'),
            actor['id'], actor['name'],
            json.dumps(class_ids), json.dumps(class_names),
            exam_date, start_time, end_time, int(data.get('duration_mins', 90)),
            room_id, room_name, int(data.get('seating_capacity', 35)),
            data.get('instructions', ''),
            float(data.get('max_marks', 100.0)), float(data.get('passing_marks', 60.0)),
            float(data.get('weight_pct', 25.0)), data.get('syllabus', ''),
            json.dumps(data.get('prep_resources', [])), json.dumps(data.get('attachments', [])),
            status, academic_status, 'pending', 'not_started',
            '', '',
            actor['id'], actor['id'], now_ts, now_ts
        ))

        # Auto-enroll students belonging to selected class_ids into exam_student_results
        _populate_exam_roster(conn, exam_id, class_ids, float(data.get('max_marks', 100.0)))

        _log_audit(exam_id, actor, 'create', '', status, "Exam created in system.", {'title': title, 'classes': class_names})
        if submit_for_review:
            _log_audit(exam_id, actor, 'submit', 'draft', 'submitted', "Submitted directly to Principal for academic oversight.")

        return jsonify({'success': True, 'data': {'id': exam_id, 'status': status, 'academic_status': academic_status}}), 201
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>', methods=['PUT'])
def update_exam(exam_id):
    """Update exam details."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in STAFF_ROLES:
        return jsonify({'success': False, 'error': "Permission denied: students have read-only access to examinations."}), 403
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404

        current = dict(row)
        # Check permissions: teacher can only edit own drafts/needs_correction; admin can edit; principal can edit
        if actor['role'] == 'teacher':
            if current['teacher_id'] != actor['id']:
                return jsonify({'success': False, 'error': "You can only edit examinations you authored."}), 403
            if current['academic_status'] in ('approved', 'rejected') and current['status'] == 'published':
                return jsonify({'success': False, 'error': "Cannot silently modify an approved and published examination."}), 400

        data = request.get_json(silent=True) or {}
        now_ts = _now()

        # Check schedule conflict if date/time/room changed
        exam_date = data.get('exam_date', current['exam_date'])
        start_time = data.get('start_time', current['start_time'])
        end_time = data.get('end_time', current['end_time'])
        room_id = data.get('room_id', current['room_id'])
        class_ids = data.get('class_ids', json.loads(current.get('class_ids') or '[]'))

        if exam_date != current['exam_date'] or start_time != current['start_time'] or room_id != current['room_id']:
            conflict = _check_schedule_conflict(exam_id, exam_date, start_time, end_time, room_id, class_ids)
            if conflict:
                return jsonify({'success': False, 'error': f"Scheduling conflict: {conflict}"}), 409

        conn.execute("""
            UPDATE exams SET
                title = ?, exam_type = ?, term = ?, campus_id = ?, campus_name = ?,
                department_id = ?, department_name = ?, subject_id = ?, subject_name = ?,
                class_ids = ?, class_names = ?,
                exam_date = ?, start_time = ?, end_time = ?, duration_mins = ?,
                room_id = ?, room_name = ?, seating_capacity = ?, instructions = ?,
                max_marks = ?, passing_marks = ?, weight_pct = ?, syllabus = ?,
                prep_resources_json = ?, attachments_json = ?,
                updated_by = ?, updated_at = ?
            WHERE id = ?
        """, (
            data.get('title', current['title']),
            data.get('exam_type', current['exam_type']),
            data.get('term', current['term']),
            data.get('campus_id', current['campus_id']),
            data.get('campus_name', current['campus_name']),
            data.get('department_id', current['department_id']),
            data.get('department_name', current['department_name']),
            data.get('subject_id', current['subject_id']),
            data.get('subject_name', current['subject_name']),
            json.dumps(class_ids),
            json.dumps(data.get('class_names', json.loads(current.get('class_names') or '[]'))),
            exam_date, start_time, end_time,
            int(data.get('duration_mins', current['duration_mins'])),
            room_id, data.get('room_name', current['room_name']),
            int(data.get('seating_capacity', current['seating_capacity'])),
            data.get('instructions', current['instructions']),
            float(data.get('max_marks', current['max_marks'])),
            float(data.get('passing_marks', current['passing_marks'])),
            float(data.get('weight_pct', current['weight_pct'])),
            data.get('syllabus', current['syllabus']),
            json.dumps(data.get('prep_resources', json.loads(current.get('prep_resources_json') or '[]'))),
            json.dumps(data.get('attachments', json.loads(current.get('attachments_json') or '[]'))),
            actor['id'], now_ts, exam_id
        ))

        _log_audit(exam_id, actor, 'update', current['status'], current['status'], "Exam specification updated.")
        return jsonify({'success': True, 'message': "Examination updated successfully."})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>', methods=['DELETE'])
def delete_exam(exam_id):
    """Archive an eligible examination without deleting academic history."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in STAFF_ROLES:
        return jsonify({'success': False, 'error': "Permission denied: students cannot archive examinations."}), 403
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404
        current = dict(row)

        if actor['role'] == 'teacher':
            if current['teacher_id'] != actor['id']:
                return jsonify({'success': False, 'error': 'You can only archive examinations you created.'}), 403
            if current['status'] not in ('draft', 'needs_correction', 'rejected', 'cancelled'):
                return jsonify({'success': False, 'error': 'Only your draft, returned, rejected, or already-cancelled examinations can be archived. Use Cancel Schedule for an approved or published schedule.'}), 409
        elif actor['role'] not in ('principal', 'superadmin', 'admin'):
            return jsonify({'success': False, 'error': 'Permission denied.'}), 403

        if current['status'] == 'deleted':
            return jsonify({'success': False, 'error': 'This examination is already archived.'}), 409
        if current['status'] not in ('draft', 'needs_correction', 'rejected', 'cancelled'):
            return jsonify({'success': False, 'error': 'Approved, submitted, and published examinations must be cancelled or reviewed, not archived.'}), 409
        if _has_exam_academic_activity(conn, current):
            return jsonify({'success': False, 'error': 'This examination contains attendance or result data and cannot be archived from this workflow.'}), 409

        now_ts = _now()
        conn.execute("UPDATE exams SET status='deleted', updated_by=?, updated_at=? WHERE id=?",
                     (actor['id'], now_ts, exam_id))
        EXAM_UNDO_LEDGER[exam_id] = {
            'kind': 'delete',
            'row': current,
            'createdAt': time.time(),
            'actorId': actor.get('id'),
        }
        _log_audit(exam_id, actor, 'archive', current['status'], 'deleted',
                   'Examination archived from active calendars; roster, result rows, attachments, and audit history were preserved.')
        return jsonify({'success': True, 'message': f"Exam '{exam_id}' archived. Academic records were preserved."})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>/unpublish', methods=['POST'])
def unpublish_exam(exam_id):
    """Admin unpublishes an exam back to draft (if results not yet published)."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ('admin', 'principal', 'superadmin'):
        return jsonify({'success': False, 'error': "Permission denied."}), 403
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404
        current = dict(row)
        if current['result_status'] == 'published':
            return jsonify({'success': False, 'error': "Cannot unpublish an exam whose results are officially published."}), 400

        now_ts = _now()
        conn.execute("UPDATE exams SET status = 'draft', updated_at = ? WHERE id = ?", (now_ts, exam_id))
        _log_audit(exam_id, actor, 'unpublish', current['status'], 'draft', "Exam timetable unpublished by administrator.")
        return jsonify({'success': True, 'message': f"Exam '{exam_id}' unpublished."})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>/submit', methods=['POST'])
def submit_exam_for_review(exam_id):
    """Teacher submits draft or corrected exam to Principal for academic review."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in STAFF_ROLES:
        return jsonify({'success': False, 'error': "Permission denied: students cannot submit examinations."}), 403
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404
        current = dict(row)

        if actor['role'] == 'teacher' and current['teacher_id'] != actor['id']:
            return jsonify({'success': False, 'error': "You can only submit examinations you authored."}), 403

        now_ts = _now()
        conn.execute("""
            UPDATE exams SET
                status = 'submitted',
                academic_status = 'pending',
                updated_by = ?,
                updated_at = ?
            WHERE id = ?
        """, (actor['id'], now_ts, exam_id))

        _log_audit(exam_id, actor, 'submit', current['status'], 'submitted', "Examination submitted to Principal for academic review.")
        return jsonify({'success': True, 'message': "Examination submitted for Principal review."})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>/review', methods=['POST'])
def principal_review_exam(exam_id):
    """Principal approves, requests correction, or rejects an exam proposal."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ACADEMIC_APPROVER_ROLES:
        return jsonify({'success': False, 'error': "Only the Principal may approve academic examination content."}), 403

    data = request.get_json(silent=True) or {}
    decision = (data.get('decision') or '').strip().lower() # 'approve', 'request_correction', 'reject'
    reason = (data.get('reason') or '').strip()
    internal_notes = (data.get('internal_notes') or '').strip()

    if decision in ('request_correction', 'reject') and not reason:
        return jsonify({'success': False, 'error': "A documented reason is mandatory when requesting corrections or rejecting an examination."}), 400

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404
        current = dict(row)

        now_ts = _now()
        if decision == 'approve':
            new_status = 'approved'
            academic_status = 'approved'
            notes = reason or "Approved academic syllabus and exam specifications."
            conn.execute("""
                UPDATE exams SET
                    status = ?, academic_status = ?, approved_by = ?, approved_at = ?,
                    internal_notes = ?, updated_by = ?, updated_at = ?
                WHERE id = ?
            """, (new_status, academic_status, actor['id'], now_ts, internal_notes, actor['id'], now_ts, exam_id))
        elif decision == 'request_correction':
            new_status = 'needs_correction'
            academic_status = 'needs_correction'
            notes = reason
            conn.execute("""
                UPDATE exams SET
                    status = ?, academic_status = ?, correction_notes = ?, internal_notes = ?,
                    updated_by = ?, updated_at = ?
                WHERE id = ?
            """, (new_status, academic_status, reason, internal_notes, actor['id'], now_ts, exam_id))
        elif decision == 'reject':
            new_status = 'rejected'
            academic_status = 'rejected'
            notes = reason
            conn.execute("""
                UPDATE exams SET
                    status = ?, academic_status = ?, correction_notes = ?, internal_notes = ?,
                    updated_by = ?, updated_at = ?
                WHERE id = ?
            """, (new_status, academic_status, reason, internal_notes, actor['id'], now_ts, exam_id))
        else:
            return jsonify({'success': False, 'error': f"Invalid decision '{decision}'. Use 'approve', 'request_correction', or 'reject'."}), 400

        _log_audit(exam_id, actor, decision, current['academic_status'], academic_status, notes, {'internal_notes': internal_notes})
        return jsonify({'success': True, 'message': f"Academic decision '{decision}' recorded successfully.", 'academic_status': academic_status})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>/operational-check', methods=['POST'])
def admin_operational_check(exam_id):
    """Admin confirms operational readiness and resolves room/session allocations."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ('admin', 'principal', 'superadmin'):
        return jsonify({'success': False, 'error': "Permission denied: admin role required for operational readiness."}), 403

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404
        current = dict(row)

        class_ids = json.loads(current.get('class_ids') or '[]')
        conflict = _check_schedule_conflict(exam_id, current['exam_date'], current['start_time'], current['end_time'], current['room_id'], class_ids)

        now_ts = _now()
        if conflict:
            conn.execute("UPDATE exams SET operational_status = 'conflict_detected', updated_at = ? WHERE id = ?", (now_ts, exam_id))
            _log_audit(exam_id, actor, 'conflict_detected', current['operational_status'], 'conflict_detected', conflict)
            return jsonify({'success': False, 'conflict': conflict, 'operational_status': 'conflict_detected'})

        conn.execute("UPDATE exams SET operational_status = 'confirmed', updated_at = ? WHERE id = ?", (now_ts, exam_id))
        _log_audit(exam_id, actor, 'confirm_operations', current['operational_status'], 'confirmed', "Room allocation, seating, and invigilator readiness verified.")
        return jsonify({'success': True, 'message': "Operational readiness confirmed without conflict.", 'operational_status': 'confirmed'})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>/publish', methods=['POST'])
def publish_exam(exam_id):
    """Publish examination schedule to students (Requires Principal approval!)."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ACADEMIC_APPROVER_ROLES:
        return jsonify({'success': False, 'error': "Only the Principal may publish examination schedules."}), 403

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404
        current = dict(row)

        # STRICT ACADEMIC CONSTRAINT: Cannot publish without Principal academic approval!
        if current['academic_status'] != 'approved':
            return jsonify({'success': False, 'error': "Cannot publish examination: Principal academic approval is required before release."}), 400

        now_ts = _now()
        conn.execute("""
            UPDATE exams SET
                status = 'published',
                operational_status = 'confirmed',
                published_by = ?,
                published_at = ?,
                updated_by = ?,
                updated_at = ?
            WHERE id = ?
        """, (actor['id'], now_ts, actor['id'], now_ts, exam_id))

        _log_audit(exam_id, actor, 'publish_exam', current['status'], 'published', "Official exam timetable published to student and teacher portals.")
        return jsonify({'success': True, 'message': "Examination timetable published successfully."})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>/grades', methods=['GET'])
def get_exam_grades(exam_id):
    """Retrieve enrolled student roster and recorded marks."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor.get('anonymous'):
        return jsonify({'success': False, 'code': 'UNAUTHORIZED', 'error': 'Authentication required.'}), 401
    if actor['role'] not in ('teacher', 'principal', 'admin', 'superadmin'):
        return jsonify({'success': False, 'error': 'Permission denied.'}), 403
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404
        exam = dict(row)
        if actor['role'] == 'teacher' and exam.get('teacher_id') != actor['id']:
            return jsonify({'success': False, 'error': 'You can only view results for examinations you created.'}), 403

        # Retrieve student results
        results = conn.execute("""
            SELECT * FROM exam_student_results WHERE exam_id = ? ORDER BY class_name ASC, student_name ASC
        """, (exam_id,)).fetchall()

        if len(results) == 0:
            cids = json.loads(exam.get('class_ids') or '[]')
            _populate_exam_roster(conn, exam_id, cids, float(exam.get('max_marks') or 100.0))
            results = conn.execute("""
                SELECT * FROM exam_student_results WHERE exam_id = ? ORDER BY class_name ASC, student_name ASC
            """, (exam_id,)).fetchall()

        roster = [dict(r) for r in results]
        return jsonify({'success': True, 'exam': exam, 'data': roster})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>/grades', methods=['POST', 'PUT'])
def save_exam_grades(exam_id):
    """Teacher records attendance and enters student exam marks."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ('teacher', 'principal', 'admin', 'superadmin'):
        return jsonify({'success': False, 'error': "Permission denied: teacher role required to record examination grades."}), 403

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404
        current = dict(row)
        if actor['role'] == 'teacher' and current.get('teacher_id') != actor['id']:
            return jsonify({'success': False, 'error': 'You can only record results for examinations you created.'}), 403

        if current['result_status'] == 'published' and actor['role'] == 'teacher':
            return jsonify({'success': False, 'error': "Results have been published and locked. Contact the Principal to reopen grading."}), 400

        data = request.get_json(silent=True) or {}
        grades_list = data.get('grades') or []
        submit_results = bool(data.get('submit_for_approval', False))

        now_ts = _now()
        max_marks = float(current['max_marks'])

        for g in grades_list:
            st_id = g.get('student_id')
            if not st_id: continue
            att = g.get('attendance_status', 'present')
            raw_score = g.get('score')
            score = float(raw_score) if raw_score is not None and str(raw_score).strip() != '' else None
            if score is not None:
                score = min(max(0.0, score), max_marks)
            feedback = g.get('teacher_feedback', '').strip()

            pct, letter, pts = _calc_grade_and_points(score, max_marks)

            conn.execute("""
                UPDATE exam_student_results SET
                    attendance_status = ?,
                    score = ?,
                    percentage = ?,
                    letter_grade = ?,
                    gpa_points = ?,
                    teacher_feedback = ?,
                    updated_at = ?
                WHERE exam_id = ? AND student_id = ?
            """, (att, score, pct, letter, pts, feedback, now_ts, exam_id, st_id))

        new_result_status = 'submitted' if submit_results else 'draft'
        new_lifecycle = 'results_processing' if submit_results else current['status']

        conn.execute("""
            UPDATE exams SET
                result_status = ?,
                status = ?,
                updated_by = ?,
                updated_at = ?
            WHERE id = ?
        """, (new_result_status, new_lifecycle, actor['id'], now_ts, exam_id))

        action_name = 'submit_grades' if submit_results else 'record_grades'
        _log_audit(exam_id, actor, action_name, current['result_status'], new_result_status,
                   "Exam grades and attendance records updated.", {'count': len(grades_list), 'submitted': submit_results})

        return jsonify({'success': True, 'message': "Grades saved successfully.", 'result_status': new_result_status})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>/approve-results', methods=['POST'])
def approve_exam_results(exam_id):
    """Principal approves teacher-submitted results or returns for correction."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ACADEMIC_APPROVER_ROLES:
        return jsonify({'success': False, 'error': "Only the Principal may approve examination results."}), 403

    data = request.get_json(silent=True) or {}
    decision = (data.get('decision') or 'approve').strip().lower()
    reason = (data.get('reason') or '').strip()

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404
        current = dict(row)

        now_ts = _now()
        if decision == 'approve':
            new_status = 'approved'
            conn.execute("UPDATE exams SET result_status = 'approved', updated_at = ? WHERE id = ?", (now_ts, exam_id))
            _log_audit(exam_id, actor, 'approve_grades', current['result_status'], 'approved', "Principal approved grade completeness and class distribution.")
        elif decision == 'request_correction':
            new_status = 'needs_correction'
            conn.execute("UPDATE exams SET result_status = 'needs_correction', correction_notes = ?, updated_at = ? WHERE id = ?", (reason, now_ts, exam_id))
            _log_audit(exam_id, actor, 'return_grades', current['result_status'], 'needs_correction', reason)
        else:
            return jsonify({'success': False, 'error': "Invalid decision."}), 400

        return jsonify({'success': True, 'result_status': new_status})
    finally:
        conn.close()

@exam_bp.route('/api/exams/<exam_id>/publish-results', methods=['POST'])
def publish_exam_results(exam_id):
    """Authorize release of grades to student and parent portals."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ACADEMIC_APPROVER_ROLES:
        return jsonify({'success': False, 'error': "Only the Principal may publish examination results."}), 403

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': "Exam not found."}), 404
        current = dict(row)

        now_ts = _now()
        conn.execute("""
            UPDATE exams SET
                result_status = 'published',
                status = 'results_published',
                results_published_by = ?,
                results_published_at = ?,
                updated_by = ?,
                updated_at = ?
            WHERE id = ?
        """, (actor['id'], now_ts, actor['id'], now_ts, exam_id))

        # Lock student result rows
        conn.execute("UPDATE exam_student_results SET is_locked = 1 WHERE exam_id = ?", (exam_id,))

        _log_audit(exam_id, actor, 'publish_results', current['result_status'], 'published', "Results released to student portal.")
        return jsonify({'success': True, 'message': "Examination results published successfully."})
    finally:
        conn.close()

def _build_pdf_bytes(lines):
    """Generate a valid single-page PDF document for seeded examination attachments."""
    def _pdf_esc(txt):
        return str(txt or '').replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')

    stream_ops = ["BT", "/F1 14 Tf", "50 760 Td", f"({_pdf_esc(lines[0] if lines else 'NGIS Examination Document')}) Tj"]
    y_step = -22
    stream_ops.append("/F1 10 Tf")
    for line in lines[1:32]:
        stream_ops.append(f"0 {y_step} Td ({_pdf_esc(line[:92])}) Tj")
        y_step = -16
    stream_ops.append("ET")
    content = "\n".join(stream_ops).encode("latin-1", "replace")

    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        f"5 0 obj << /Length {len(content)} >> stream\n".encode("ascii") + content + b"\nendstream endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    return bytes(out)


def _student_profile_context(conn, student_id, actor, enrolled_class_ids, exams):
    """Automatically resolve student's campus, departments, grades, classes, and academic year."""
    overlay = _read_json('data/students_overlay.json', [])
    st_row = next((s for s in overlay if isinstance(s, dict) and str(s.get('id')) == str(student_id)), {})
    enr_rows = conn.execute(
        "SELECT class_id, academic_year_id, department_id, grade FROM enrollments "
        "WHERE student_id=? AND (status='active' OR status='' OR status IS NULL)",
        (student_id,),
    ).fetchall()
    directory = _directory_maps(conn)
    class_label_map = {c['id']: c['name'] for c in directory['classes']}

    grades = []
    classes = []
    depts = {}
    ay_ids = []
    for er in enr_rows:
        cid = er['class_id']
        if cid:
            lbl = class_label_map.get(cid) or cid.upper()
            if lbl not in classes:
                classes.append(lbl)
            m = re.search(r'(Grade\s+\d+)', lbl, re.I)
            g = er['grade'] or (m.group(1) if m else lbl)
            if g and g not in grades:
                grades.append(g)
        if er['academic_year_id'] and er['academic_year_id'] not in ay_ids:
            ay_ids.append(er['academic_year_id'])
        if er['department_id']:
            did = _canonical_department_id(er['department_id'])
            depts[did] = _department_name(did)

    if st_row.get('grade') and st_row['grade'] not in grades:
        grades.insert(0, st_row['grade'])
    for ex in exams:
        did = _canonical_department_id(ex.get('department_id'))
        if did:
            depts[did] = ex.get('department') or _department_name(did)
        for cname in (ex.get('classes') or []):
            if cname not in classes:
                classes.append(cname)

    campuses = sorted({ex.get('campus') for ex in exams if ex.get('campus')})
    if not campuses and actor.get('campus'):
        campuses = [actor['campus']]
    if not campuses:
        campuses = ['Tuol Kork Main Campus']

    ay_name = '2025-2026'
    if ay_ids:
        ay_row = conn.execute("SELECT name FROM academic_years WHERE id=?", (ay_ids[0],)).fetchone()
        if ay_row and ay_row['name']:
            ay_name = ay_row['name']

    return {
        'id': student_id,
        'name': st_row.get('name') or actor.get('name') or student_id,
        'campus': campuses[0],
        'campuses': campuses,
        'academic_year': ay_name,
        'grades': grades or ([st_row['grade']] if st_row.get('grade') else ['Grade 10']),
        'classes': classes or ['Grade 10A'],
        'class_ids': enrolled_class_ids,
        'departments': [{'id': k, 'name': v} for k, v in depts.items()],
    }


@exam_bp.route('/api/exams/student', methods=['GET'])
def get_student_exams():
    """Personal examination calendar: published exams for real enrolled classes only."""
    init_exam_schema()
    actor = _get_current_actor(request)
    requested_id = (request.args.get('student_id') or '').strip()
    if requested_id and requested_id != actor['id'] and actor['role'] not in STAFF_ROLES:
        return jsonify({'success': False, 'error': 'You may only view your own examination schedule.'}), 403
    student_id = requested_id or actor['id']

    exam_type = (request.args.get('exam_type') or request.args.get('type') or '').strip().lower()
    month = (request.args.get('month') or '').strip()
    dept_raw = str(request.args.get('dept') or '').strip().lower()
    dept_canonical = _canonical_department_id(dept_raw).lower()

    conn = _conn()
    try:
        enrollments = conn.execute(
            "SELECT class_id FROM enrollments WHERE student_id=? AND (status='active' OR status='' OR status IS NULL)",
            (student_id,),
        ).fetchall()
        enrolled_class_ids = [r['class_id'] for r in enrollments]

        rows = conn.execute(
            "SELECT * FROM exams WHERE status IN "
            "('published', 'completed', 'results_processing', 'results_published') "
            "ORDER BY exam_date ASC, start_time ASC"
        ).fetchall()

        now_dt = datetime.now()
        exams = []
        for row in rows:
            data = _student_exam_view(row)
            class_ids = data['class_ids']
            if not any(cid in enrolled_class_ids for cid in class_ids):
                continue
            if exam_type and exam_type != 'all' and data['exam_type'] != _canonical_exam_type(exam_type):
                continue
            if month and month != 'all' and not str(data['exam_date']).startswith(month):
                continue
            if dept_raw and dept_raw != 'all':
                row_dept = str(data['department_id'] or '').lower()
                row_dept_canonical = _canonical_department_id(row_dept).lower()
                haystack = (row_dept + ' ' + row_dept_canonical + ' ' +
                            data['department'] + ' ' + data['subject']).lower()
                wanted = {dept_raw, dept_canonical}
                if not (wanted & {row_dept, row_dept_canonical}) and not any(token in haystack for token in wanted):
                    continue

            try:
                exam_dt = datetime.strptime(data['exam_date'] + ' ' + data['end_time'], '%Y-%m-%d %H:%M')
            except Exception:
                try:
                    exam_dt = datetime.strptime(data['exam_date'], '%Y-%m-%d')
                except Exception:
                    exam_dt = None
            data['completed'] = bool(exam_dt and exam_dt < now_dt)
            exams.append(data)

        upcoming = [e for e in exams if not e['completed']]
        completed = [e for e in exams if e['completed']]
        months = sorted({e['exam_date'][:7] for e in exams if e['exam_date']})
        profile_ctx = _student_profile_context(conn, student_id, actor, enrolled_class_ids, exams)

        return jsonify({
            'success': True,
            'student_id': student_id,
            'student_name': profile_ctx['name'],
            'student_profile': profile_ctx,
            'enrolled_classes': enrolled_class_ids,
            'exams': exams,
            'upcoming': upcoming,
            'completed': completed,
            'months': months,
            'types': [{'id': k, 'label': v} for k, v in EXAM_TYPES.items()],
            'next_exam': upcoming[0] if upcoming else None,
            'roadmap': exams,          # legacy key for older bookmarks
            'published_results': [],   # result data is intentionally not part of this workspace
            'total_count': len(exams),
        })
    finally:
        conn.close()


@exam_bp.route('/api/exams/student/<exam_id>/attachments/<path:filename>', methods=['GET'])
def get_student_exam_attachment(exam_id, filename):
    """Serve authorized published examination documents for enrolled students only."""
    init_exam_schema()
    actor = _get_current_actor(request)
    safe_name = os.path.basename(str(filename or '').strip())
    if not safe_name:
        return jsonify({'success': False, 'error': 'Invalid attachment filename.'}), 400

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        exam = _student_exam_view(row)

        if actor['role'] not in STAFF_ROLES:
            if row['status'] not in ('published', 'completed', 'results_processing', 'results_published'):
                return jsonify({'success': False, 'error': 'This examination document is not published for student access.'}), 403
            enr = conn.execute(
                "SELECT class_id FROM enrollments WHERE student_id=? AND (status='active' OR status='' OR status IS NULL)",
                (actor['id'],),
            ).fetchall()
            enrolled = {r['class_id'] for r in enr}
            if not any(cid in enrolled for cid in (exam.get('class_ids') or [])):
                return jsonify({'success': False, 'error': 'You are not enrolled in this examination.'}), 403

        att_match = next((a for a in exam.get('attachments', []) if a['name'] == safe_name), None)
        if not att_match:
            return jsonify({'success': False, 'error': 'Attachment not found on this examination.'}), 404

        as_download = request.args.get('download') == '1'
        for folder in (ROOT / 'assets' / 'uploads' / 'exams', ROOT / 'assets' / 'uploads'):
            candidate = folder / safe_name
            if candidate.exists() and candidate.is_file():
                return send_file(candidate, as_attachment=as_download, download_name=safe_name)

        # Generate valid PDF specification for seeded exam attachment entries
        pdf_lines = [
            f"NEW GATEWAY INTERNATIONAL SCHOOL - OFFICIAL EXAM DOCUMENT",
            f"Document: {safe_name}",
            f"Examination: {exam.get('title', '')}",
            f"Subject: {exam.get('subject', '')}  |  Department: {exam.get('department', '')}",
            f"Date & Time: {exam.get('exam_date', '')}  ({exam.get('start_time', '')} - {exam.get('end_time', '')})",
            f"Campus: {exam.get('campus', '')}",
            f"Room: {exam.get('room_name', '')}",
            f"Classes: {', '.join(exam.get('classes') or [])}",
            f"Invigilator: {exam.get('teacher', '')}",
            f"Instructions: {exam.get('instructions', 'Follow official examination guidelines.')}",
            f"Syllabus Coverage: {exam.get('syllabus', '')}",
        ]
        pdf_bytes = _build_pdf_bytes(pdf_lines)
        disp = f'attachment; filename="{safe_name}"' if as_download else f'inline; filename="{safe_name}"'
        return Response(pdf_bytes, mimetype='application/pdf', headers={'Content-Disposition': disp})
    finally:
        conn.close()

# ── SIMPLIFIED EXAMINATION SCHEDULING WORKSPACE ──────────────────────────
# Teachers create schedules, Principals review/publish, Admins monitor,
# students only see published schedules for their own enrolled classes.

def _has_exam_academic_activity(conn, exam):
    """Return whether results contain teacher-entered or finalized academic data.

    Exam creation pre-populates blank roster rows, so row existence alone is
    not evidence of marked work. Treat a non-default result workflow, marks,
    attendance changes, feedback, correction history, or locks as protected.
    """
    if not exam:
        return False
    result_status = str(exam.get('result_status') or 'not_started').strip().lower()
    if result_status not in ('', 'not_started'):
        return True
    row = conn.execute("""
        SELECT 1 FROM exam_student_results
        WHERE exam_id=? AND (
            score IS NOT NULL OR
            (COALESCE(attendance_status, '') NOT IN ('', 'present')) OR
            COALESCE(teacher_feedback, '') <> '' OR
            COALESCE(correction_history_json, '[]') NOT IN ('', '[]') OR
            COALESCE(is_locked, 0) <> 0
        )
        LIMIT 1
    """, (exam.get('id'),)).fetchone()
    return row is not None


def _simple_conflict(conn, exam_id, exam_date, start_time, end_time, class_ids, subject_id, exam_type, room_name='', teacher_id=''):
    if not (exam_date and start_time and end_time):
        return None
    rows = conn.execute(
        "SELECT id, title, class_ids, subject_id, exam_type, start_time, end_time, room_name, teacher_id "
        "FROM exams WHERE exam_date=? AND status NOT IN ('cancelled', 'rejected', 'deleted')",
        (exam_date,),
    ).fetchall()
    norm_room = str(room_name or '').strip().lower()
    if norm_room in ('tba', 'room tba', ''):
        norm_room = ''
    for row in rows:
        if exam_id and row['id'] == exam_id:
            continue
        if not (start_time < row['end_time'] and end_time > row['start_time']):
            continue
        shared = set(class_ids or []).intersection(set(_json_list(row['class_ids'])))
        if shared:
            return "Class {0} already has '{1}' at {2}–{3}.".format(
                sorted(shared)[0], row['title'], row['start_time'], row['end_time'])
        if subject_id and row['subject_id'] == subject_id and _canonical_exam_type(row['exam_type']) == exam_type:
            return "A {0} for this subject is already scheduled on this date.".format(EXAM_TYPES[exam_type])
        row_room = str(row['room_name'] or '').strip().lower()
        if norm_room and row_room and row_room == norm_room:
            return "Classroom '{0}' is already booked for '{1}' at {2}–{3}.".format(
                row['room_name'], row['title'], row['start_time'], row['end_time'])
        if teacher_id and row['teacher_id'] == teacher_id:
            return "You already have '{0}' scheduled at {1}–{2} on this date.".format(
                row['title'], row['start_time'], row['end_time'])
    return None

def _validate_simple_payload(conn, data, actor, existing=None):
    """Validate a create/update payload.

    `existing` is the stored exam row on update. A teacher may only introduce
    subject/class pairs inside their own assignment scope, but pairs that are
    already on their own stored examination stay permitted so that a pure
    reschedule (date/time/room) is not treated as a new assignment.
    """
    if actor['role'] not in ('teacher', 'principal', 'superadmin', 'admin'):
        return None, (jsonify({'success': False, 'error': 'Permission denied.'}), 403)

    department_id = _canonical_department_id(data.get('department_id'))
    subject_id = str(data.get('subject_id') or '').strip()
    exam_type = _canonical_exam_type(data.get('exam_type'))
    exam_date = str(data.get('exam_date') or '').strip()
    start_time = str(data.get('start_time') or '').strip()
    end_time = str(data.get('end_time') or '').strip()
    class_ids = [str(c).strip() for c in (data.get('class_ids') or []) if str(c).strip()]

    if exam_type not in EXAM_TYPES:
        return None, (jsonify({'success': False, 'error': 'Unsupported examination type.'}), 400)
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', exam_date):
        return None, (jsonify({'success': False, 'error': 'A valid examination date is required.'}), 400)
    if not re.fullmatch(r'\d{2}:\d{2}', start_time) or not re.fullmatch(r'\d{2}:\d{2}', end_time):
        return None, (jsonify({'success': False, 'error': 'Valid start and end times are required.'}), 400)
    if start_time >= end_time:
        return None, (jsonify({'success': False, 'error': 'End time must be after start time.'}), 400)
    if not class_ids:
        return None, (jsonify({'success': False, 'error': 'Select at least one class.'}), 400)

    subject = conn.execute("SELECT id, name FROM subjects WHERE id=?", (subject_id,)).fetchone()
    if not subject:
        return None, (jsonify({'success': False, 'error': 'Select a valid subject from the school catalogue.'}), 400)

    directory = _directory_maps(conn)
    class_names = {c['id']: c['name'] for c in directory['classes']}
    missing = [c for c in class_ids if c not in class_names]
    if missing:
        return None, (jsonify({'success': False, 'error': 'Unknown class: ' + ', '.join(missing)}), 400)

    if actor['role'] == 'teacher':
        scope = _teacher_assignments(conn, actor['id'])
        retained = set()
        if existing is not None:
            retained_subject = str(existing.get('subject_id') or '').strip()
            try:
                retained_classes = [str(c).strip() for c in json.loads(existing.get('class_ids') or '[]')]
            except Exception:
                retained_classes = []
            retained = {(retained_subject, c) for c in retained_classes if c}
        unauthorised = [(sid, cid) for sid, cid in ((subject_id, c) for c in class_ids)
                        if (sid, cid) not in scope['pairs'] and (sid, cid) not in retained]
        if unauthorised:
            return None, (jsonify({
                'success': False,
                'error': 'You can only schedule examinations for subjects and classes assigned to you.'
            }), 403)
        if department_id and scope['departments'] and department_id not in scope['departments']:
            return None, (jsonify({'success': False, 'error': 'This department is outside your assignment.'}), 403)

    if actor['role'] == 'principal':
        own_dept = _canonical_department_id(actor.get('department')).lower()
        if own_dept and department_id and department_id.lower() not in own_dept and _department_name(department_id).lower() not in own_dept:
            return None, (jsonify({'success': False, 'error': 'This department is outside your assigned scope.'}), 403)

    dept_name = _department_name(department_id)
    campus_id = str(data.get('campus_id') or (existing.get('campus_id') if existing else '') or '').strip()
    campus_name = str(data.get('campus_name') or (existing.get('campus_name') if existing else '') or '')
    for campus in directory['campuses']:
        if campus_id and str(campus['id']).lower() == campus_id.lower():
            campus_name = campus['name']
            break
    if not campus_name and campus_id:
        campus_name = campus_id
    if not campus_id and actor.get('campus'):
        for campus in directory['campuses']:
            if str(campus['name']).lower() == str(actor['campus']).lower():
                campus_id, campus_name = campus['id'], campus['name']
                break

    try:
        parsed_exam_date = datetime.strptime(exam_date, '%Y-%m-%d')
        parsed_start = datetime.strptime(start_time, '%H:%M')
        parsed_end = datetime.strptime(end_time, '%H:%M')
    except Exception:
        return None, (jsonify({'success': False, 'error': 'Invalid examination date or time.'}), 400)
    if parsed_exam_date.weekday() >= 5:
        return None, (jsonify({'success': False, 'error': 'Examinations must be scheduled on a weekday (Monday–Friday).'}), 400)
    if parsed_start >= parsed_end:
        return None, (jsonify({'success': False, 'error': 'End time must be after the start time.'}), 400)

    room_name = str(data.get('room_name') or '').strip()[:80]
    instructions = str(data.get('instructions') or '').strip()[:2000]
    title = str(data.get('title') or '').strip()[:120] or '{0} — {1}'.format(subject['name'], EXAM_TYPES[exam_type])

    return {
        'title': title,
        'exam_type': exam_type,
        'department_id': department_id,
        'department_name': dept_name,
        'subject_id': subject_id,
        'subject_name': subject['name'],
        'class_ids': class_ids,
        'class_names': [class_names[c] for c in class_ids],
        'exam_date': exam_date,
        'start_time': start_time,
        'end_time': end_time,
        'room_name': room_name,
        'instructions': instructions,
        'campus_id': campus_id,
        'campus_name': campus_name,
    }, None

def _simple_query(conn, actor, args):
    role = actor['role']
    if role not in STAFF_ROLES:
        return None, (jsonify({'success': False, 'error': 'This workspace is not available to students.'}), 403)

    sql = "SELECT * FROM exams WHERE status NOT IN ('deleted')"
    params = []
    if role == 'teacher':
        scope = _teacher_assignments(conn, actor['id'])
        if not scope['pairs']:
            return [], None
        sql += " AND teacher_id=?"
        params.append(actor['id'])
    elif role == 'principal':
        own_dept = _canonical_department_id(actor.get('department')).lower()
        if own_dept:
            sql += " AND (LOWER(department_id)=? OR LOWER(department_name) LIKE ?)"
            params.extend([own_dept, '%' + own_dept + '%'])

    q = str(args.get('q') or '').strip().lower()
    exam_type = str(args.get('exam_type') or args.get('type') or '').strip().lower()
    status = str(args.get('status') or '').strip().lower()
    month = str(args.get('month') or '').strip()
    dept = _canonical_department_id(args.get('dept')).lower()
    campus = str(args.get('campus') or '').strip().lower()
    class_id = str(args.get('class_id') or '').strip()

    if exam_type and exam_type != 'all':
        sql += " AND exam_type=?"
        params.append(_canonical_exam_type(exam_type))
    if status and status != 'all':
        if status == 'pending':
            sql += " AND academic_status='pending'"
        else:
            sql += " AND status=?"
            params.append(status)
    if month and month != 'all':
        sql += " AND substr(exam_date,1,7)=?"
        params.append(month)
    if dept and dept != 'all':
        sql += " AND (LOWER(department_id)=? OR LOWER(department_name) LIKE ?)"
        params.extend([dept, '%' + dept + '%'])
    if campus and campus != 'all':
        sql += " AND (LOWER(campus_id)=? OR LOWER(campus_name) LIKE ?)"
        params.extend([campus, '%' + campus + '%'])
    sql += " ORDER BY exam_date ASC, start_time ASC"
    rows = conn.execute(sql, params).fetchall()

    all_rows = [dict(r) for r in rows]
    if class_id and class_id != 'all':
        all_rows = [r for r in all_rows if class_id in _json_list(r.get('class_ids'))]
    if q:
        all_rows = [r for r in all_rows if q in (
            str(r.get('subject_name') or '') + ' ' + str(r.get('title') or '') + ' ' +
            str(r.get('department_name') or '') + ' ' +
            ' '.join(_json_list(r.get('class_names')))
        ).lower()]
    return all_rows, None

@exam_bp.route('/api/exams/options', methods=['GET'])
def get_exam_options():
    """Catalogue options for the create/edit form, scoped to the current actor."""
    init_exam_schema()
    actor = _get_current_actor(request)
    conn = _conn()
    try:
        directory = _directory_maps(conn)
        if actor['role'] == 'teacher':
            scope = _teacher_assignments(conn, actor['id'])
            allowed_subjects = scope['subjects']
            allowed_classes = scope['classes']
            directory['subjects'] = [s for s in directory['subjects'] if s['id'] in allowed_subjects]
            directory['classes'] = [c for c in directory['classes'] if c['id'] in allowed_classes]
            directory['departments'] = [
                d for d in directory['departments'] if d['id'] in scope['departments']
            ] or directory['departments']
        elif actor['role'] == 'principal' and actor.get('department'):
            own_dept = _canonical_department_id(actor['department']).lower()
            directory['departments'] = [
                d for d in directory['departments']
                if own_dept in d['id'].lower() or own_dept in d['name'].lower()
            ] or directory['departments']
        assignments = []
        if actor['role'] == 'teacher':
            assignments = [
                {'subject_id': s, 'class_id': c}
                for s, c in sorted(_teacher_assignments(conn, actor['id'])['pairs'])
            ]
        return jsonify({
            'success': True,
            'actor': actor,
            'exam_types': [{'id': k, 'label': v} for k, v in EXAM_TYPES.items()],
            'assignments': assignments,
            **directory,
        })
    finally:
        conn.close()

@exam_bp.route('/api/exams/simple', methods=['GET'])
def list_simple_exams():
    init_exam_schema()
    actor = _get_current_actor(request)
    conn = _conn()
    try:
        rows, error = _simple_query(conn, actor, request.args)
        if error:
            return error
        conflict_ids = set()
        data = []
        for row in rows:
            exam = _simplified_exam(row)
            conflict = _simple_conflict(
                conn, row['id'], row['exam_date'], row['start_time'], row['end_time'],
                exam['class_ids'], row['subject_id'], exam['exam_type'],
                room_name=row['room_name'], teacher_id=row['teacher_id'])
            exam['conflict'] = bool(conflict)
            exam['conflict_message'] = conflict or ''
            if conflict:
                conflict_ids.add(row['id'])
            data.append(exam)

        counts = {}
        for exam in data:
            counts[exam['status']] = counts.get(exam['status'], 0) + 1
        stats = {
            'total': len(data),
            'draft': counts.get('draft', 0),
            'pending_review': sum(1 for e in data if e['status'] == 'submitted' or e['academic_status'] == 'pending'),
            'changes_requested': counts.get('needs_correction', 0),
            'approved': counts.get('approved', 0),
            'published': counts.get('published', 0),
            'rejected': counts.get('rejected', 0),
            'cancelled': counts.get('cancelled', 0),
            'conflicts': len(conflict_ids),
        }
        return jsonify({
            'success': True,
            'data': data,
            'stats': stats,
            'actor': actor,
            'months': sorted({e['exam_date'][:7] for e in data if e['exam_date']}),
            'exam_types': [{'id': k, 'label': v} for k, v in EXAM_TYPES.items()],
        })
    finally:
        conn.close()

@exam_bp.route('/api/exams/simple', methods=['POST'])
def create_simple_exam():
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ('teacher', 'principal', 'superadmin'):
        return jsonify({'success': False, 'error': 'Only teachers and principals may create examination schedules.'}), 403
    data = request.get_json(silent=True) or {}
    conn = _conn()
    try:
        payload, error = _validate_simple_payload(conn, data, actor)
        if error:
            return error
        conflict = _simple_conflict(
            conn, None, payload['exam_date'], payload['start_time'], payload['end_time'],
            payload['class_ids'], payload['subject_id'], payload['exam_type'],
            room_name=payload.get('room_name', ''), teacher_id=actor.get('id', ''))
        if conflict:
            return jsonify({'success': False, 'error': conflict, 'code': 'CONFLICT'}), 409

        submit_now = bool(data.get('submit_for_review'))
        status = 'submitted' if submit_now else 'draft'
        academic = 'pending' if submit_now else 'draft'
        exam_id = 'EXM-{0}-{1}-{2}'.format(
            datetime.now().year,
            re.sub(r'[^A-Z0-9]', '', payload['department_id'].upper())[:4] or 'GEN',
            uuid.uuid4().hex[:6].upper(),
        )
        now_ts = _now()
        raw_atts = data.get('attachments')
        atts_json = json.dumps(raw_atts if isinstance(raw_atts, list) else [])
        conn.execute("""
            INSERT INTO exams (
                id, title, exam_type, academic_year_id, term, campus_id, campus_name,
                department_id, department_name, subject_id, subject_name,
                teacher_id, teacher_name, class_ids, class_names,
                exam_date, start_time, end_time, duration_mins,
                room_id, room_name, seating_capacity, instructions,
                max_marks, passing_marks, weight_pct, syllabus,
                prep_resources_json, attachments_json,
                status, academic_status, operational_status, result_status,
                correction_notes, internal_notes,
                created_by, updated_by, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            exam_id, payload['title'], payload['exam_type'], 'ay-2025-26', 'Semester 2',
            payload['campus_id'], payload['campus_name'],
            payload['department_id'], payload['department_name'],
            payload['subject_id'], payload['subject_name'],
            actor['id'], actor['name'], json.dumps(payload['class_ids']), json.dumps(payload['class_names']),
            payload['exam_date'], payload['start_time'], payload['end_time'], 0,
            '', payload.get('room_name', ''), 0, payload.get('instructions', ''), 0, 0, 0, '', '[]', atts_json,
            status, academic, 'pending', 'not_started', '', '',
            actor['id'], actor['id'], now_ts, now_ts,
        ))
        _log_audit(exam_id, actor, 'create', '', status, 'Examination schedule created.')
        if submit_now:
            _log_audit(exam_id, actor, 'submit', 'draft', 'submitted', 'Submitted to Principal for review.')
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        return jsonify({'success': True, 'data': _simplified_exam(row)}), 201
    finally:
        conn.close()

@exam_bp.route('/api/exams/simple/<exam_id>', methods=['PUT'])
def update_simple_exam(exam_id):
    init_exam_schema()
    actor = _get_current_actor(request)
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        current = dict(row)
        teacher_published_schedule_edit = actor['role'] == 'teacher' and current['status'] == 'published'
        if actor['role'] == 'teacher':
            if current['teacher_id'] != actor['id']:
                return jsonify({'success': False, 'error': 'You can only edit schedules you created.'}), 403
            if teacher_published_schedule_edit:
                if current.get('exam_date') and current['exam_date'] < datetime.now().strftime('%Y-%m-%d'):
                    return jsonify({'success': False, 'error': 'A published examination that is already in the past cannot be rescheduled.'}), 409
                if _has_exam_academic_activity(conn, current):
                    return jsonify({'success': False, 'error': 'This published examination is locked because academic results or attendance have started.'}), 409
        elif actor['role'] not in ('principal', 'superadmin', 'admin'):
            return jsonify({'success': False, 'error': 'Permission denied.'}), 403

        body_json = request.get_json(silent=True) or {}
        payload, error = _validate_simple_payload(conn, body_json, actor, existing=current)
        if error:
            return error
        if teacher_published_schedule_edit:
            unchanged_fields = {
                'title': str(current.get('title') or ''),
                'subject_id': str(current.get('subject_id') or ''),
                'department_id': _canonical_department_id(current.get('department_id') or ''),
                'exam_type': _canonical_exam_type(current.get('exam_type')),
                'campus_id': str(current.get('campus_id') or ''),
                'class_ids': sorted(str(value) for value in _json_list(current.get('class_ids'))),
            }
            proposed_fields = {
                'title': payload['title'],
                'subject_id': payload['subject_id'],
                'department_id': payload['department_id'],
                'exam_type': payload['exam_type'],
                'campus_id': payload['campus_id'],
                'class_ids': sorted(str(value) for value in payload['class_ids']),
            }
            if proposed_fields != unchanged_fields:
                return jsonify({
                    'success': False,
                    'error': 'After publication, Teachers may correct the date, time, room, or instructions only. Assessment identity and assigned classes require Principal review.'
                }), 409
        conflict = _simple_conflict(
            conn, exam_id, payload['exam_date'], payload['start_time'], payload['end_time'],
            payload['class_ids'], payload['subject_id'], payload['exam_type'],
            room_name=payload.get('room_name', ''), teacher_id=current.get('teacher_id', ''))
        if conflict:
            return jsonify({'success': False, 'error': conflict, 'code': 'CONFLICT'}), 409

        was_published = current['status'] == 'published'
        new_status = current['status']
        new_academic = current['academic_status']
        submit_now = bool(body_json.get('submit_for_review'))
        if submit_now and current['status'] in ('draft', 'needs_correction', 'rejected'):
            new_status, new_academic = 'submitted', 'pending'
        elif (not teacher_published_schedule_edit and actor['role'] == 'teacher'
              and current['academic_status'] == 'approved'):
            new_status, new_academic = 'submitted', 'pending'
        now_ts = _now()
        conn.execute("""
            UPDATE exams SET
                title=?, exam_type=?, campus_id=?, campus_name=?,
                department_id=?, department_name=?, subject_id=?, subject_name=?,
                class_ids=?, class_names=?, exam_date=?, start_time=?, end_time=?,
                room_name=?, instructions=?, status=?, academic_status=?, updated_by=?, updated_at=?
            WHERE id=?
        """, (
            payload['title'], payload['exam_type'], payload['campus_id'], payload['campus_name'],
            payload['department_id'], payload['department_name'], payload['subject_id'], payload['subject_name'],
            json.dumps(payload['class_ids']), json.dumps(payload['class_names']),
            payload['exam_date'], payload['start_time'], payload['end_time'],
            payload.get('room_name', ''), payload.get('instructions', ''),
            new_status, new_academic, actor['id'], now_ts, exam_id,
        ))
        undo_available = False
        if (teacher_published_schedule_edit or
                (not was_published and current['status'] in ('draft', 'needs_correction', 'rejected', 'submitted'))):
            EXAM_UNDO_LEDGER[exam_id] = {
                'kind': 'update',
                'previous': current,
                'expectedUpdatedAt': now_ts,
                'createdAt': time.time(),
                'actorId': actor.get('id'),
            }
            undo_available = True
        published_changed_fields = []
        if teacher_published_schedule_edit:
            published_changed_fields = [
                field for field in ('exam_date', 'start_time', 'end_time', 'room_name', 'instructions')
                if str(current.get(field) or '') != str(payload.get(field) or '')
            ]
        _log_audit(
            exam_id, actor, 'update', current['status'], new_status,
            'Published schedule correction saved; examination identity, student roster, and result records were preserved.'
            if teacher_published_schedule_edit else 'Examination schedule corrected.',
            {'changed_fields': published_changed_fields} if teacher_published_schedule_edit else None,
        )
        if submit_now and current['status'] != new_status:
            _log_audit(exam_id, actor, 'submit', current['status'], 'submitted', 'Submitted to Principal for review.')
        if was_published:
            _log_audit(exam_id, actor, 'calendar_data_changed', 'published', 'published',
                       'The Student calendar reads this stored schedule on its next successful load; no push or email delivery is implemented here.')
        updated = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        return jsonify({'success': True, 'data': _simplified_exam(updated), 'undoAvailable': undo_available})
    finally:
        conn.close()

@exam_bp.route('/api/exams/simple/<exam_id>/submit', methods=['POST'])
def submit_simple_exam(exam_id):
    init_exam_schema()
    actor = _get_current_actor(request)
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        current = dict(row)
        if actor['role'] == 'teacher' and current['teacher_id'] != actor['id']:
            return jsonify({'success': False, 'error': 'You can only submit schedules you created.'}), 403
        if actor['role'] not in ('teacher', 'principal', 'superadmin'):
            return jsonify({'success': False, 'error': 'Permission denied.'}), 403
        if current['status'] not in ('draft', 'needs_correction'):
            return jsonify({'success': False, 'error': 'This schedule cannot be submitted in its current state.'}), 400
        now_ts = _now()
        conn.execute("UPDATE exams SET status='submitted', academic_status='pending', updated_by=?, updated_at=? WHERE id=?",
                     (actor['id'], now_ts, exam_id))
        _log_audit(exam_id, actor, 'submit', current['status'], 'submitted', 'Submitted to Principal for review.')
        return jsonify({'success': True, 'message': 'Submitted for Principal review.'})
    finally:
        conn.close()

@exam_bp.route('/api/exams/simple/<exam_id>/cancel', methods=['POST'])
def cancel_simple_exam(exam_id):
    init_exam_schema()
    actor = _get_current_actor(request)
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        current = dict(row)
        if actor['role'] == 'teacher':
            if current['teacher_id'] != actor['id']:
                return jsonify({'success': False, 'error': 'You can only cancel schedules you created.'}), 403
        elif actor['role'] not in ('principal', 'superadmin', 'admin'):
            return jsonify({'success': False, 'error': 'Permission denied.'}), 403
        if current['status'] == 'cancelled':
            return jsonify({'success': False, 'error': 'This schedule is already cancelled.'}), 400
        if current['status'] == 'published' and current.get('exam_date') and current['exam_date'] < datetime.now().strftime('%Y-%m-%d'):
            return jsonify({'success': False, 'error': 'A published examination that is already in the past cannot be cancelled from this workflow.'}), 409
        if _has_exam_academic_activity(conn, current):
            return jsonify({'success': False, 'error': 'This examination cannot be cancelled because attendance or results have started. Contact the Principal to preserve the academic record.'}), 409
        now_ts = _now()
        conn.execute("UPDATE exams SET status='cancelled', academic_status='cancelled', updated_by=?, updated_at=? WHERE id=?",
                     (actor['id'], now_ts, exam_id))
        # Register the server-validated Undo opportunity for cancellations.
        EXAM_UNDO_LEDGER[exam_id] = {
            'kind': 'cancel',
            'previous': {'status': current['status'], 'academic_status': current['academic_status']},
            'createdAt': time.time(),
            'actorId': actor.get('id'),
        }
        _log_audit(exam_id, actor, 'cancel', current['status'], 'cancelled', 'Examination schedule cancelled.')
        if current['status'] == 'published':
            _log_audit(exam_id, actor, 'calendar_data_changed', 'published', 'cancelled',
                       'The cancelled schedule is excluded from the Student calendar on its next successful load; no push or email delivery is implemented here.')
        return jsonify({'success': True, 'message': 'Examination schedule cancelled.'})
    finally:
        conn.close()


# ── Undo window ledger for examination schedule operations (Telegram-style Undo) ──
# Maps exam id -> {'kind': 'delete'|'cancel', 'row': <full exam row dict>,
#                  'createdAt': epoch, 'actorId': user id}.
# In-memory by design (12s window, same as transcript undo): a server restart
# simply lapses the undo opportunity; durable operations were already applied.
EXAM_UNDO_WINDOW_SECONDS = 12
EXAM_UNDO_LEDGER = {}


@exam_bp.route('/api/exams/simple/<exam_id>/undo-delete', methods=['POST'])
def undo_exam_delete(exam_id):
    """Server-validated Undo of a reversible examination archive."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ('teacher', 'principal', 'superadmin', 'admin'):
        return jsonify({'success': False, 'error': 'Permission denied.'}), 403
    entry = EXAM_UNDO_LEDGER.get(exam_id)
    if not entry or entry.get('kind') != 'delete' or time.time() - entry.get('createdAt', 0) > EXAM_UNDO_WINDOW_SECONDS:
        EXAM_UNDO_LEDGER.pop(exam_id, None)
        return jsonify({'success': False, 'error': 'The Undo window has expired.'}), 409
    if actor['role'] == 'teacher' and entry.get('actorId') and entry.get('actorId') != actor['id']:
        return jsonify({'success': False, 'error': 'Only the archiving teacher can undo this archive.'}), 403
    conn = _conn()
    try:
        current = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not current or current['status'] != 'deleted':
            return jsonify({'success': False, 'error': 'This examination is no longer in the archived state.'}), 409
        previous = dict(entry.get('row') or {})
        prior_status = previous.get('status') or 'draft'
        now_ts = _now()
        conn.execute("UPDATE exams SET status=?, updated_by=?, updated_at=? WHERE id=?",
                     (prior_status, actor['id'], now_ts, exam_id))
        _log_audit(exam_id, actor, 'undo_archive', 'deleted', prior_status,
                   'Examination archive reversed; academic records remained attached throughout.')
        restored = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        EXAM_UNDO_LEDGER.pop(exam_id, None)
        return jsonify({'success': True, 'data': _simplified_exam(restored),
                        'message': 'Examination restored. Academic records were preserved.'})
    finally:
        conn.close()


@exam_bp.route('/api/exams/simple/<exam_id>/undo-cancel', methods=['POST'])
def undo_exam_cancel(exam_id):
    """Server-validated Undo of a schedule cancellation (within window)."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ('teacher', 'principal', 'superadmin', 'admin'):
        return jsonify({'success': False, 'error': 'Permission denied.'}), 403
    entry = EXAM_UNDO_LEDGER.get(exam_id)
    if not entry or entry.get('kind') != 'cancel' or time.time() - entry.get('createdAt', 0) > EXAM_UNDO_WINDOW_SECONDS:
        EXAM_UNDO_LEDGER.pop(exam_id, None)
        return jsonify({'success': False, 'error': 'The Undo window has expired.'}), 409
    if actor['role'] == 'teacher' and entry.get('actorId') and entry.get('actorId') != actor['id']:
        return jsonify({'success': False, 'error': 'Only the cancelling teacher can undo this cancellation.'}), 403
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        current = dict(row)
        if current.get('status') != 'cancelled':
            return jsonify({'success': False, 'error': 'This examination is no longer cancelled.'}), 409
        if _has_exam_academic_activity(conn, current):
            return jsonify({'success': False, 'error': 'Cannot restore this schedule because attendance or results have started.'}), 409
        prev = entry.get('previous') or {}
        conflict = _simple_conflict(
            conn, exam_id, current.get('exam_date'), current.get('start_time'), current.get('end_time'),
            _json_list(current.get('class_ids')), current.get('subject_id'),
            _canonical_exam_type(current.get('exam_type')), room_name=current.get('room_name') or '',
            teacher_id=current.get('teacher_id') or '')
        if conflict:
            return jsonify({'success': False, 'error': 'Cannot undo cancellation: ' + conflict, 'code': 'CONFLICT'}), 409
        conn.execute("UPDATE exams SET status=?, academic_status=?, updated_by=?, updated_at=? WHERE id=?",
                     (prev.get('status') or 'draft', prev.get('academic_status') or 'draft',
                      actor['id'], _now(), exam_id))
        _log_audit(exam_id, actor, 'undo_cancel', 'cancelled', prev.get('status') or 'draft',
                   'Cancellation reversed via Undo notification.')
        restored = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        EXAM_UNDO_LEDGER.pop(exam_id, None)
        return jsonify({'success': True, 'data': _simplified_exam(restored),
                        'message': 'Cancellation undone. The schedule is back to its previous state.'})
    finally:
        conn.close()


@exam_bp.route('/api/exams/simple/<exam_id>/undo-update', methods=['POST'])
def undo_exam_update(exam_id):
    """Server-validated Undo of an examination update (within window, if unmodified since)."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ('teacher', 'principal', 'superadmin', 'admin'):
        return jsonify({'success': False, 'error': 'Permission denied.'}), 403
    entry = EXAM_UNDO_LEDGER.get(exam_id)
    if not entry or entry.get('kind') != 'update' or time.time() - entry.get('createdAt', 0) > EXAM_UNDO_WINDOW_SECONDS:
        EXAM_UNDO_LEDGER.pop(exam_id, None)
        return jsonify({'success': False, 'error': 'The Undo window has expired.'}), 409
    if actor['role'] == 'teacher' and entry.get('actorId') and entry.get('actorId') != actor['id']:
        return jsonify({'success': False, 'error': 'Only the editing teacher can undo this update.'}), 403
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        current = dict(row)
        if current.get('updated_at') != entry.get('expectedUpdatedAt'):
            EXAM_UNDO_LEDGER.pop(exam_id, None)
            return jsonify({'success': False, 'error': 'Cannot undo because another change was already recorded.'}), 409
        prev = entry.get('previous') or {}
        # Revalidate the original slot before restoring so Undo never creates a double-booking.
        undo_conflict = _simple_conflict(
            conn,
            exam_id,
            prev.get('exam_date'),
            prev.get('start_time'),
            prev.get('end_time'),
            _json_list(prev.get('class_ids')),
            prev.get('subject_id'),
            _canonical_exam_type(prev.get('exam_type')),
            room_name=prev.get('room_name') or '',
            teacher_id=prev.get('teacher_id') or '',
        )
        if undo_conflict:
            return jsonify({'success': False, 'error': 'Cannot restore original date: ' + undo_conflict, 'code': 'CONFLICT'}), 409
        now_ts = _now()
        conn.execute("""
            UPDATE exams SET
                title=?, exam_type=?, campus_id=?, campus_name=?,
                department_id=?, department_name=?, subject_id=?, subject_name=?,
                class_ids=?, class_names=?, exam_date=?, start_time=?, end_time=?,
                room_name=?, instructions=?, status=?, academic_status=?, updated_by=?, updated_at=?
            WHERE id=?
        """, (
            prev.get('title'), prev.get('exam_type'), prev.get('campus_id'), prev.get('campus_name'),
            prev.get('department_id'), prev.get('department_name'), prev.get('subject_id'), prev.get('subject_name'),
            prev.get('class_ids'), prev.get('class_names'), prev.get('exam_date'), prev.get('start_time'), prev.get('end_time'),
            prev.get('room_name') or '', prev.get('instructions') or '',
            prev.get('status') or 'draft', prev.get('academic_status') or 'draft',
            actor['id'], now_ts, exam_id,
        ))
        _log_audit(exam_id, actor, 'undo_update', current.get('status'), prev.get('status') or 'draft',
                   'Update reversed via Undo notification.')
        restored = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        EXAM_UNDO_LEDGER.pop(exam_id, None)
        return jsonify({'success': True, 'data': _simplified_exam(restored),
                        'message': 'Changes undone. Previous examination details restored.'})
    finally:
        conn.close()


@exam_bp.route('/api/exams/simple/<exam_id>/attachments', methods=['POST'])
def upload_simple_exam_attachment(exam_id):
    """Upload a supporting PDF/image attachment to an editable examination."""
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ('teacher', 'principal', 'superadmin', 'admin'):
        return jsonify({'success': False, 'error': 'Permission denied.'}), 403
    f = request.files.get('file')
    if not f or not f.filename:
        return jsonify({'success': False, 'error': 'Please choose a PDF or image file.'}), 400
    orig_name = os.path.basename(f.filename.replace('\\', '/'))
    ext = orig_name.rsplit('.', 1)[-1].lower() if '.' in orig_name else ''
    if ext not in ('pdf', 'png', 'jpg', 'jpeg', 'webp'):
        return jsonify({'success': False, 'error': f'Unsupported attachment format .{ext}. Only PDF and images are allowed.'}), 400
    raw_bytes = f.read()
    if not raw_bytes or len(raw_bytes) > 10 * 1024 * 1024:
        return jsonify({'success': False, 'error': 'Attachment must be between 1 byte and 10 MB.'}), 400
    if ext == 'pdf' and not raw_bytes.lstrip().startswith(b'%PDF-'):
        return jsonify({'success': False, 'error': 'Invalid PDF file signature.'}), 400
    if ext == 'png' and not raw_bytes.startswith(b'\x89PNG\r\n\x1a\n'):
        return jsonify({'success': False, 'error': 'Invalid PNG file signature.'}), 400
    if ext in ('jpg', 'jpeg') and not raw_bytes.startswith(b'\xff\xd8\xff'):
        return jsonify({'success': False, 'error': 'Invalid JPEG file signature.'}), 400

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        current = dict(row)
        if actor['role'] == 'teacher':
            if current['teacher_id'] != actor['id']:
                return jsonify({'success': False, 'error': 'You can only attach files to schedules you created.'}), 403
            if current['status'] not in ('draft', 'needs_correction', 'rejected'):
                return jsonify({'success': False, 'error': 'Attachments can only be changed before approval and publication.'}), 409
        if current['status'] in ('published', 'completed', 'results_processing', 'results_published') or _has_exam_academic_activity(conn, current):
            return jsonify({'success': False, 'error': 'Attachments on published or academically active examinations are locked to preserve the student-facing record.'}), 409
        upload_dir = ROOT / 'assets' / 'uploads' / 'exams'
        upload_dir.mkdir(parents=True, exist_ok=True)
        clean_name = re.sub(r'[^a-zA-Z0-9_.\-]', '_', orig_name)
        stored_name = f"{exam_id}_{uuid.uuid4().hex[:6]}_{clean_name}"
        (upload_dir / stored_name).write_bytes(raw_bytes)

        atts = _json_list(current.get('attachments_json'))
        size_str = f"{len(raw_bytes)/1024:.1f} KB" if len(raw_bytes) < 1024*1024 else f"{len(raw_bytes)/(1024*1024):.2f} MB"
        atts.append({'name': stored_name, 'label': orig_name, 'size': size_str})
        conn.execute("UPDATE exams SET attachments_json=?, updated_by=?, updated_at=? WHERE id=?",
                     (json.dumps(atts), actor['id'], _now(), exam_id))
        updated = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        return jsonify({'success': True, 'data': _simplified_exam(updated)})
    finally:
        conn.close()


@exam_bp.route('/api/exams/simple/<exam_id>/attachments/<path:filename>', methods=['DELETE'])
def delete_simple_exam_attachment(exam_id, filename):
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ('teacher', 'principal', 'superadmin', 'admin'):
        return jsonify({'success': False, 'error': 'Permission denied.'}), 403
    safe_name = os.path.basename(str(filename or '').strip())
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        current = dict(row)
        if actor['role'] == 'teacher' and (current['teacher_id'] != actor['id'] or current['status'] not in ('draft', 'needs_correction', 'rejected')):
            return jsonify({'success': False, 'error': 'Permission denied for this examination.'}), 403
        if current['status'] in ('published', 'completed', 'results_processing', 'results_published') or _has_exam_academic_activity(conn, current):
            return jsonify({'success': False, 'error': 'Attachments on published or academically active examinations are locked.'}), 409
        atts = _json_list(current.get('attachments_json'))
        matched = [a for a in atts if isinstance(a, dict) and os.path.basename(str(a.get('name') or '')) == safe_name]
        if not matched:
            return jsonify({'success': False, 'error': 'Attachment not found on this examination.'}), 404
        atts = [a for a in atts if not (isinstance(a, dict) and os.path.basename(str(a.get('name') or '')) == safe_name)]
        conn.execute("UPDATE exams SET attachments_json=?, updated_by=?, updated_at=? WHERE id=?",
                     (json.dumps(atts), actor['id'], _now(), exam_id))
        fpath = ROOT / 'assets' / 'uploads' / 'exams' / safe_name
        if fpath.is_file():
            try:
                fpath.unlink()
            except Exception:
                pass
        updated = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        return jsonify({'success': True, 'data': _simplified_exam(updated)})
    finally:
        conn.close()

@exam_bp.route('/api/exams/simple/<exam_id>/review', methods=['POST'])
def review_simple_exam(exam_id):
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ACADEMIC_APPROVER_ROLES:
        return jsonify({'success': False, 'error': 'Only the Principal may review examination schedules.'}), 403
    data = request.get_json(silent=True) or {}
    decision = str(data.get('decision') or '').strip().lower()
    if decision == 'request-changes':
        decision = 'request_correction'
    reason = str(data.get('reason') or '').strip()
    if decision not in ('approve', 'reject', 'request_correction'):
        return jsonify({'success': False, 'error': 'Invalid review decision.'}), 400
    if decision in ('reject', 'request_correction') and not reason:
        return jsonify({'success': False, 'error': 'A reason is required for rejection or requested changes.'}), 400

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        current = dict(row)
        if current['status'] != 'submitted':
            return jsonify({'success': False, 'error': 'Only schedules pending review can be reviewed.'}), 400
        now_ts = _now()
        mapping = {
            'approve': ('approved', 'approved'),
            'reject': ('rejected', 'rejected'),
            'request_correction': ('needs_correction', 'needs_correction'),
        }
        status, academic = mapping[decision]
        approved_by = actor['id'] if decision == 'approve' else ''
        approved_at = now_ts if decision == 'approve' else ''
        notes = reason or ''
        conn.execute("""
            UPDATE exams SET status=?, academic_status=?, approved_by=?, approved_at=?,
                correction_notes=?, updated_by=?, updated_at=? WHERE id=?
        """, (status, academic, approved_by, approved_at, notes, actor['id'], now_ts, exam_id))
        _log_audit(exam_id, actor, decision, current['academic_status'], academic,
                   notes or 'Principal approved the examination schedule.')
        return jsonify({'success': True, 'status': status, 'message': 'Review decision recorded.'})
    finally:
        conn.close()

@exam_bp.route('/api/exams/simple/<exam_id>/publish', methods=['POST'])
def publish_simple_exam(exam_id):
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ACADEMIC_APPROVER_ROLES:
        return jsonify({'success': False, 'error': 'Only the Principal may publish examination schedules.'}), 403
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        current = dict(row)
        if current['academic_status'] != 'approved':
            return jsonify({'success': False, 'error': 'Principal approval is required before publication.'}), 400
        if current['status'] == 'published':
            return jsonify({'success': False, 'error': 'This schedule is already published.'}), 400
        conflict = _simple_conflict(
            conn, exam_id, current['exam_date'], current['start_time'], current['end_time'],
            _json_list(current['class_ids']), current['subject_id'], _canonical_exam_type(current['exam_type']))
        if conflict:
            return jsonify({'success': False, 'error': conflict, 'code': 'CONFLICT'}), 409
        now_ts = _now()
        conn.execute("""
            UPDATE exams SET status='published', operational_status='confirmed',
                published_by=?, published_at=?, updated_by=?, updated_at=? WHERE id=?
        """, (actor['id'], now_ts, actor['id'], now_ts, exam_id))
        _log_audit(exam_id, actor, 'publish', current['status'], 'published', 'Schedule published to student calendars.')
        _log_audit(exam_id, actor, 'calendar_data_changed', current['status'], 'published',
                   'The published record is available in the Student calendar on its next successful load; no push or email delivery is implemented here.')
        return jsonify({'success': True, 'message': 'Examination schedule published.'})
    finally:
        conn.close()

@exam_bp.route('/api/exams/simple/<exam_id>/unpublish', methods=['POST'])
def unpublish_simple_exam(exam_id):
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in ACADEMIC_APPROVER_ROLES:
        return jsonify({'success': False, 'error': 'Only the Principal may unpublish a schedule.'}), 403
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
        if not row:
            return jsonify({'success': False, 'error': 'Examination not found.'}), 404
        current = dict(row)
        if current['status'] != 'published':
            return jsonify({'success': False, 'error': 'This schedule is not published.'}), 400
        now_ts = _now()
        conn.execute("""UPDATE exams SET status='approved', updated_by=?, updated_at=? WHERE id=?""",
                     (actor['id'], now_ts, exam_id))
        _log_audit(exam_id, actor, 'unpublish', 'published', 'approved', 'Schedule withdrawn from student calendars.')
        _log_audit(exam_id, actor, 'calendar_data_changed', 'published', 'approved',
                   'The withdrawn record is omitted from the Student calendar on its next successful load; no push or email delivery is implemented here.')
        return jsonify({'success': True, 'message': 'Schedule withdrawn from student calendars.'})
    finally:
        conn.close()

@exam_bp.route('/api/exams/activity', methods=['GET'])
def get_exam_activity():
    init_exam_schema()
    actor = _get_current_actor(request)
    if actor['role'] not in STAFF_ROLES:
        return jsonify({'success': False, 'error': 'Permission denied.'}), 403
    exam_id = str(request.args.get('exam_id') or '').strip()
    action = str(request.args.get('action') or '').strip().lower()
    actor_id = str(request.args.get('actor_id') or '').strip()
    try:
        limit = max(1, min(int(request.args.get('limit') or 100), 500))
    except Exception:
        limit = 100
    sql = "SELECT * FROM exam_audit_log WHERE 1=1"
    params = []
    if exam_id:
        sql += " AND exam_id=?"
        params.append(exam_id)
    if action and action != 'all':
        sql += " AND LOWER(action)=?"
        params.append(action)
    if actor_id and actor_id != 'all':
        sql += " AND actor_id=?"
        params.append(actor_id)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    conn = _conn()
    try:
        rows = conn.execute(sql, params).fetchall()
        return jsonify({'success': True, 'data': [dict(r) for r in rows]})
    finally:
        conn.close()

@exam_bp.route('/api/exams/locations', methods=['GET'])
def get_exam_locations():
    """Retrieve available examination halls and classrooms."""
    init_exam_schema()
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM exam_locations WHERE is_active = 1 ORDER BY campus_name ASC, name ASC").fetchall()
        return jsonify({'success': True, 'data': [dict(r) for r in rows]})
    finally:
        conn.close()

@exam_bp.route('/api/exams/conflict-check', methods=['POST'])
def check_exam_conflicts():
    """Check if proposed exam date, time, room, or class conflicts with existing scheduled sessions."""
    init_exam_schema()
    data = request.get_json(silent=True) or {}
    exam_id = data.get('exam_id')
    exam_date = data.get('exam_date')
    start_time = data.get('start_time')
    end_time = data.get('end_time')
    room_id = data.get('room_id')
    class_ids = data.get('class_ids') or []

    conflict = _check_schedule_conflict(exam_id, exam_date, start_time, end_time, room_id, class_ids)
    return jsonify({
        'success': True,
        'has_conflict': bool(conflict),
        'conflict_message': conflict or "No scheduling conflicts detected."
    })

# ── HELPER FUNCTIONS ────────────────────────────────────────────────────────

def _check_schedule_conflict(exam_id, exam_date, start_time, end_time, room_id, class_ids):
    if not (exam_date and start_time and end_time and room_id):
        return None

    conn = _conn()
    try:
        sql = """
            SELECT id, title, room_id, room_name, class_ids, start_time, end_time
            FROM exams
            WHERE exam_date = ? AND status NOT IN ('cancelled', 'archived')
        """
        args = [exam_date]
        if exam_id:
            sql += " AND id != ?"
            args.append(exam_id)

        rows = conn.execute(sql, args).fetchall()
        for r in rows:
            # Overlap in time: (StartA < EndB) and (EndA > StartB)
            if (start_time < r['end_time']) and (end_time > r['start_time']):
                # 1. Room conflict
                if r['room_id'] == room_id:
                    return f"Room conflict: '{r['room_name']}' is already reserved for '{r['title']}' ({r['start_time']}–{r['end_time']})."

                # 2. Class conflict
                r_classes = json.loads(r['class_ids'] or '[]')
                for cid in class_ids:
                    if cid in r_classes:
                        return f"Class conflict: Class '{cid}' is already taking examination '{r['title']}' ({r['start_time']}–{r['end_time']})."
        return None
    finally:
        conn.close()

def _get_student_name_map():
    st_map = {}
    try:
        p = Path(__file__).resolve().parent.parent / "data" / "students_overlay.json"
        if p.exists():
            with open(p, 'r', encoding='utf-8') as f:
                arr = json.load(f)
                for item in arr:
                    if isinstance(item, dict) and 'id' in item and 'name' in item:
                        st_map[item['id']] = item['name']
    except Exception:
        pass
    return st_map

def _populate_exam_roster(conn: sqlite3.Connection, exam_id: str, class_ids: list, max_marks: float):
    """Enroll students belonging to class_ids into exam_student_results."""
    now_ts = _now()
    st_name_map = _get_student_name_map()
    class_name_map = {
        'cls-10a': 'Grade 10A',
        'cls-11b': 'Grade 11B',
        'cls-11c': 'Grade 11C',
        'cls-eng-9c': 'Grade 9C',
        'cls-chn-9a': 'Grade 9A'
    }

    for cid in class_ids:
        c_label = class_name_map.get(cid, cid.upper())
        st_rows = conn.execute("""
            SELECT student_id FROM enrollments WHERE class_id = ?
        """, (cid,)).fetchall()

        if not st_rows and cid == 'cls-10a':
            sample_ids = [
                ("2026-STD-0142", "Nrinphouneta Hok"),
                ("2026-STD-0144", "Vicheka Meas"),
                ("2026-STD-0145", "Virak Heng"),
                ("2026-STD-0148", "Kosal Rith Mony"),
                ("2026-STD-0151", "Sreylin Vuth"),
                ("2026-STD-0155", "Heng Piseth"),
                ("2026-STD-0160", "Emily Jenkins"),
                ("2026-STD-0168", "Linda Chea")
            ]
            for s_id, s_name in sample_ids:
                conn.execute("""
                    INSERT OR IGNORE INTO exam_student_results (
                        id, exam_id, student_id, student_name, class_id, class_name,
                        attendance_status, score, max_marks, is_locked, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 'present', NULL, ?, 0, ?, ?)
                """, (f"res-{exam_id}-{s_id}", exam_id, s_id, s_name, cid, c_label, max_marks, now_ts, now_ts))
        else:
            for sr in st_rows:
                s_id = sr['student_id']
                s_name = st_name_map.get(s_id, f"Student {s_id}")
                conn.execute("""
                    INSERT OR IGNORE INTO exam_student_results (
                        id, exam_id, student_id, student_name, class_id, class_name,
                        attendance_status, score, max_marks, is_locked, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 'present', NULL, ?, 0, ?, ?)
                """, (f"res-{exam_id}-{s_id}", exam_id, s_id, s_name, cid, c_label, max_marks, now_ts, now_ts))

def register_exam_mgmt_routes(app):
    """Mount blueprint on the application."""
    init_exam_schema()
    app.register_blueprint(exam_bp)
