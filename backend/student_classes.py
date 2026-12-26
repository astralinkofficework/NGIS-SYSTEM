"""Authoritative presentation of student classes, separate from academic context.

Enrollment order and legacy student.class are deliberately never Main Class
assignments. Only an explicit, audited administrator decision establishes one.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from flask import g, has_request_context, jsonify, request

MISSING = 'Main class not assigned'


class StudentClasses:
    def __init__(self, store, db, user, teacher_can_class, parent_can_view):
        self.store, self.db, self.user = store, db, user
        self.teacher_can_class, self.parent_can_view = teacher_can_class, parent_can_view
        # Schema addition only; never backfill a decision from legacy class data.
        with store._LOCK:
            conn = store._conn()
            try:
                exists = conn.execute("SELECT 1 FROM sqlite_master WHERE name='student_main_classes'").fetchone()
                if not exists:
                    backup = store.DB_PATH.parent / ('pre-main-class-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.sqlite3')
                    dest = sqlite3.connect(str(backup))
                    try:
                        conn.backup(dest)
                    finally:
                        dest.close()
                conn.execute('''CREATE TABLE IF NOT EXISTS student_main_classes (
                    student_id TEXT NOT NULL, academic_year_id TEXT NOT NULL,
                    class_id TEXT, version INTEGER NOT NULL DEFAULT 1,
                    updated_by TEXT NOT NULL, updated_at TEXT NOT NULL,
                    PRIMARY KEY(student_id, academic_year_id),
                    FOREIGN KEY(student_id, academic_year_id, class_id)
                      REFERENCES enrollments(student_id, academic_year_id, class_id)
                      ON DELETE CASCADE)''')
                # Preserve the revision ledger when an enrollment is removed.
                # Otherwise an old browser could mistake a reset revision for its
                # original unassigned state and overwrite a later decision.
                conn.execute('''CREATE TRIGGER IF NOT EXISTS clear_removed_main_class
                    BEFORE DELETE ON enrollments BEGIN
                    UPDATE student_main_classes SET class_id=NULL, version=version+1,
                      updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now')
                    WHERE student_id=OLD.student_id AND academic_year_id=OLD.academic_year_id
                      AND class_id=OLD.class_id;
                    END''')
            finally:
                conn.close()

    def student(self, sid):
        if has_request_context():
            if not hasattr(g, '_main_class_students'):
                g._main_class_students = {str(s['id']): s for s in self.db().get('students', [])}
            return g._main_class_students.get(str(sid))
        return next((s for s in self.db().get('students', []) if str(s.get('id')) == str(sid)), None)

    def year(self):
        if has_request_context() and hasattr(g, '_main_class_year'):
            return g._main_class_year
        years = self.store.query('SELECT id FROM academic_years WHERE is_current=1')
        # Ambiguous configuration must not silently pick one year.
        year = years[0]['id'] if len(years) == 1 else None
        if has_request_context():
            g._main_class_year = year
        return year

    def enrollments(self, sid, academic_year=None):
        year = self.year()
        if academic_year and str(academic_year).lower() != 'all':
            key = self.store.academic_year_key(academic_year)
            matches = [row for row in self.store.query('SELECT id, name FROM academic_years')
                       if str(academic_year) == row['id'] or key and self.store.academic_year_key(row['name']) == key]
            year = matches[0]['id'] if len(matches) == 1 else None
        if not year:
            return []
        if has_request_context():
            if not hasattr(g, '_main_class_enrollments'):
                g._main_class_enrollments = {}
            if year not in g._main_class_enrollments:
                by_student = {}
                for row in self.store.query("SELECT * FROM enrollments WHERE academic_year_id=? AND lower(status)='active'", (year,)):
                    by_student.setdefault(row['student_id'], []).append(row)
                g._main_class_enrollments[year] = by_student
            return g._main_class_enrollments[year].get(sid, [])
        return self.store.query("SELECT * FROM enrollments WHERE student_id=? AND academic_year_id=? AND lower(status)='active'", (sid, year))

    def assignment(self, enr):
        db = self.db()
        cls = next((c for c in db.get('classes', []) if c.get('id') == enr['class_id']), {})
        dept_id = enr.get('department_id') or cls.get('department_id') or cls.get('departmentId')
        dept = next((d for d in db.get('departments', []) if d.get('id') == dept_id), {})
        department = dept.get('name') or cls.get('department') or ''
        if not isinstance(department, str):
            department = department.get('name', '')
        name = cls.get('name') or cls.get('class_name') or ''
        # Unknown catalog entries remain internal keys, never visible labels.
        label = ' — '.join(x for x in (department, name) if x) or 'Class details unavailable'
        return {'classId': enr['class_id'], 'departmentId': dept_id or '',
                'department': department, 'className': name, 'grade': enr.get('grade') or cls.get('grade') or '',
                'academicYearId': enr['academic_year_id'], 'label': label}

    @staticmethod
    def role(user):
        return str((user or {}).get('role', '')).lower().replace('_', '').replace(' ', '')

    def in_scope(self, user, student):
        if not user or not student:
            return False
        if self.role(user) == 'superadmin':
            return True
        campus = user.get('campus') or ''
        if campus and campus.lower() not in ('all', 'all campuses'):
            if campus.casefold() != str(student.get('campus') or '').casefold():
                return False
        scope = user.get('department_id') or user.get('department')
        if scope and str(scope).lower() not in ('all', 'all departments'):
            return any(str(scope).casefold() in (str(a['departmentId']).casefold(), str(a['department']).casefold())
                       for a in (self.assignment(e) for e in self.enrollments(student['id'])))
        return True

    def can_read(self, user, student):
        if not user or not student:
            return False
        role, sid = self.role(user), student['id']
        if role in ('admin', 'superadmin', 'principal'):
            return self.in_scope(user, student)
        if role == 'student':
            return str(user.get('person_id') or user.get('id')) == str(sid)
        if role == 'parent':
            return self.parent_can_view(user, sid)
        if role == 'teacher':
            return self.in_scope(user, student) and any(self.teacher_can_class(user, e['class_id']) for e in self.enrollments(sid))
        return False

    def can_change(self, user, student):
        return self.role(user) in ('admin', 'superadmin') and self.can_read(user, student)

    def resolve(self, sid, user=None):
        year = self.year()
        if has_request_context():
            if not hasattr(g, '_main_class_saved'):
                g._main_class_saved = {r['student_id']: r for r in self.store.query('SELECT * FROM student_main_classes WHERE academic_year_id=?', (year,))}
            saved = g._main_class_saved.get(sid)
        else:
            saved = self.store.one('SELECT * FROM student_main_classes WHERE student_id=? AND academic_year_id=?', (sid, year)) if year else None
        assignments = sorted((self.assignment(e) for e in self.enrollments(sid)), key=lambda a: (a['label'].casefold(), a['classId']))
        main = next((a for a in assignments if saved and a['classId'] == saved['class_id']), None)
        others = [a for a in assignments if a != main]
        return {'mainClass': main, 'mainClassLabel': main['label'] if main else MISSING,
                'additionalClasses': others, 'classAssignments': ([main] if main else []) + others,
                'mainClassAcademicYearId': year,
                'mainClassVersion': saved['version'] if saved else 0,
                'canChangeMainClass': self.can_change(user, self.student(sid)) if user else False}

    def set_main(self, sid, class_id, version, actor, reason, academic_year_id=None):
        student = self.student(sid)
        if not self.can_change(actor, student):
            raise PermissionError('Only an administrator in this student’s scope can change the Main Class.')
        if class_id is not None and not isinstance(class_id, str):
            raise ValueError('Choose a class from the enrollment list.')
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 1000:
            raise ValueError('Enter a reason for this class change.')
        year = self.year()
        if not year:
            raise ValueError('Configure one current academic year before assigning a Main Class.')
        if academic_year_id is not None and academic_year_id != year:
            raise RuntimeError('The academic year changed. Reload the student and try again.')
        with self.store._LOCK:
            conn = self.store._conn()
            try:
                conn.execute('BEGIN IMMEDIATE')
                current_years = [r['id'] for r in conn.execute('SELECT id FROM academic_years WHERE is_current=1')]
                if current_years != [year]:
                    raise RuntimeError('The academic year changed. Reload the student and try again.')
                old = conn.execute('SELECT * FROM student_main_classes WHERE student_id=? AND academic_year_id=?', (sid, year)).fetchone()
                current = old['version'] if old else 0
                if type(version) is not int or version != current:
                    raise RuntimeError('The Main Class changed. Reload the student and try again.')
                if class_id and not conn.execute("SELECT 1 FROM enrollments WHERE student_id=? AND class_id=? AND academic_year_id=? AND lower(status)='active'", (sid, class_id, year)).fetchone():
                    raise ValueError('Choose an active enrollment for the current academic year.')
                target = next((c for c in self.db().get('classes', []) if c.get('id') == class_id), None)
                if class_id and not target:
                    raise ValueError('This class is no longer available. Refresh the class list.')
                if class_id and target.get('campus') and self.role(actor) != 'superadmin':
                    campus = str(actor.get('campus') or '')
                    if campus and campus.lower() not in ('all', 'all campuses') and campus.casefold() != str(target['campus']).casefold():
                        raise PermissionError('Choose a class within your assigned campus.')
                scope = actor.get('department_id') or actor.get('department')
                if class_id and scope and str(scope).lower() not in ('all', 'all departments') and self.role(actor) != 'superadmin':
                    a = next(a for a in self.resolve(sid)['classAssignments'] if a['classId'] == class_id)
                    if str(scope).casefold() not in (str(a['departmentId']).casefold(), a['department'].casefold()):
                        raise PermissionError('Choose a class within your assigned department.')
                now = datetime.now(timezone.utc).isoformat()
                conn.execute('''INSERT INTO student_main_classes VALUES (?,?,?,?,?,?)
                    ON CONFLICT(student_id,academic_year_id) DO UPDATE SET
                    class_id=excluded.class_id,version=excluded.version,
                    updated_by=excluded.updated_by,updated_at=excluded.updated_at''',
                    (sid, year, class_id or None, current + 1, str(actor['id']), now))
                # Audit and assignment commit together; no partial success.
                conn.execute('''INSERT INTO audit_events
                    (actor_id,actor_role,action,entity_type,entity_id,reason,details_json,created_at)
                    VALUES (?,?,?,?,?,?,?,?)''', (str(actor['id']), actor['role'],
                    'main_class_changed', 'student', sid, str(reason).strip(),
                    json.dumps({'previousClassId': old['class_id'] if old else None, 'classId': class_id or None, 'academicYearId': year}), now))
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
        if has_request_context():
            g.pop('_main_class_saved', None)
        return self.resolve(sid, actor)


def install(app, store, db, user, teacher_can_class, parent_can_view):
    service = StudentClasses(store, db, user, teacher_can_class, parent_can_view)
    app.extensions['student_classes'] = service

    @app.get('/api/student-classes')
    def student_class_summaries():
        actor = user()
        if not actor:
            return jsonify(error={'code': 'UNAUTHORIZED', 'message': 'Sign in to view student classes.'}), 401
        ids = list(dict.fromkeys(request.args.get('ids', '').split(',')))
        if len(ids) > 100:
            return jsonify(error={'code': 'TOO_MANY_STUDENTS', 'message': 'Request at most 100 student summaries.'}), 400
        result = {}
        for sid in ids:
            key = sid
            if sid == 'self' and service.role(actor) == 'student':
                sid = str(actor.get('person_id') or actor.get('id'))
            student = service.student(sid)
            if student and service.can_read(actor, student):
                result[key] = dict(service.resolve(sid, actor), studentKey=sid)
        response = jsonify(data=result)
        response.headers['Cache-Control'] = 'no-store'
        return response

    @app.route('/api/students/<student_id>/main-class', methods=['GET', 'PUT'])
    def student_main_class(student_id):
        actor = user()
        if not actor:
            return jsonify(error={'code': 'UNAUTHORIZED', 'message': 'Sign in to view student classes.'}), 401
        student = service.student(student_id)
        if not student or not service.can_read(actor, student):
            return jsonify(error={'code': 'FORBIDDEN', 'message': 'This student is outside your access scope.'}), 403
        if request.method == 'PUT':
            payload = request.get_json(silent=True) or {}
            if not isinstance(payload, dict):
                return jsonify(error={'code': 'INVALID_CLASS', 'message': 'Send a class selection and change reason.'}), 400
            try:
                result = service.set_main(student_id, payload.get('classId'), payload.get('version'), actor, payload.get('reason'), payload.get('academicYearId'))
            except PermissionError as exc:
                return jsonify(error={'code': 'FORBIDDEN', 'message': str(exc)}), 403
            except ValueError as exc:
                return jsonify(error={'code': 'INVALID_CLASS', 'message': str(exc)}), 400
            except RuntimeError as exc:
                return jsonify(error={'code': 'CLASS_CHANGED', 'message': str(exc)}), 409
            except sqlite3.Error:
                app.logger.exception('Main Class transaction failed')
                return jsonify(error={'code': 'CLASS_SAVE_FAILED', 'message': 'Main Class could not be saved. Retry the change or contact an administrator.'}), 500
        else:
            result = service.resolve(student_id, actor)
        return jsonify(data=result)

    @app.after_request
    def enrich_student_information(response):
        # Shared read model: enrich actual student identities only. Never rewrite
        # class/class_id, grade, enrollment arrays or other academic relationships.
        if (not response.is_json or response.status_code >= 300
                or not request.path.startswith('/api/')
                or request.path.startswith('/api/sis/')):
            return response
        actor = user()
        if not actor:
            return response
        data = response.get_json(silent=True)
        cache, changed = {}, False

        def visit(obj):
            nonlocal changed
            if isinstance(obj, list):
                for item in obj:
                    visit(item)
            elif isinstance(obj, dict):
                sid = obj.get('person_id') if obj.get('person_type') == 'student' else obj.get('id') if 'name' in obj else None
                student = service.student(sid) if isinstance(sid, (str, int)) else None
                if student and service.can_read(actor, student):
                    if sid not in cache:
                        cache[sid] = service.resolve(sid, actor)
                    obj.update(cache[sid])
                    if obj.get('person_type') == 'student':
                        obj['assignment'] = cache[sid]['mainClassLabel']
                    changed = True
                # Do not recurse into generated metadata.
                for key, val in list(obj.items()):
                    if key not in ('mainClass', 'additionalClasses', 'classAssignments'):
                        visit(val)
        visit(data)
        if changed:
            response.set_data(app.json.dumps(data))
            response.headers['Cache-Control'] = 'no-store'
        if '/main-class' in request.path:
            response.headers['Cache-Control'] = 'no-store'
        return response
    return service
