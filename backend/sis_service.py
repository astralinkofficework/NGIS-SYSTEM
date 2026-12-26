"""Student Information Management service.

All student information reads/writes pass through this class.  Routes in
student_information_api.py are intentionally thin: they authenticate, parse
the request, call a service method, and serialize its result/error.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from sis_store import (
    ACADEMIC_RESULTS, ADMISSION_TYPES, DOCUMENT_VERIFICATION_STATUSES,
    ENROLLMENT_ROW_STATUSES, ENROLLMENT_STATUSES, GENDERS, GRANT_GROUPS,
    IDENTITY_PRIVATE_FIELDS, MAX_DOCUMENT_BYTES, MEDICAL_FIELDS,
    PATCHABLE_PROFILE_FIELDS, PROFILE_FIELDS, PROMOTION_STATUSES,
    SCHOLARSHIP_STATUSES, SENSITIVE_DOCUMENT_TYPES, STAFF_REQUEST_FIELDS,
    STUDENT_REQUEST_FIELDS, STUDENT_SELF_FIELDS, TITLES, DOCUMENT_TYPES,
    DOCUMENT_EXTENSIONS, IMAGE_MIME_BY_EXT, apply_schema, as_bool,
    campus_key, canonical_gender, new_key, norm, norm_name, now_iso,
    parse_json, profile_from_legacy, row_to_dict, split_full_name,
    split_scope_campuses, valid_date, valid_email,
)


class SISError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, details: Any = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details


MEDICAL_EDITABLE_FIELDS = tuple(MEDICAL_FIELDS)

GUARDIAN_FIELDS = (
    'kind', 'full_name', 'khmer_name', 'relationship', 'gender',
    'date_of_birth', 'nationality', 'religion', 'occupation', 'company',
    'position', 'education_level', 'primary_phone', 'secondary_phone', 'email',
    'address', 'telegram_contact', 'linked_account_id',
)
GUARDIAN_BOOL_FIELDS = (
    'is_legal_guardian', 'is_primary_contact', 'authorized_pickup',
    'authorized_notifications',
)
EMERGENCY_FIELDS = (
    'full_name', 'khmer_name', 'relationship', 'gender', 'primary_phone',
    'secondary_phone', 'email', 'address', 'notes',
)
EMERGENCY_BOOL_FIELDS = ('authorized_pickup', 'authorized_notifications')
TRANSPORT_FIELDS = (
    'travel_method', 'service_type', 'bus_route', 'bus_number',
    'pickup_location', 'pickup_address', 'pickup_time', 'dropoff_location',
    'dropoff_address', 'dropoff_time', 'assigned_bus_stop',
    'transport_schedule', 'transportation_status', 'special_instructions',
    'driver_full_name', 'driver_khmer_name', 'driver_gender',
    'driver_date_of_birth', 'driver_primary_phone', 'driver_secondary_phone',
    'driver_address', 'driver_license_number', 'vehicle_registration_number',
    'vehicle_type', 'vehicle_plate_number', 'assigned_bus', 'assigned_route',
    'driver_emergency_contact', 'driver_status',
)
TRANSPORT_BOOL_FIELDS = ('transportation_required',)
ACTIVITY_FIELDS = (
    'category', 'title', 'organization', 'role', 'start_date', 'end_date',
    'description', 'achievement', 'status',
)
ACTIVITY_CATEGORIES = (
    'activity', 'club', 'sport', 'house', 'leadership', 'competition',
    'award', 'community_service', 'extracurricular', 'participation',
    'discipline', 'conduct', 'attendance',
)
ACTIVITY_STATUSES = ('active', 'completed', 'pending', 'inactive', 'recorded', 'resolved')

PROFILE_REQUIRED_ON_CREATE = ('first_name', 'last_name')
_EMAIL_RE = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
_USERNAME_RE = re.compile(r'^[a-z0-9][a-z0-9._@-]{2,39}$')
_PHONE_RE = re.compile(r'^[0-9+()\-.\s]{0,40}$')
_DATE_FIELDS = {
    'date_of_birth', 'passport_issue_date', 'passport_expiry_date',
    'admission_date', 'enrollment_date', 'driver_date_of_birth',
}
_EMAIL_FIELDS = {'student_email', 'personal_email', 'email', 'driver_emergency_contact'}
_PHONE_FIELDS = {
    'primary_phone', 'secondary_phone', 'doctor_phone', 'driver_primary_phone',
    'driver_secondary_phone',
}


class StudentInformationService:
    def __init__(self, academic, db_provider, root_dir: str):
        self.academic = academic
        self._db = db_provider
        self.root = Path(root_dir)
        self.data_dir = Path(os.environ.get('NGIS_SIS_DATA_DIR', str(self.root / 'data')))
        self.storage_dir = Path(
            os.environ.get('NGIS_SIS_STORAGE', str(self.root / '.data' / 'sis_storage'))
        )
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._schema_report: dict[str, Any] | None = None
        self._legacy_imported = False

    # ── infrastructure ─────────────────────────────────────────────────
    @property
    def db(self) -> dict[str, Any]:
        return self._db()

    def _conn(self) -> sqlite3.Connection:
        return self.academic._conn()

    def _transaction(self):
        return _Transaction(self)

    def _store(self):
        from user_management_api import _store
        return _store()

    def _save_store(self, store):
        from user_management_api import _save_store
        _save_store(store)

    def schema_report(self, force: bool = False) -> dict[str, Any]:
        if self._schema_report is None or force:
            self._schema_report = apply_schema(self.academic)
        return self._schema_report

    def ensure_ready(self) -> dict[str, Any]:
        report = self.schema_report()
        if not self._legacy_imported:
            self.import_legacy_missing()
            self._legacy_imported = True
        return report

    def import_legacy_missing(self) -> int:
        """Seed profiles that do not exist yet.  Existing canonical rows win."""
        report = self.schema_report()
        db = self.db
        catalog = self.catalog(db)
        current_year_id = self.current_year(catalog)
        current_year_name = next(
            (y['name'] for y in catalog['years'] if y['id'] == current_year_id), '')
        main_rows = {}
        with self.academic._LOCK:
            conn = self._conn()
            try:
                for r in conn.execute('SELECT * FROM student_main_classes'):
                    main_rows.setdefault(r['student_id'], []).append(dict(r))
                existing = {r['student_id'] for r in conn.execute('SELECT student_id FROM student_profiles')}
                created = 0
                for legacy in db.get('students', []):
                    sid = norm(legacy.get('id'))
                    if not sid or sid in existing:
                        continue
                    meta = None
                    mrows = [m for m in main_rows.get(sid, []) if m.get('class_id')]
                    mrows.sort(key=lambda m: m.get('academic_year_id', ''), reverse=True)
                    if mrows:
                        m = mrows[0]
                        cls = catalog['classes'].get(m.get('class_id'))
                        if cls:
                            year = catalog['year_by_id'].get(m.get('academic_year_id'), {})
                            dept = catalog['departments'].get(cls.get('department_id'))
                            meta = {
                                'campus': cls.get('campus', ''),
                                'department': dept.get('name') if dept else cls.get('department', ''),
                                'grade': ('Grade ' + str(cls.get('grade', ''))).strip() if cls.get('grade') else '',
                                'academicYearName': year.get('name', ''),
                                'label': ' — '.join(x for x in (
                                    dept.get('name') if dept else cls.get('department', ''),
                                    cls.get('name', '')) if x) or cls.get('name', ''),
                            }
                            if m.get('academic_year_id') != current_year_id:
                                # A historical Main Class is real history; keep it on
                                # the profile for display but not as the *current* main.
                                meta['historical'] = True
                    data = profile_from_legacy(
                        legacy, current_year=current_year_name, main_meta=meta)
                    now = now_iso()
                    cols = ['student_id'] + list(PROFILE_FIELDS) + [
                        'created_at', 'updated_at', 'created_by', 'updated_by', 'version']
                    vals = [sid] + [data.get(f, '') for f in PROFILE_FIELDS] + [
                        now, now, 'system-import', 'system-import', 1]
                    conn.execute(
                        f"INSERT OR IGNORE INTO student_profiles ({','.join(cols)}) "
                        f"VALUES ({','.join('?' for _ in cols)})", vals)
                    created += 1
                    existing.add(sid)
                return created
            finally:
                conn.close()

    def catalog(self, db: dict[str, Any] | None = None) -> dict[str, Any]:
        db = db if db is not None else self.db
        classes = {str(c.get('id')): c for c in db.get('classes', []) if c.get('id')}
        depts = {str(d.get('id')): d for d in db.get('departments', []) if d.get('id')}
        years = [dict(r) for r in self.academic.query(
            'SELECT * FROM academic_years ORDER BY name DESC')]
        teachers = [dict(t) for t in db.get('teachers', [])]
        campus_map: dict[str, str] = {}
        current_year_id = next((y['id'] for y in years if y.get('is_current')), '')
        try:
            sys_cfg = json.loads((self.data_dir / 'system_configuration.json').read_text(encoding='utf-8'))
            for c in sys_cfg.get('campuses', []):
                if isinstance(c, dict) and c.get('name'):
                    campus_map[c['name']] = c.get('name')
        except (OSError, ValueError):
            pass
        for c in classes.values():
            if c.get('campus'):
                campus_map.setdefault(str(c['campus']), str(c['campus']))
        return {
            'classes': classes, 'departments': depts, 'years': years,
            'year_by_id': {y['id']: y for y in years},
            'year_by_key': {self._year_key(y): y for y in years},
            'teachers': teachers, 'current_year_id': current_year_id,
            'campus_names': sorted(campus_map.values()),
        }

    @staticmethod
    def _year_key(year: dict[str, Any]) -> str:
        raw = re.sub(r'[^0-9]', '', str(year.get('name') or year.get('id') or ''))
        raw = raw[:8]
        return raw

    def current_year(self, catalog: dict[str, Any] | None = None) -> str:
        return (catalog or self.catalog()).get('current_year_id', '')

    def _resolve_year(self, value: Any, catalog: dict[str, Any]) -> str:
        raw = norm(value)
        if not raw:
            return ''
        if raw in catalog['year_by_id']:
            return raw
        digits = re.sub(r'[^0-9]', '', raw)
        for y in catalog['years']:
            if raw.lower() == str(y.get('name', '')).lower():
                return y['id']
            if digits and self._year_key(y) == digits[:8]:
                return y['id']
            if digits and re.sub(r'[^0-9]', '', str(y['id']))[:8] == digits[:8]:
                return y['id']
        return ''

    @staticmethod
    def _class_name(cls: dict[str, Any]) -> str:
        return norm(cls.get('name') or cls.get('class_name') or cls.get('short') or cls.get('id'))

    def _class_department(self, cls: dict[str, Any], catalog: dict[str, Any]) -> dict[str, Any]:
        dept = catalog['departments'].get(str(cls.get('department_id') or ''))
        if dept:
            return dept
        name = norm(cls.get('department'))
        for d in catalog['departments'].values():
            if d.get('name') == name or d.get('id') == name:
                return d
        return {'id': str(cls.get('department_id') or ''), 'name': name, 'code': ''}

    # ── actor scope / grants ───────────────────────────────────────────
    @staticmethod
    def _role(actor: dict[str, Any]) -> str:
        raw = str(actor.get('role') or '').lower().replace('_', '').replace(' ', '')
        if raw == 'superadmin':
            return 'superadmin'
        if raw in ('student', 'teacher', 'principal', 'admin', 'parent'):
            return raw
        return raw

    def _scope(self, actor: dict[str, Any], catalog: dict[str, Any]) -> dict[str, Any]:
        role = self._role(actor)
        campus_value = norm(actor.get('campus'))
        if role == 'superadmin':
            return {'global': True, 'campuses': {'*'}, 'department_ids': set(),
                    'role': role, 'teacher_classes': set(), 'deny': False}
        campuses = split_scope_campuses(campus_value)
        if role == 'admin':
            # Admin accounts with no configured campus retain legacy school-wide
            # access; principals without an explicit scope are denied.
            global_scope = not campuses
            deny = False
        elif role == 'principal':
            global_scope = '*' in campuses
            deny = not campuses
        else:
            global_scope = False
            deny = False
        department_ids: set[str] = set()
        dept_raw = norm(actor.get('department'))
        if role in ('admin', 'principal') and dept_raw and dept_raw.lower() not in (
                'all', 'all departments', 'administration', 'central administration',
                'academic leadership', 'campus operations', 'school administration'):
            needle = re.sub(r'[^a-z0-9]', '', dept_raw.lower()).removesuffix('department')
            for d in catalog['departments'].values():
                candidates = [
                    re.sub(r'[^a-z0-9]', '', str(d.get('id', '')).lower()),
                    re.sub(r'[^a-z0-9]', '', str(d.get('name', '')).lower()),
                    re.sub(r'[^a-z0-9]', '', str(d.get('code', '')).lower()),
                ]
                candidates = [c.removesuffix('department') for c in candidates if c]
                if needle and any(needle == c or needle in c or c in needle for c in candidates):
                    department_ids.add(str(d['id']))
        teacher_classes = set()
        if role == 'teacher':
            teacher_classes = self.teacher_class_ids(actor, catalog)
        return {
            'global': global_scope, 'campuses': campuses,
            'department_ids': department_ids, 'role': role,
            'teacher_classes': teacher_classes, 'deny': deny,
        }

    def grants(self, actor: dict[str, Any], conn: sqlite3.Connection | None = None) -> set[str]:
        account_id = norm(actor.get('account_id'))
        if not account_id:
            return set()
        own = conn is None
        conn = conn or self._conn()
        try:
            now = now_iso()
            return {
                r['field_group'] for r in conn.execute(
                    "SELECT field_group FROM student_field_grants "
                    "WHERE account_id=? AND (expires_at='' OR expires_at>=?)",
                    (account_id, now))
            }
        finally:
            if own:
                conn.close()

    @staticmethod
    def has_grant(grants: set[str], group: str) -> bool:
        return '*' in grants or group in grants

    def actor_capabilities(self, actor: dict[str, Any], grants: set[str] | None = None) -> dict[str, Any]:
        role = self._role(actor)
        grants = grants or set()
        admin = role in ('admin', 'superadmin')
        return {
            'role': role,
            'canManage': admin,
            'canViewAudit': admin or role == 'principal',
            'canViewSensitiveIdentity': admin or self.has_grant(grants, 'identity_private'),
            'canViewMedical': admin or self.has_grant(grants, 'medical'),
            'canViewSensitiveDocuments': admin or self.has_grant(grants, 'sensitive_documents'),
            'canViewLearningSupport': admin or self.has_grant(grants, 'learning_support'),
            'canViewEmergencyMedical': admin or self.has_grant(grants, 'emergency_medical'),
            'canViewGuardianContact': admin or role in ('principal', 'student') or self.has_grant(grants, 'guardian_contact'),
            'canViewEmergencyContacts': admin or role == 'principal' or self.has_grant(grants, 'emergency_contacts'),
            'canViewTransportation': admin or role == 'principal' or self.has_grant(grants, 'transportation'),
            'canViewStudentContact': admin or self.has_grant(grants, 'student_contact'),
            'canEditStudent': admin,
            'canEditSelf': role == 'student',
            'canRequestChange': role in ('student', 'teacher', 'principal'),
            'canManageAccount': admin,
            'canManageDocuments': admin,
            'canImportExport': admin,
            'studentIdVisible': False,
            'attendanceAvailable': False,
        }

    def actor_context(self, actor: dict[str, Any]) -> dict[str, Any]:
        self.ensure_ready()
        db = self.db
        catalog = self.catalog(db)
        scope = self._scope(actor, catalog)
        grants = self.grants(actor)
        role = self._role(actor)
        class_ids = None
        if role == 'teacher':
            class_ids = scope['teacher_classes']
        options_classes = []
        for cls in catalog['classes'].values():
            ck = campus_key(cls.get('campus'))
            if not scope['global'] and scope['campuses'] and ck not in scope['campuses']:
                continue
            if scope['department_ids'] and str(cls.get('department_id')) not in scope['department_ids']:
                continue
            if class_ids is not None and cls.get('id') not in class_ids:
                continue
            dept = self._class_department(cls, catalog)
            options_classes.append({
                'id': cls.get('id'), 'name': self._class_name(cls),
                'grade': ('Grade ' + str(cls.get('grade', ''))).strip() if cls.get('grade') else '',
                'department_id': dept.get('id', ''), 'department': dept.get('name', ''),
                'campus': cls.get('campus', ''),
            })
        options_classes.sort(key=lambda c: (c['campus'], c['department'], c['name']))
        options_years = [{'id': y['id'], 'name': y['name'], 'is_current': bool(y.get('is_current'))}
                         for y in catalog['years']]
        depts = []
        for d in catalog['departments'].values():
            if scope['department_ids'] and d.get('id') not in scope['department_ids']:
                continue
            depts.append({'id': d.get('id'), 'name': d.get('name'), 'code': d.get('code', '')})
        depts.sort(key=lambda d: d['name'] or '')
        try:
            store = self._store()
            accounts = store.get('accounts', [])
        except Exception:
            accounts = []
        teachers = []
        if role in ('admin', 'superadmin', 'principal'):
            for t in catalog['teachers']:
                if t.get('status') not in (None, '', 'active'):
                    continue
                teachers.append({'id': t.get('id'), 'name': t.get('name', ''),
                                 'department': t.get('department', '')})
            teachers.sort(key=lambda t: t['name'])
        return {
            'actor': {
                'name': actor.get('name') or '',
                'email': actor.get('email') or '',
                'role': role,
                'campus': actor.get('campus') or '',
                'department': actor.get('department') or '',
                'account_id': actor.get('account_id') or '',
            },
            'scope': {
                'global': scope['global'],
                'campuses': sorted(c for c in scope['campuses'] if c != '*'),
                'departmentIds': sorted(scope['department_ids']),
                'classCount': len(scope['teacher_classes']) if role == 'teacher' else None,
            },
            'permissions': self.actor_capabilities(actor, grants),
            'grants': sorted(grants),
            'options': {
                'campuses': catalog['campus_names'],
                'departments': depts,
                'classes': options_classes,
                'academicYears': options_years,
                'teachers': teachers,
                'documentTypes': list(DOCUMENT_TYPES),
                'grantGroups': list(GRANT_GROUPS),
                'activityCategories': list(ACTIVITY_CATEGORIES),
                'genders': [g for g in GENDERS if g],
                'titles': [t for t in TITLES if t],
                'enrollmentStatuses': list(ENROLLMENT_STATUSES),
                'enrollmentRowStatuses': list(ENROLLMENT_ROW_STATUSES),
                'promotionStatuses': [p for p in PROMOTION_STATUSES if p],
                'academicResults': [a for a in ACADEMIC_RESULTS if a],
                'admissionTypes': [a for a in ADMISSION_TYPES if a],
                'scholarshipStatuses': [s for s in SCHOLARSHIP_STATUSES if s],
                'documentVerificationStatuses': list(DOCUMENT_VERIFICATION_STATUSES),
            },
            'features': {
                'attendanceAvailable': False,
                'studentIdVisible': False,
                'parentPortalAvailable': False,
            },
        }

    def teacher_class_ids(self, actor: dict[str, Any], catalog: dict[str, Any]) -> set[str]:
        db = self.db
        teachers = db.get('teachers', [])
        teacher = next((t for t in teachers if str(t.get('id')) == str(actor.get('id'))), None)
        if teacher is None:
            email = norm(actor.get('email')).lower()
            teacher = next((t for t in teachers if email and norm(t.get('email')).lower() == email), None)
        if teacher is None:
            return set()
        ids: set[str] = set()
        lookup = {}
        for cid, cls in catalog['classes'].items():
            names = {
                cid.lower(), str(cls.get('name') or '').lower(),
                str(cls.get('short') or '').lower(), str(cls.get('section') or '').lower(),
            }
            if cls.get('name'):
                names.add(str(cls['name']).replace('Grade ', '').strip().lower())
            for nm in names:
                if nm:
                    lookup.setdefault(nm, set()).add(cid)
        raw_classes = list(teacher.get('classes') or [])
        for a in teacher.get('assignments') or []:
            if not isinstance(a, dict):
                continue
            if a.get('status') not in (None, '', 'active'):
                continue
            for v in (a.get('class_id'), a.get('classId'), a.get('class')):
                if v:
                    raw_classes.append(str(v))
        for v in raw_classes:
            for cid in lookup.get(str(v).lower(), set()):
                ids.add(cid)
        for cid, cls in catalog['classes'].items():
            if teacher.get('name') and cls.get('homeroomTeacher') == teacher.get('name'):
                ids.add(cid)
        try:
            for r in self.academic.query(
                    "SELECT DISTINCT class_id FROM teacher_assignments "
                    "WHERE teacher_id=? AND status='active'", (teacher.get('id'),)):
                if r.get('class_id') in catalog['classes']:
                    ids.add(r['class_id'])
        except Exception:
            pass
        return ids

    # ── shared data assembly ───────────────────────────────────────────
    def _class_meta(self, class_id: str, catalog: dict[str, Any]) -> dict[str, Any]:
        cls = catalog['classes'].get(str(class_id))
        if not cls:
            return {
                'id': str(class_id), 'name': 'Class unavailable', 'short': '',
                'grade': '', 'campus': '', 'department': '', 'department_id': '',
                'campus_key': '', 'department_key': '',
            }
        dept = self._class_department(cls, catalog)
        grade_raw = norm(cls.get('grade'))
        grade = grade_raw if grade_raw.lower().startswith('grade ') else (
            f'Grade {grade_raw}' if grade_raw else '')
        return {
            'id': str(cls.get('id')),
            'name': self._class_name(cls),
            'short': norm(cls.get('short') or cls.get('section') or self._class_name(cls)),
            'grade': grade,
            'campus': norm(cls.get('campus')),
            'campus_key': campus_key(cls.get('campus')),
            'department': norm(dept.get('name') or cls.get('department')),
            'department_id': norm(dept.get('id') or cls.get('department_id')),
            'department_key': norm(dept.get('id') or cls.get('department_id')),
        }

    def _enrollment_view(self, row: dict[str, Any], catalog: dict[str, Any],
                         main_by_year: dict[str, dict[str, Any]]) -> dict[str, Any]:
        year = catalog['year_by_id'].get(str(row.get('academic_year_id')), {})
        cls = self._class_meta(str(row.get('class_id')), catalog)
        dept_id = norm(row.get('department_id')) or cls['department_id']
        dept = catalog['departments'].get(dept_id)
        dept_name = norm(dept.get('name')) if dept else (cls['department'] or dept_id)
        grade = norm(row.get('grade')) or cls['grade']
        main_row = main_by_year.get(str(row.get('academic_year_id')))
        is_active = str(row.get('status') or '').lower() == 'active'
        is_main = bool(main_row and main_row.get('class_id') == row.get('class_id') and is_active)
        return {
            'class_id': row.get('class_id'),
            'class_name': cls['name'],
            'class_short': cls['short'],
            'label': ' — '.join(x for x in (dept_name, cls['name']) if x) or cls['name'],
            'grade': grade,
            'department_id': dept_id,
            'department': dept_name,
            'campus': cls['campus'],
            'campus_key': cls['campus_key'],
            'academic_year_id': row.get('academic_year_id'),
            'academic_year': norm(year.get('name')) or str(row.get('academic_year_id') or ''),
            'is_current_year': bool(year.get('is_current')),
            'status': norm(row.get('status')) or 'active',
            'is_active': is_active,
            'is_main': is_main,
            'enrolled_on': norm(row.get('enrolled_on') or row.get('created_at')),
            'completion_date': norm(row.get('completion_date')),
            'promotion_status': norm(row.get('promotion_status')),
            'academic_result': norm(row.get('academic_result')),
            'transfer_reason': norm(row.get('transfer_reason')),
            'remarks': norm(row.get('remarks')),
            'homeroom_teacher_id': norm(row.get('homeroom_teacher_id')),
        }

    def _compose_base(self, sid: str, profile: dict[str, Any], enrollments: list[dict[str, Any]],
                      mains: list[dict[str, Any]], catalog: dict[str, Any],
                      legacy: dict[str, Any], gpa: float | None,
                      accounts: list[dict[str, Any]]) -> dict[str, Any]:
        main_by_year = {str(m.get('academic_year_id')): m for m in mains
                        if m.get('class_id')}
        e_views = [self._enrollment_view(e, catalog, main_by_year) for e in enrollments]
        e_views.sort(key=lambda e: (
            str(e.get('academic_year_id', '')), str(e.get('class_id', ''))), reverse=True)
        current_year = catalog.get('current_year_id')
        current_main_row = main_by_year.get(str(current_year))
        main_view = next((e for e in e_views if e['academic_year_id'] == current_year
                          and current_main_row and e['class_id'] == current_main_row.get('class_id')
                          and e['is_active']), None)
        additional = [e for e in e_views if e['academic_year_id'] == current_year
                      and e['is_active'] and (not main_view or e['class_id'] != main_view['class_id'])]
        active_views = [e for e in e_views if e['is_active']]
        latest = active_views[0] if active_views else (e_views[0] if e_views else None)
        campus = (main_view or {}).get('campus') or (latest or {}).get('campus') \
            or norm(profile.get('campus')) or norm(legacy.get('campus'))
        department = (main_view or {}).get('department') or (latest or {}).get('department') \
            or norm(profile.get('department'))
        academic_year = (main_view or {}).get('academic_year') or (latest or {}).get('academic_year') \
            or norm(profile.get('academic_year'))
        grade = (main_view or {}).get('grade') or (latest or {}).get('grade') \
            or norm(profile.get('grade')) or norm(legacy.get('grade'))
        department_ids = {e['department_id'] for e in e_views if e.get('department_id')}
        if main_view and main_view.get('department_id'):
            department_ids.add(main_view['department_id'])
        class_ids = {e['class_id'] for e in e_views if e.get('class_id')}
        campus_keys = {e['campus_key'] for e in e_views if e.get('campus_key')}
        if campus_key(campus):
            campus_keys.add(campus_key(campus))
        account = accounts[0] if accounts else None
        return {
            'id': sid,
            'profile': profile,
            'legacy': legacy,
            'enrollments': e_views,
            'mainClass': main_view,
            'additionalClasses': additional,
            'main_by_year': main_by_year,
            'campus': campus,
            'campus_key': campus_key(campus),
            'campus_keys': campus_keys,
            'department': department,
            'department_ids': department_ids,
            'academic_year': academic_year,
            'grade': grade,
            'class_ids': class_ids,
            'gpa': gpa,
            'photo_document_id': norm(profile.get('photo_document_id')),
            'account': account,
            'version': int(profile.get('version') or 1),
            'search': ' '.join(filter(None, [
                norm(profile.get('full_name')), norm(profile.get('preferred_name')),
                norm(profile.get('khmer_name')), norm(profile.get('latin_name')),
                norm(legacy.get('name')),
            ])).lower(),
        }

    def _universe(self, sids: list[str] | None = None) -> dict[str, dict[str, Any]]:
        db = self.db
        catalog = self.catalog(db)
        conn = self._conn()
        try:
            if sids is None:
                profile_rows = list(conn.execute('SELECT * FROM student_profiles'))
                enroll_rows = list(conn.execute('SELECT * FROM enrollments'))
                main_rows = list(conn.execute('SELECT * FROM student_main_classes'))
            else:
                placeholders = ','.join('?' for _ in sids) or "''"
                profile_rows = list(conn.execute(
                    f'SELECT * FROM student_profiles WHERE student_id IN ({placeholders})', sids))
                enroll_rows = list(conn.execute(
                    f'SELECT * FROM enrollments WHERE student_id IN ({placeholders})', sids))
                main_rows = list(conn.execute(
                    f'SELECT * FROM student_main_classes WHERE student_id IN ({placeholders})', sids))
        finally:
            conn.close()
        profiles = {r['student_id']: dict(r) for r in profile_rows}
        by_sid_enr: dict[str, list[dict[str, Any]]] = {}
        for r in enroll_rows:
            by_sid_enr.setdefault(r['student_id'], []).append(dict(r))
        by_sid_main: dict[str, list[dict[str, Any]]] = {}
        for r in main_rows:
            by_sid_main.setdefault(r['student_id'], []).append(dict(r))
        legacy_by_id = {str(s.get('id')): s for s in db.get('students', [])}
        gpa_map = self._gpa_map(sids)
        accounts_by_sid: dict[str, list[dict[str, Any]]] = {}
        try:
            accounts = self._store().get('accounts', [])
        except Exception:
            accounts = []
        for a in accounts:
            if a.get('person_type') == 'student' and str(a.get('person_id')) in profiles:
                accounts_by_sid.setdefault(str(a.get('person_id')), []).append(a)
        bases: dict[str, dict[str, Any]] = {}
        for sid, profile in profiles.items():
            bases[sid] = self._compose_base(
                sid, profile, by_sid_enr.get(sid, []), by_sid_main.get(sid, []),
                catalog, legacy_by_id.get(sid, {}), gpa_map.get(sid),
                accounts_by_sid.get(sid, []))
        return bases

    def _gpa_map(self, sids: list[str] | None = None) -> dict[str, float]:
        """Compute published-only GPA once for a directory; never invent a value."""
        sql = (
            "SELECT g.student_id, g.score, a.max_score, s.credit_value, s.is_ap, s.is_honors "
            "FROM grades g JOIN assessments a ON a.id=g.assessment_id "
            "JOIN subjects s ON s.id=a.subject_id "
            "WHERE g.workflow='published' AND g.state='graded' AND g.score IS NOT NULL"
        )
        args: tuple[Any, ...] = ()
        if sids is not None:
            if not sids:
                return {}
            ph = ','.join('?' for _ in sids)
            sql += f" AND g.student_id IN ({ph})"
            args = tuple(sids)
        try:
            rows = self.academic.query(sql, args)
        except Exception:
            return {}
        totals: dict[str, list[float]] = {}
        for r in rows:
            try:
                pct = float(r['score']) / float(r['max_score']) * 100 if r['max_score'] else 0.0
                _, pts = self.academic.grade_band(pct)
                credits = float(r.get('credit_value') or 1.0)
                weighted = pts
                if r.get('is_ap') and pts > 0:
                    weighted = min(pts + 1.0, 5.0)
                elif r.get('is_honors') and pts > 0:
                    weighted = min(pts + 0.5, 4.5)
            except (TypeError, ValueError):
                continue
            bucket = totals.setdefault(str(r['student_id']), [0.0, 0.0])
            bucket[0] += weighted * credits
            bucket[1] += credits
        return {sid: round(v[0] / v[1], 2) for sid, v in totals.items() if v[1]}

    def _can_read_base(self, actor: dict[str, Any], scope: dict[str, Any],
                       base: dict[str, Any]) -> bool:
        role = scope['role']
        sid = base['id']
        if role == 'superadmin':
            return True
        if role == 'admin' or role == 'principal':
            if scope['deny']:
                return False
            if not scope['global'] and scope['campuses'] and base['campus_key'] not in scope['campuses']:
                return False
            if scope['department_ids'] and not (scope['department_ids'] & base['department_ids']):
                return False
            return True
        if role == 'teacher':
            if not (scope['teacher_classes'] & base['class_ids']):
                return False
            if scope['campuses'] and base['campus_keys'] and not (scope['campuses'] & base['campus_keys']):
                # Scope can include multiple campus aliases; any active class in
                # a permitted campus is enough for a cross-campus elective.
                if not any(scope['campuses'] & {e['campus_key']}
                           for e in base['enrollments'] if e['is_active']
                           and e['class_id'] in scope['teacher_classes']):
                    return False
            if scope['department_ids'] and not (scope['department_ids'] & base['department_ids']):
                return False
            return True
        if role == 'student':
            return str(actor.get('id')) == sid
        return False

    def _base_for(self, actor: dict[str, Any], sid: str, *,
                  catalog: dict[str, Any] | None = None,
                  scope: dict[str, Any] | None = None) -> dict[str, Any]:
        self.ensure_ready()
        sid = norm(sid)
        if not sid:
            raise SISError('STUDENT_REQUIRED', 'Select a student record.', 400)
        catalog = catalog or self.catalog()
        scope = scope or self._scope(actor, catalog)
        bases = self._universe([sid])
        base = bases.get(sid)
        if not base:
            raise SISError('STUDENT_NOT_FOUND', 'This student record no longer exists.', 404)
        if not self._can_read_base(actor, scope, base):
            raise SISError('STUDENT_OUT_OF_SCOPE', 'This student is outside your authorized scope.', 403)
        return base

    # ── role projection ────────────────────────────────────────────────
    def _row_for(self, actor: dict[str, Any], scope: dict[str, Any], base: dict[str, Any],
                 caps: dict[str, Any]) -> dict[str, Any]:
        role = scope['role']
        main_class = None
        if base['mainClass']:
            main_class = dict(base['mainClass'])
        additional = [dict(x) for x in base['additionalClasses']]
        if role == 'teacher':
            additional = [x for x in additional if x['class_id'] in scope['teacher_classes']]
        account = base.get('account') or None
        return {
            'id': base['id'],
            'name': norm(base['profile'].get('full_name')) or norm(base['legacy'].get('name')),
            'preferred_name': norm(base['profile'].get('preferred_name')),
            'has_photo': bool(base['photo_document_id']),
            'main_class': main_class,
            'additional_classes': additional,
            'campus': base['campus'],
            'department': base['department'],
            'academic_year': base['academic_year'],
            'grade': base['grade'],
            'enrollment_status': norm(base['profile'].get('enrollment_status')) or 'active',
            'gpa': base['gpa'],
            'account_status': (account or {}).get('status') if account and role != 'teacher' else None,
            'capabilities': caps,
        }

    def directory(self, actor: dict[str, Any], *, q: str = '', campus: str = '',
                  department: str = '', academic_year: str = '', grade: str = '',
                  class_id: str = '', status: str = '', sort: str = 'name',
                  order: str = 'asc', page: int = 1, per_page: int = 20) -> dict[str, Any]:
        self.ensure_ready()
        db = self.db
        catalog = self.catalog(db)
        scope = self._scope(actor, catalog)
        grants = self.grants(actor)
        caps = self.actor_capabilities(actor, grants)
        if scope['deny']:
            return {'data': [], 'meta': {'total': 0, 'page': 1, 'perPage': per_page,
                                         'totalPages': 0, 'sort': sort, 'order': order}}
        q_norm = norm(q).lower()
        campus_filter = norm(campus)
        department_filter = norm(department)
        year_filter = self._resolve_year(academic_year, catalog) if academic_year else ''
        grade_filter = norm(grade).lower()
        class_filter = norm(class_id)
        status_filter = norm(status).lower()
        rows = []
        for base in self._universe().values():
            if not self._can_read_base(actor, scope, base):
                continue
            if q_norm and q_norm not in base['search']:
                continue
            if campus_filter and campus_key(campus_filter) != base['campus_key']:
                continue
            if department_filter:
                df = department_filter.lower()
                if not (df in base['department'].lower()
                        or any(df == did.lower() for did in base['department_ids'])):
                    continue
            if year_filter:
                if not any(e['academic_year_id'] == year_filter for e in base['enrollments']):
                    continue
            if grade_filter and base['grade'].lower() != grade_filter:
                continue
            if class_filter and class_filter not in base['class_ids']:
                continue
            if status_filter and (norm(base['profile'].get('enrollment_status')) or 'active').lower() != status_filter:
                continue
            rows.append(base)
        sort_key = {
            'name': lambda b: norm(b['profile'].get('full_name')).casefold(),
            'student': lambda b: norm(b['profile'].get('full_name')).casefold(),
            'campus': lambda b: norm(b['campus']).casefold(),
            'department': lambda b: norm(b['department']).casefold(),
            'academic_year': lambda b: norm(b['academic_year']).casefold(),
            'grade': lambda b: norm(b['grade']).casefold(),
            'class': lambda b: ((b['mainClass'] or {}).get('name') or '').casefold(),
            'status': lambda b: (norm(b['profile'].get('enrollment_status'))).casefold(),
            'gpa': lambda b: (-1 if b['gpa'] is None else float(b['gpa'])),
        }.get(sort, lambda b: norm(b['profile'].get('full_name')).casefold())
        rows.sort(key=sort_key, reverse=str(order).lower() == 'desc')
        total = len(rows)
        per_page = max(1, min(int(per_page or 20), 100))
        page = max(1, int(page or 1))
        total_pages = max(1, (total + per_page - 1) // per_page) if total else 0
        if total_pages and page > total_pages:
            page = total_pages
        start = (page - 1) * per_page
        paged = rows[start:start + per_page]
        return {
            'data': [self._row_for(actor, scope, b, caps) for b in paged],
            'meta': {'total': total, 'page': page, 'perPage': per_page,
                     'totalPages': total_pages, 'sort': sort, 'order': order},
        }

    def export_rows(self, actor: dict[str, Any], **filters: Any) -> list[list[str]]:
        if self._role(actor) not in ('admin', 'superadmin'):
            raise SISError('FORBIDDEN', 'Only administrators may export student records.', 403)
        filters = dict(filters)
        filters['page'] = 1
        filters['per_page'] = 100
        all_rows: list[dict[str, Any]] = []
        page = 1
        while True:
            filters['page'] = page
            result = self.directory(actor, **filters)
            all_rows.extend(result['data'])
            if page >= int(result['meta']['totalPages'] or 1):
                break
            page += 1
        # School-facing Student IDs are retired: export has no internal key.
        output = [['Student Name', 'Preferred Name', 'Main Class', 'Department',
                   'Campus', 'Academic Year', 'GPA', 'Enrollment Status']]
        for r in all_rows:
            output.append([
                r['name'], r.get('preferred_name', ''),
                (r.get('main_class') or {}).get('name', ''),
                r.get('department', ''), r.get('campus', ''),
                r.get('academic_year', ''),
                '' if r.get('gpa') is None else f"{float(r['gpa']):.2f}",
                r.get('enrollment_status', ''),
            ])
        return output

    def _audit(self, conn: sqlite3.Connection, actor: dict[str, Any], sid: str,
               action: str, *, changes: list[dict[str, Any]] | None = None,
               reason: str = '', request_id: str = '', source: str = '',
               extra: dict[str, Any] | None = None) -> int:
        base = None
        try:
            p = conn.execute(
                "SELECT campus, department FROM student_profiles WHERE student_id=?", (sid,)).fetchone()
            if p:
                base = dict(p)
        except sqlite3.Error:
            pass
        details: dict[str, Any] = {
            'actorName': actor.get('name') or '',
            'sourcePortal': source or self._role(actor),
            'requestId': request_id,
            'campus': (base or {}).get('campus') or '',
            'department': (base or {}).get('department') or '',
        }
        if changes is not None:
            details['changes'] = changes
        if extra:
            details.update(extra)
        cur = conn.execute(
            "INSERT INTO audit_events(actor_id,actor_role,action,entity_type,entity_id,"
            "reason,details_json,created_at) VALUES (?,?,?,?,?,?,?,?)",
            (norm(actor.get('id')) or norm(actor.get('email')) or 'unknown',
             norm(actor.get('role')) or 'unknown', action, 'student', sid,
             norm(reason), json.dumps(details, ensure_ascii=False, default=str), now_iso()))
        return int(cur.lastrowid)

    @staticmethod
    def _diff_fields(previous: dict[str, Any], payload: dict[str, Any],
                     fields: tuple[str, ...]) -> list[dict[str, Any]]:
        changes = []
        for field in fields:
            if field not in payload:
                continue
            old = norm(previous.get(field))
            if isinstance(payload[field], bool):
                new = str(as_bool(payload[field]))
            else:
                new = norm(payload[field])
            if old != new:
                changes.append({'field': field, 'previous': previous.get(field),
                                'new': payload[field]})
        return changes

    def _change_map(self, previous: dict[str, Any], payload: dict[str, Any],
                    fields: tuple[str, ...]) -> dict[str, Any]:
        return {c['field']: c for c in self._diff_fields(previous, payload, fields)}

    # ── audit read/projection ──────────────────────────────────────────
    def _sanitize_for_principal(self, value: Any, key: str = '') -> Any:
        restricted = set(IDENTITY_PRIVATE_FIELDS) | set(MEDICAL_FIELDS) | {
            'special_learning_support', 'admin_remarks', 'general_admin_notes',
            'passport_number', 'national_id_number', 'insurance_policy_number',
        }
        if key in restricted:
            return '[restricted]'
        if isinstance(value, dict):
            return {k: self._sanitize_for_principal(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [self._sanitize_for_principal(v, key) for v in value]
        return value

    def _audit_list(self, actor: dict[str, Any], sid: str, *, limit: int = 100,
                    conn: sqlite3.Connection | None = None) -> list[dict[str, Any]]:
        role = self._role(actor)
        if role not in ('admin', 'superadmin', 'principal'):
            raise SISError('FORBIDDEN', 'You do not have permission to view this audit history.', 403)
        own = conn is None
        conn = conn or self._conn()
        try:
            rows = [dict(r) for r in conn.execute(
                "SELECT * FROM audit_events WHERE entity_type='student' AND entity_id=? "
                "ORDER BY id DESC LIMIT ?", (sid, max(1, min(int(limit or 100), 300))))]
        finally:
            if own:
                conn.close()
        out = []
        for r in rows:
            details = parse_json(r.get('details_json'), {})
            if not isinstance(details, dict):
                details = {}
            if role == 'principal':
                details = self._sanitize_for_principal(details)
            changes = details.get('changes') if isinstance(details.get('changes'), list) else []
            out.append({
                'id': r.get('id'),
                'at': r.get('created_at'),
                'actor_id': r.get('actor_id'),
                'actor_name': details.get('actorName') or r.get('actor_id'),
                'actor_role': r.get('actor_role'),
                'action': r.get('action'),
                'reason': r.get('reason') or '',
                'source_portal': details.get('sourcePortal') or '',
                'request_id': details.get('requestId') or '',
                'campus': details.get('campus') or '',
                'department': details.get('department') or '',
                'changes': changes,
                'details': details,
            })
        return out

    def student_audit(self, actor: dict[str, Any], sid: str, *, limit: int = 100) -> list[dict[str, Any]]:
        base = self._base_for(actor, sid)
        if self._role(actor) == 'principal':
            # Principal audit visibility is scoped to the student's record; the
            # values are sanitized above.
            pass
        return self._audit_list(actor, base['id'], limit=limit)

    # ── role projections ───────────────────────────────────────────────
    @staticmethod
    def _teacher_personal(base: dict[str, Any], caps: dict[str, Any]) -> dict[str, Any]:
        p = base['profile']
        out = {
            'first_name': p.get('first_name', ''), 'middle_name': p.get('middle_name', ''),
            'last_name': p.get('last_name', ''), 'full_name': p.get('full_name', ''),
            'preferred_name': p.get('preferred_name', ''),
            'student_email': p.get('student_email', ''),
        }
        if caps.get('canViewStudentContact'):
            for f in ('primary_phone', 'secondary_phone'):
                out[f] = p.get(f, '')
        if caps.get('canViewLearningSupport'):
            out['special_learning_support'] = p.get('special_learning_support', '')
        return out

    @staticmethod
    def _principal_personal(base: dict[str, Any], caps: dict[str, Any]) -> dict[str, Any]:
        p = base['profile']
        out = {}
        for f in PROFILE_FIELDS:
            if f in IDENTITY_PRIVATE_FIELDS and not caps.get('canViewSensitiveIdentity'):
                continue
            if f in ('admin_remarks', 'general_admin_notes') and not caps.get('canManage'):
                continue
            if f == 'special_learning_support' and not caps.get('canViewLearningSupport'):
                continue
            out[f] = p.get(f, '')
        return out

    @staticmethod
    def _student_personal(base: dict[str, Any]) -> dict[str, Any]:
        p = base['profile']
        hidden = set(IDENTITY_PRIVATE_FIELDS) | {
            'admin_remarks', 'general_admin_notes', 'document_verification_status',
            'assigned_homeroom_teacher_id', 'assigned_academic_advisor_id',
            'previous_student_id', 'special_learning_support',
        }
        out = {f: p.get(f, '') for f in PROFILE_FIELDS if f not in hidden}
        return out

    @staticmethod
    def _project_guardian(role: str, g: dict[str, Any]) -> dict[str, Any]:
        if role in ('admin', 'superadmin'):
            return dict(g)
        if role == 'principal':
            allowed = (
                'id', 'kind', 'full_name', 'khmer_name', 'relationship', 'gender',
                'occupation', 'company', 'primary_phone', 'secondary_phone', 'email',
                'is_legal_guardian', 'is_primary_contact', 'authorized_pickup',
                'authorized_notifications', 'emergency_priority', 'status',
            )
            return {k: g.get(k) for k in allowed if k in g}
        if role == 'teacher':
            allowed = (
                'id', 'kind', 'full_name', 'relationship', 'primary_phone', 'email',
                'is_primary_contact', 'authorized_notifications', 'emergency_priority',
            )
            return {k: g.get(k) for k in allowed if k in g}
        # student: permitted summary only
        allowed = ('id', 'kind', 'full_name', 'relationship', 'primary_phone',
                   'is_primary_contact', 'authorized_notifications', 'emergency_priority')
        return {k: g.get(k) for k in allowed if k in g}

    @staticmethod
    def _project_contact(role: str, c: dict[str, Any]) -> dict[str, Any]:
        if role in ('admin', 'superadmin', 'principal'):
            return dict(c)
        allowed = ('id', 'full_name', 'relationship', 'primary_phone',
                   'secondary_phone', 'priority', 'status', 'authorized_pickup',
                   'authorized_notifications', 'notes')
        return {k: c.get(k) for k in allowed if k in c}

    @staticmethod
    def _blank_medical() -> dict[str, Any]:
        return {f: '' for f in MEDICAL_FIELDS}

    @staticmethod
    def _blank_transport() -> dict[str, Any]:
        data = {f: '' for f in TRANSPORT_FIELDS}
        data['transportation_required'] = 0
        return data

    def _documents_projection(self, actor: dict[str, Any], base: dict[str, Any],
                              docs: list[dict[str, Any]], grants: set[str]) -> list[dict[str, Any]]:
        role = self._role(actor)
        caps = self.actor_capabilities(actor, grants)
        out = []
        for d in docs:
            if d.get('is_deleted'):
                continue
            dtype = norm(d.get('document_type'))
            sensitive = bool(d.get('is_sensitive')) or dtype in SENSITIVE_DOCUMENT_TYPES
            if role in ('admin', 'superadmin'):
                allowed = True
            elif role == 'principal':
                allowed = bool(d.get('principal_visible')) or bool(d.get('is_profile_photo'))
                if sensitive and not caps.get('canViewSensitiveDocuments'):
                    allowed = False
            elif role == 'student':
                allowed = bool(d.get('student_visible')) or bool(d.get('is_profile_photo'))
                if dtype == 'Medical Documents':
                    allowed = False
            else:
                allowed = False
            if not allowed:
                continue
            out.append({
                'id': d.get('id'),
                'document_type': dtype,
                'file_name': d.get('file_name', ''),
                'mime_type': d.get('mime_type', ''),
                'size_bytes': d.get('size_bytes', 0),
                'uploaded_at': d.get('uploaded_at', ''),
                'uploaded_by': d.get('uploaded_by_name', ''),
                'verification_status': d.get('verification_status', 'pending'),
                'verified_at': d.get('verified_at', ''),
                'expiry_date': d.get('expiry_date', ''),
                'remarks': d.get('remarks', ''),
                'is_profile_photo': bool(d.get('is_profile_photo')),
                'is_sensitive': sensitive,
                'student_visible': bool(d.get('student_visible')),
                'principal_visible': bool(d.get('principal_visible')),
                'teacher_visible': bool(d.get('teacher_visible')),
                'version': d.get('version', 1),
                'is_deleted': bool(d.get('is_deleted')),
                'deleted_at': d.get('deleted_at', ''),
            })
        return out

    def _account_projection(self, actor: dict[str, Any], base: dict[str, Any],
                            store: dict[str, Any]) -> dict[str, Any] | None:
        role = self._role(actor)
        account = base.get('account')
        if role == 'teacher':
            return None
        if not account:
            return {'linked': False} if role in ('admin', 'superadmin', 'principal', 'student') else None
        reset_active = False
        now = datetime.now().strftime('%Y-%m-%d %H:%M')
        for tok in (store.get('reset_tokens') or {}).values():
            if (tok.get('account_id') == account.get('id') and not tok.get('used')
                    and norm(tok.get('expires_at')) >= now):
                reset_active = True
                break
        if role == 'principal':
            return {
                'linked': True, 'account_id': account.get('id'),
                'status': account.get('status'),
                'activation_status': account.get('status'),
                'created_at': account.get('created_at'),
                'last_login': account.get('last_login'),
                'password_reset_pending': reset_active,
            }
        result = {
            'linked': True,
            'account_id': account.get('id'),
            'username': account.get('username'),
            'email': account.get('email') or '',
            'status': account.get('status'),
            'activation_status': account.get('status'),
            'created_at': account.get('created_at'),
            'last_login': account.get('last_login'),
            'must_change_password': bool(account.get('must_change_password')),
            'failed_attempts': int(account.get('failed_attempts') or 0),
            'password_reset_pending': reset_active,
            'role': account.get('role'),
            'identity_source': account.get('identity_source'),
        }
        if role == 'student':
            for hidden in ('identity_source',):
                result.pop(hidden, None)
        return result

    def _grade_rows(self, conn: sqlite3.Connection, sid: str,
                    scope: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        sql = (
            "SELECT g.id, g.score, g.state, g.comments, g.workflow, g.recorded_at, "
            "g.updated_at, a.title AS assessment_title, a.category AS assessment_category, "
            "a.class_id AS class_id, a.max_score AS max_score, a.weight AS weight, "
            "s.id AS subject_id, s.name AS subject_name, s.code AS subject_code "
            "FROM grades g JOIN assessments a ON a.id=g.assessment_id "
            "LEFT JOIN subjects s ON s.id=a.subject_id "
            "WHERE g.student_id=? AND g.workflow='published' AND g.state='graded' "
            "AND g.score IS NOT NULL "
        )
        args: list[Any] = [sid]
        if scope and scope.get('role') == 'teacher':
            ids = sorted(scope.get('teacher_classes') or [])
            if not ids:
                return []
            sql += f"AND a.class_id IN ({','.join('?' for _ in ids)}) "
            args.extend(ids)
        sql += "ORDER BY g.updated_at DESC, g.id DESC LIMIT 60"
        rows = [dict(r) for r in conn.execute(sql, args)]
        for r in rows:
            try:
                mx = float(r.get('max_score') or 0)
                sc = float(r.get('score')) if r.get('score') is not None else None
                pct = (sc / mx * 100.0) if sc is not None and mx > 0 else None
                letter, points = self.academic.grade_band(pct) if pct is not None else ('', None)
            except (TypeError, ValueError):
                pct, letter, points = None, '', None
            r['percentage'] = round(pct, 1) if pct is not None else None
            r['letter_grade'] = letter
            r['grade_points'] = points
        return rows

    def _requests_for(self, actor: dict[str, Any], sid: str,
                      conn: sqlite3.Connection) -> list[dict[str, Any]]:
        role = self._role(actor)
        if role in ('admin', 'superadmin'):
            rows = list(conn.execute(
                "SELECT * FROM student_change_requests WHERE student_id=? "
                "ORDER BY created_at DESC, id DESC LIMIT 50", (sid,)))
        else:
            rows = list(conn.execute(
                "SELECT * FROM student_change_requests WHERE student_id=? "
                "AND requested_by_account_id=? ORDER BY created_at DESC, id DESC LIMIT 20",
                (sid, norm(actor.get('account_id')))))
        out = []
        for r in rows:
            item = dict(r)
            item['changes'] = parse_json(item.pop('changes_json', '{}'), {})
            out.append(item)
        return out

    def profile(self, actor: dict[str, Any], sid: str) -> dict[str, Any]:
        self.ensure_ready()
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        grants = self.grants(actor)
        caps = self.actor_capabilities(actor, grants)
        role = scope['role']
        conn = self._conn()
        try:
            guardians = [dict(r) for r in conn.execute(
                "SELECT * FROM student_guardians WHERE student_id=? "
                "ORDER BY CASE kind WHEN 'father' THEN 0 WHEN 'mother' THEN 1 ELSE 2 END, "
                "emergency_priority ASC, id", (sid,))]
            contacts = [dict(r) for r in conn.execute(
                "SELECT * FROM student_emergency_contacts WHERE student_id=? "
                "ORDER BY priority ASC, id", (sid,))]
            transport_row = conn.execute(
                "SELECT * FROM student_transportation WHERE student_id=?", (sid,)).fetchone()
            medical_row = conn.execute(
                "SELECT * FROM student_medical_records WHERE student_id=?", (sid,)).fetchone()
            docs = [dict(r) for r in conn.execute(
                "SELECT * FROM student_documents WHERE student_id=? ORDER BY uploaded_at DESC, id DESC",
                (sid,))]
            activities = [dict(r) for r in conn.execute(
                "SELECT * FROM student_activities WHERE student_id=? "
                "ORDER BY CASE WHEN start_date='' THEN 1 ELSE 0 END, start_date DESC, id DESC",
                (sid,))]
            grades = self._grade_rows(conn, sid, scope)
            audit_rows = self._audit_list(actor, sid, limit=80, conn=conn) \
                if caps.get('canViewAudit') else []
            requests = self._requests_for(actor, sid, conn)
        finally:
            conn.close()
        try:
            store = self._store()
        except Exception:
            store = {'accounts': [], 'reset_tokens': {}}
        personal = {}
        if role in ('admin', 'superadmin'):
            personal = {f: base['profile'].get(f, '') for f in PROFILE_FIELDS}
        elif role == 'principal':
            personal = self._principal_personal(base, caps)
        elif role == 'teacher':
            personal = self._teacher_personal(base, caps)
        elif role == 'student':
            personal = self._student_personal(base)

        # Guardian/contact/transport restrictions are projected server-side.
        if not caps.get('canViewGuardianContact'):
            guardians_out = []
        else:
            guardians_out = [self._project_guardian(role, g) for g in guardians]
        if not caps.get('canViewEmergencyContacts'):
            contacts_out = []
        else:
            contacts_out = [self._project_contact(role, c) for c in contacts]
        transport_out = None
        if caps.get('canViewTransportation'):
            t = self._blank_transport()
            if transport_row:
                t.update({k: transport_row.get(k) for k in t})
            transport_out = t
        medical_out = None
        if caps.get('canViewMedical'):
            m = self._blank_medical()
            if medical_row:
                m.update({k: medical_row.get(k) for k in MEDICAL_FIELDS})
            medical_out = m
        elif caps.get('canViewEmergencyMedical'):
            medical_out = {
                'restricted': True,
                'emergency_medical_instructions': norm(
                    medical_row.get('emergency_medical_instructions')) if medical_row else '',
            }
        # Teacher academic visibility: Main Class + additional classes relevant
        # to that teacher, and published grades only from their assigned classes.
        if role == 'teacher':
            relevant = []
            for e in base['enrollments']:
                if e['class_id'] in scope['teacher_classes'] or (
                        base['mainClass'] and e['class_id'] == base['mainClass']['class_id']):
                    relevant.append(e)
            enrollment_out = relevant
        else:
            enrollment_out = list(base['enrollments'])
        academic = {
            'gpa': base['gpa'],
            'gpa_available': base['gpa'] is not None,
            'enrollments': enrollment_out,
            'recent_grades': grades,
            'attendance': {
                'available': False,
                'summary': None,
                'reason': 'The Attendance module is retired in NGIS. No attendance summary is stored for this student.',
            },
        }
        row = self._row_for(actor, scope, base, caps)
        # Profile page should carry name/photo context but not repeat the
        # internal key as a visible identifier.
        return {
            'student': row,
            'personal': personal,
            'academic': academic,
            'guardians': guardians_out,
            'emergency_contacts': contacts_out,
            'transportation': transport_out,
            'medical': medical_out,
            'documents': self._documents_projection(actor, base, docs, grants),
            'activities': self._project_activities(activities),
            'account': self._account_projection(actor, base, store),
            'audit_logs': audit_rows,
            'change_requests': requests,
            'permissions': caps,
            'restrictions': {
                'medical': not caps.get('canViewMedical'),
                'emergency_medical': not (caps.get('canViewMedical') or caps.get('canViewEmergencyMedical')),
                'guardians': not caps.get('canViewGuardianContact'),
                'emergency_contacts': not caps.get('canViewEmergencyContacts'),
                'transportation': not caps.get('canViewTransportation'),
                'documents': role == 'teacher',
                'identity_private': not caps.get('canViewSensitiveIdentity'),
                'audit': not caps.get('canViewAudit'),
                'account': role == 'teacher',
            },
            'version': base['version'],
        }

    @staticmethod
    def _project_activities(activities: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out = []
        for a in activities:
            out.append({
                'id': a.get('id'), 'category': a.get('category', 'activity'),
                'title': a.get('title', ''), 'organization': a.get('organization', ''),
                'role': a.get('role', ''), 'start_date': a.get('start_date', ''),
                'end_date': a.get('end_date', ''), 'description': a.get('description', ''),
                'achievement': a.get('achievement', ''), 'status': a.get('status', 'active'),
                'created_at': a.get('created_at', ''), 'updated_at': a.get('updated_at', ''),
            })
        return out

    # ── profile validation and persistence ─────────────────────────────
    def _normalize_profile(self, data: dict[str, Any], *, creating: bool = False) -> dict[str, Any]:
        out = {f: norm(data.get(f, '')) for f in PROFILE_FIELDS}
        if creating and not out['first_name'] and not out['last_name'] and out['full_name']:
            out['first_name'], out['middle_name'], out['last_name'] = split_full_name(out['full_name'])
        if not out['full_name']:
            out['full_name'] = ' '.join(x for x in (
                out['first_name'], out['middle_name'], out['last_name']) if x).strip()
        elif (out['first_name'] or out['last_name']) and not out['middle_name']:
            # A manually supplied full name must stay consistent with its parts.
            computed = ' '.join(x for x in (
                out['first_name'], out['middle_name'], out['last_name']) if x).strip()
            if computed:
                out['full_name'] = computed
        out['gender'] = canonical_gender(out['gender'])
        for key in ('title', 'admission_type', 'enrollment_status', 'scholarship_status',
                    'document_verification_status'):
            out[key] = out[key].lower()
        out['enrollment_status'] = out['enrollment_status'] or 'active'
        if creating and (not out['first_name'] or not out['last_name']):
            raise SISError('INVALID_NAME', 'First name and last name are required.', 400)
        if not out['full_name']:
            raise SISError('INVALID_NAME', 'Enter the student’s full name.', 400)
        if len(out['full_name']) > 200 or any(len(out[f]) > 120 for f in ('first_name', 'middle_name', 'last_name')):
            raise SISError('INVALID_NAME', 'Name fields are too long.', 400)
        if out['gender'] not in GENDERS:
            raise SISError('INVALID_GENDER', 'Choose a valid gender value.', 400)
        if out['title'] not in TITLES:
            raise SISError('INVALID_TITLE', 'Choose a valid title.', 400)
        if out['admission_type'] not in ADMISSION_TYPES:
            raise SISError('INVALID_ADMISSION_TYPE', 'Choose New, Returning or Transfer for the admission type.', 400)
        if out['enrollment_status'] not in ENROLLMENT_STATUSES:
            raise SISError('INVALID_ENROLLMENT_STATUS', 'Choose a valid enrollment status.', 400)
        if out['scholarship_status'] not in SCHOLARSHIP_STATUSES:
            raise SISError('INVALID_SCHOLARSHIP_STATUS', 'Choose a valid scholarship status.', 400)
        if out['document_verification_status'] not in ('', 'pending', 'verified', 'needs_correction', 'rejected'):
            raise SISError('INVALID_DOCUMENT_STATUS', 'Choose a valid document verification status.', 400)
        for field in _DATE_FIELDS:
            if field in out and not valid_date(out[field]):
                raise SISError('INVALID_DATE', f'{field.replace("_", " ").title()} must use YYYY-MM-DD.', 400)
        for field in _EMAIL_FIELDS:
            if field in out and out[field] and not valid_email(out[field]):
                raise SISError('INVALID_EMAIL', f'{field.replace("_", " ").title()} is not a valid email address.', 400)
        for field in _PHONE_FIELDS:
            if field in out and out[field] and not _PHONE_RE.match(out[field]):
                raise SISError('INVALID_PHONE', f'{field.replace("_", " ").title()} contains unsupported characters.', 400)
        if out['scholarship_percentage']:
            try:
                pct = float(out['scholarship_percentage'])
            except ValueError:
                raise SISError('INVALID_SCHOLARSHIP_PERCENTAGE', 'Scholarship percentage must be a number from 0 to 100.', 400)
            if pct < 0 or pct > 100:
                raise SISError('INVALID_SCHOLARSHIP_PERCENTAGE', 'Scholarship percentage must be between 0 and 100.', 400)
            out['scholarship_percentage'] = str(int(pct)) if pct.is_integer() else str(pct)
        if out['date_of_birth']:
            try:
                if datetime.strptime(out['date_of_birth'], '%Y-%m-%d').date() > date.today():
                    raise SISError('INVALID_BIRTH_DATE', 'Date of birth cannot be in the future.', 400)
            except SISError:
                raise
            except ValueError:
                pass  # valid_date already handled
        # Structured campus validation is deferred to the caller where a
        # catalog object is available. Free-text administration fields remain
        # bounded but are not converted into enum restrictions.
        for field in ('admin_remarks', 'general_admin_notes', 'special_learning_support',
                      'current_address', 'permanent_address'):
            if len(out[field]) > 4000:
                raise SISError('FIELD_TOO_LONG', f'{field.replace("_", " ").title()} is too long.', 400)
        return out

    def _validate_teacher_refs(self, profile: dict[str, Any], catalog: dict[str, Any]) -> None:
        teacher_ids = {str(t.get('id')) for t in catalog['teachers']}
        for f in ('assigned_homeroom_teacher_id', 'assigned_academic_advisor_id'):
            v = norm(profile.get(f))
            if v and v not in teacher_ids:
                raise SISError('INVALID_TEACHER', f'{f.replace("_", " ").title()} is not a current staff record.', 400)

    def _validate_campus_value(self, value: str, catalog: dict[str, Any]) -> str:
        raw = norm(value)
        if not raw:
            return ''
        kv = campus_key(raw)
        if any(campus_key(name) == kv for name in catalog['campus_names']):
            for name in catalog['campus_names']:
                if campus_key(name) == kv:
                    return name
            return raw
        # TK/Sensok are accepted legacy catalog labels for classes.
        if kv in {campus_key(c.get('campus')) for c in catalog['classes'].values()}:
            return raw
        raise SISError('INVALID_CAMPUS', f'Campus "{raw}" is not in the campus catalog.', 400)

    def _validate_class_scope(self, actor: dict[str, Any], scope: dict[str, Any],
                              cls: dict[str, Any], catalog: dict[str, Any]) -> None:
        meta = self._class_meta(str(cls.get('id')), catalog)
        if scope['role'] == 'superadmin':
            return
        if scope['role'] != 'admin':
            raise SISError('FORBIDDEN', 'Only authorized administrators may manage official enrollments.', 403)
        if scope['deny']:
            raise SISError('OUT_OF_SCOPE', 'Your account has no active administrative scope.', 403)
        if not scope['global'] and scope['campuses'] and meta['campus_key'] not in scope['campuses']:
            raise SISError('OUT_OF_SCOPE', 'That class belongs to a campus outside your administrative scope.', 403)
        if scope['department_ids'] and meta['department_id'] not in scope['department_ids']:
            raise SISError('OUT_OF_SCOPE', 'That class belongs to a department outside your administrative scope.', 403)

    def _insert_profile_row(self, conn: sqlite3.Connection, sid: str, data: dict[str, Any],
                            actor: dict[str, Any], now: str) -> None:
        cols = ['student_id'] + list(PROFILE_FIELDS) + [
            'created_at', 'updated_at', 'created_by', 'updated_by', 'version']
        vals = [sid] + [norm(data.get(f)) for f in PROFILE_FIELDS] + [
            now, now, norm(actor.get('email') or actor.get('id')), norm(actor.get('email') or actor.get('id')), 1]
        conn.execute(
            f"INSERT INTO student_profiles ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",
            vals)

    def _find_duplicate(self, conn: sqlite3.Connection, full_name: str, *,
                        dob: str = '', email: str = '', main_class_id: str = '',
                        exclude_sid: str = '') -> dict[str, Any] | None:
        target = norm_name(full_name)
        if not target:
            return None
        rows = conn.execute(
            "SELECT student_id, full_name, date_of_birth, student_email, personal_email "
            "FROM student_profiles WHERE student_id<>?", (exclude_sid or '',)).fetchall()
        for r in rows:
            if norm_name(r['full_name']) != target:
                continue
            if dob and norm(r['date_of_birth']) == dob:
                return {'reason': 'name and date of birth', 'student_id': r['student_id']}
            if email and email.lower() in {
                    norm(r['student_email']).lower(), norm(r['personal_email']).lower()} - {''}:
                return {'reason': 'name and email', 'student_id': r['student_id']}
            if main_class_id:
                same_class = conn.execute(
                    "SELECT 1 FROM enrollments WHERE student_id=? AND class_id=? "
                    "AND lower(status)='active'", (r['student_id'], main_class_id)).fetchone()
                if same_class:
                    return {'reason': 'name and active class', 'student_id': r['student_id']}
        if email:
            for r in conn.execute(
                    "SELECT student_id FROM student_profiles WHERE lower(student_email)=? "
                    "OR lower(personal_email)=? LIMIT 1", (email.lower(), email.lower())):
                if r['student_id'] != exclude_sid:
                    return {'reason': 'email address', 'student_id': r['student_id']}
        return None

    def _legacy_student_for(self, base: dict[str, Any], catalog: dict[str, Any]) -> dict[str, Any]:
        profile = base['profile']
        main = base.get('mainClass')
        enrollments = []
        for e in base['enrollments']:
            enrollments.append({
                'academic_year': e['academic_year_id'].replace('ay-', ''),
                'academic_year_id': e['academic_year_id'],
                'class_id': e['class_id'], 'class': e['class_short'] or e['class_name'],
                'grade': e['grade'], 'department': e['department'],
                'department_id': e['department_id'], 'status': e['status'],
            })
        d = {
            'id': base['id'], 'name': profile.get('full_name', ''),
            'gender': GENDERS_LEGACY.get(profile.get('gender', ''), ''),
            'grade': base.get('grade', ''), 'class': (main or {}).get('class_short') or (main or {}).get('class_name') or '',
            'gpa': base.get('gpa') if base.get('gpa') is not None else None,
            'status': profile.get('enrollment_status') or 'active',
            'parentName': '', 'parentEmail': '', 'parentPhone': '',
            'advisor': norm(profile.get('assigned_academic_advisor_id')),
            'campus': base.get('campus', ''),
            'department': base.get('department', ''),
            'academic_year': base.get('academic_year', ''),
            'phone': profile.get('primary_phone', ''),
            'khmerName': profile.get('khmer_name', ''),
            'dob': profile.get('date_of_birth', ''),
            'studentEmail': profile.get('student_email', ''),
            'enrollments': enrollments,
        }
        # Preserve compatibility fields from an existing legacy row that the
        # new canonical model does not own (e.g. older integrations).
        for k, v in (base.get('legacy') or {}).items():
            if k not in d and k not in ('attendance',):
                d[k] = v
        if profile.get('photo_document_id'):
            d['avatarDocumentId'] = profile['photo_document_id']
        return {k: v for k, v in d.items() if v not in ('', None) or k in (
            'id', 'name', 'gender', 'grade', 'class', 'status', 'enrollments')}

    def _sync_legacy(self, sid: str) -> None:
        """Project the canonical record into the legacy roster read model."""
        try:
            bases = self._universe([sid])
            base = bases.get(sid)
            if not base:
                return
            legacy = self._legacy_student_for(base, self.catalog())
            db = self.db
            students = db.setdefault('students', [])
            found = False
            for i, s in enumerate(students):
                if str(s.get('id')) == sid:
                    students[i] = legacy
                    found = True
                    break
            if not found:
                students.append(legacy)
            self._persist_legacy_students(students)
            self._sync_account_scope(sid)
        except Exception:
            # Canonical writes must not be rolled back because a compatibility
            # projection file was temporarily locked.  The DB remains the source
            # of truth and a later write/read can rebuild the projection.
            pass

    def _persist_legacy_students(self, students: list[dict[str, Any]]) -> None:
        path = self.data_dir / 'students_overlay.json'
        tmp = path.with_suffix('.json.tmp-' + uuid.uuid4().hex[:8])
        try:
            tmp.write_text(json.dumps(students, indent=2, ensure_ascii=False), encoding='utf-8')
            os.replace(tmp, path)
        except OSError:
            try:
                path.write_text(json.dumps(students, indent=2, ensure_ascii=False), encoding='utf-8')
            finally:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass

    def _remove_legacy(self, sid: str) -> None:
        students = self.db.get('students', [])
        students[:] = [s for s in students if str(s.get('id')) != sid]
        self._persist_legacy_students(students)

    def _new_student_id(self, conn: sqlite3.Connection) -> str:
        legacy_ids = {str(s.get('id')) for s in self.db.get('students', [])}
        for _ in range(20):
            sid = new_key('SID')
            if (sid not in legacy_ids
                    and not conn.execute('SELECT 1 FROM student_profiles WHERE student_id=?', (sid,)).fetchone()):
                return sid
        raise SISError('ID_GENERATION_FAILED', 'A unique student key could not be generated. Retry registration.', 500)

    # ── create / update ────────────────────────────────────────────────
    def create_student(self, actor: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
        self.ensure_ready()
        if self._role(actor) not in ('admin', 'superadmin'):
            raise SISError('FORBIDDEN', 'Only authorized administrators may register students.', 403)
        db = self.db
        catalog = self.catalog(db)
        scope = self._scope(actor, catalog)
        if scope['deny']:
            raise SISError('OUT_OF_SCOPE', 'Your account has no active administrative scope.', 403)
        raw = payload.get('profile') if isinstance(payload.get('profile'), dict) else payload
        # Support the documented flat API shape and a nested profile shape.
        profile_data = {f: raw.get(f, '') for f in PROFILE_FIELDS}
        for f in ('campus', 'department', 'academic_year', 'grade'):
            if f in payload:
                profile_data[f] = payload[f]
        for f in PROFILE_FIELDS:
            if f in payload:
                profile_data[f] = payload[f]
        profile_data = self._normalize_profile(profile_data, creating=True)
        self._validate_teacher_refs(profile_data, catalog)
        if profile_data['campus']:
            profile_data['campus'] = self._validate_campus_value(profile_data['campus'], catalog)

        raw_enrs = payload.get('enrollments') or []
        if not isinstance(raw_enrs, list):
            raise SISError('INVALID_ENROLLMENT', 'Enrollments must be a list.', 400)
        main_class_id = norm(payload.get('main_class_id'))
        enrollments: list[dict[str, Any]] = []
        seen_enr: set[tuple[str, str]] = set()
        main_years: set[str] = set()
        current_y = catalog['current_year_id']
        for item in raw_enrs:
            if not isinstance(item, dict):
                raise SISError('INVALID_ENROLLMENT', 'Each enrollment must be an object.', 400)
            cid = norm(item.get('class_id') or item.get('classId'))
            if cid not in catalog['classes']:
                raise SISError('INVALID_CLASS', 'Choose a class from the class catalog.', 400)
            cls = catalog['classes'][cid]
            year_id = self._resolve_year(
                item.get('academic_year_id') or item.get('academic_year') or current_y, catalog)
            if not year_id:
                raise SISError('INVALID_ACADEMIC_YEAR', 'Choose a configured academic year.', 400)
            status = norm(item.get('status') or 'active').lower()
            if status not in ENROLLMENT_ROW_STATUSES:
                raise SISError('INVALID_ENROLLMENT_STATUS', 'Choose a valid enrollment status.', 400)
            key = (year_id, cid)
            if key in seen_enr:
                raise SISError('DUPLICATE_ENROLLMENT', 'A class can appear only once per academic year.', 400)
            seen_enr.add(key)
            is_main = bool(item.get('is_main') or item.get('isMain')) or cid == main_class_id
            if is_main:
                if status != 'active':
                    raise SISError('MAIN_CLASS_MUST_BE_ACTIVE', 'The Main Class must be an active enrollment.', 400)
                if year_id in main_years:
                    raise SISError('MULTIPLE_MAIN_CLASSES', 'Only one Main Class is allowed per academic year.', 400)
                main_years.add(year_id)
            self._validate_class_scope(actor, scope, cls, catalog)
            for f in ('enrolled_on', 'completion_date'):
                if norm(item.get(f)) and not valid_date(norm(item.get(f))):
                    raise SISError('INVALID_ENROLLMENT_DATE', f'{f.replace("_", " ").title()} must use YYYY-MM-DD.', 400)
            enrollments.append({
                'class_id': cid, 'academic_year_id': year_id, 'status': status,
                'is_main': is_main,
                'department_id': self._class_department(cls, catalog).get('id', ''),
                'grade': ('Grade ' + str(cls.get('grade', ''))).strip() if cls.get('grade') else '',
                'enrolled_on': norm(item.get('enrolled_on')),
                'completion_date': norm(item.get('completion_date')),
                'promotion_status': norm(item.get('promotion_status')),
                'academic_result': norm(item.get('academic_result')),
                'transfer_reason': norm(item.get('transfer_reason')),
                'remarks': norm(item.get('remarks')),
                'homeroom_teacher_id': norm(item.get('homeroom_teacher_id')),
            })
        main_enr = next((e for e in enrollments if e['is_main'] and e['academic_year_id'] == current_y), None)
        if not main_enr:
            main_enr = next((e for e in enrollments if e['is_main']), None)
        if main_enr:
            cls = catalog['classes'][main_enr['class_id']]
            meta = self._class_meta(main_enr['class_id'], catalog)
            if profile_data['campus'] and campus_key(profile_data['campus']) != meta['campus_key']:
                raise SISError('CAMPUS_CLASS_MISMATCH', 'The chosen Main Class belongs to a different campus than the profile campus.', 400)
            profile_data['campus'] = meta['campus'] or profile_data['campus']
            profile_data['department'] = meta['department'] or profile_data['department']
            profile_data['grade'] = meta['grade'] or profile_data['grade']
            profile_data['academic_year'] = (
                catalog['year_by_id'].get(main_enr['academic_year_id'], {}).get('name') or profile_data['academic_year'])
            profile_data['main_class'] = meta['name']
        # A campus-provided profile without a class must be inside the actor scope.
        if profile_data['campus'] and not scope['global'] and scope['campuses']:
            if campus_key(profile_data['campus']) not in scope['campuses']:
                raise SISError('OUT_OF_SCOPE', 'The selected campus is outside your administrative scope.', 403)
        if not profile_data['campus'] and not enrollments and scope['role'] != 'superadmin' and not scope['global'] and scope['campuses']:
            raise SISError('CAMPUS_REQUIRED', 'Choose a campus within your administrative scope.', 400)

        account_req = payload.get('account') if isinstance(payload.get('account'), dict) else {}
        if not account_req and payload.get('create_account'):
            account_req = {
                'create': True,
                'username': payload.get('username'),
                'email': payload.get('login_email') or payload.get('student_email'),
                'initial_password': payload.get('initial_password') or payload.get('temporary_password'),
                'activation': payload.get('activation', 'token'),
            }
        create_account = bool(account_req.get('create')) if account_req else False
        if create_account:
            self._preflight_account(account_req, profile_data['full_name'])
        # Parse nested collections.  They are validated in the same operation
        # before the first write so an invalid child never leaves a partial row.
        guardians = payload.get('guardians') or []
        contacts = payload.get('emergency_contacts') or []
        activities = payload.get('activities') or []
        transportation = payload.get('transportation') if isinstance(payload.get('transportation'), dict) else None
        medical = payload.get('medical') if isinstance(payload.get('medical'), dict) else None
        if not isinstance(guardians, list) or not isinstance(contacts, list) or not isinstance(activities, list):
            raise SISError('INVALID_COLLECTION', 'Guardians, emergency contacts and activities must be lists.', 400)

        with self.academic._LOCK:
            account_result = None
            sid = ''
            try:
                with self._transaction() as conn:
                    sid = self._new_student_id(conn)
                    dup = self._find_duplicate(
                        conn, profile_data['full_name'],
                        dob=profile_data['date_of_birth'],
                        email=profile_data['student_email'] or profile_data['personal_email'],
                        main_class_id=main_enr['class_id'] if main_enr else '')
                    if dup:
                        raise SISError(
                            'DUPLICATE_STUDENT',
                            'A likely duplicate student already exists (matched by name and '
                            + dup['reason'] + '). Review the existing record before creating a new one.',
                            409, {'matchReason': dup['reason']})
                    now = now_iso()
                    self._insert_profile_row(conn, sid, profile_data, actor, now)
                    for e in enrollments:
                        self._insert_enrollment(
                            conn, actor, sid, e['class_id'], e['academic_year_id'],
                            status=e['status'], fields=e, is_main=e['is_main'],
                            audit=False, now=now)
                    for g in guardians:
                        self._validate_guardian(g)
                        self._insert_guardian(conn, sid, g, actor, audit=False, now=now)
                    for c in contacts:
                        self._validate_emergency(c)
                        self._insert_contact(conn, sid, c, actor, audit=False, now=now)
                    if transportation:
                        self._validate_transport(transportation)
                        self._upsert_transport(conn, sid, transportation, actor, audit=False, now=now)
                    if medical:
                        self._validate_medical(medical)
                        self._upsert_medical(conn, sid, medical, actor, audit=False, now=now)
                    for a in activities:
                        self._validate_activity(a)
                        self._insert_activity(conn, sid, a, actor, audit=False, now=now)
                    # Recompute the academic projection columns from any main
                    # enrollment after insert (create affected all years).
                    self._refresh_profile_main(conn, sid, catalog)
                    self._audit(conn, actor, sid, 'student_created',
                                reason='Student registered',
                                source=actor.get('source_portal') or 'admin',
                                extra={'enrollmentCount': len(enrollments),
                                       'hasAccountRequested': create_account})
                # The canonical SQLite state is committed.  Update the
                # compatibility roster, then create the login account.
                self._sync_legacy(sid)
                base = self._base_for(actor, sid, catalog=catalog, scope=scope)
                if create_account:
                    try:
                        account_result = self._create_account(actor, sid, account_req, base=base, catalog=catalog)
                    except SISError as exc:
                        self._rollback_new_student(sid)
                        raise SISError(
                            'ACCOUNT_CREATION_FAILED',
                            'The student login could not be created, so registration was rolled back. '
                            + exc.message, exc.status or 400,
                            {'accountError': exc.code})
                    except Exception as exc:
                        self._rollback_new_student(sid)
                        raise SISError(
                            'ACCOUNT_CREATION_FAILED',
                            'The student login could not be created, so registration was rolled back. '
                            'Retry or register without an account.', 500, {'accountError': type(exc).__name__})
                result = self.profile(actor, sid)
                result['provisioning'] = account_result
                return result
            except SISError:
                raise
            except sqlite3.IntegrityError as exc:
                raise SISError('STUDENT_CREATE_CONFLICT', 'A student record conflict occurred. Review the form and retry.', 409,
                               {'constraint': str(exc)})

    def _rollback_new_student(self, sid: str) -> None:
        """Compensate a failed registration.  Only records created in this same
        operation (no pre-existing history) are removed."""
        try:
            with self._transaction() as conn:
                conn.execute('DELETE FROM student_main_classes WHERE student_id=?', (sid,))
                conn.execute('DELETE FROM enrollments WHERE student_id=?', (sid,))
                conn.execute('DELETE FROM audit_events WHERE entity_type=? AND entity_id=?', ('student', sid))
                conn.execute('DELETE FROM student_profiles WHERE student_id=?', (sid,))
            self._remove_legacy(sid)
        except Exception:
            pass

    def _refresh_profile_main(self, conn: sqlite3.Connection, sid: str,
                              catalog: dict[str, Any]) -> None:
        current_year = catalog['current_year_id']
        row = conn.execute(
            "SELECT e.class_id FROM student_main_classes m JOIN enrollments e "
            "ON e.student_id=m.student_id AND e.academic_year_id=m.academic_year_id "
            "AND e.class_id=m.class_id WHERE m.student_id=? AND m.academic_year_id=? "
            "AND lower(e.status)='active' LIMIT 1", (sid, current_year)).fetchone()
        if row:
            meta = self._class_meta(row['class_id'], catalog)
            year_name = catalog['year_by_id'].get(current_year, {}).get('name', '')
            conn.execute(
                "UPDATE student_profiles SET campus=?, department=?, grade=?, academic_year=?, "
                "main_class=? WHERE student_id=?",
                (meta['campus'], meta['department'], meta['grade'], year_name,
                 meta['name'], sid))
        else:
            conn.execute(
                "UPDATE student_profiles SET main_class='' WHERE student_id=?", (sid,))

    def update_student(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self._role(actor) not in ('admin', 'superadmin'):
            raise SISError('FORBIDDEN', 'Only authorized administrators may edit official student records.', 403)
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        changes_in = payload.get('changes') if isinstance(payload.get('changes'), dict) else payload
        reason = norm(payload.get('reason'))
        allowed = set(PATCHABLE_PROFILE_FIELDS) | {
            'first_name', 'middle_name', 'last_name', 'assigned_homeroom_teacher_id',
            'assigned_academic_advisor_id', 'enrollment_status', 'scholarship_status',
            'scholarship_percentage', 'document_verification_status', 'admin_remarks',
            'general_admin_notes', 'special_learning_support', 'student_email',
            'personal_email', 'primary_phone', 'secondary_phone',
        }
        provided = {f: changes_in[f] for f in allowed if f in changes_in}
        if not provided:
            raise SISError('NO_CHANGES', 'No editable profile fields were supplied.', 400)
        current = {f: norm(base['profile'].get(f)) for f in PROFILE_FIELDS}
        merged = dict(current)
        for f in provided:
            merged[f] = norm(provided[f])
        merged = self._normalize_profile(merged, creating=False)
        self._validate_teacher_refs(merged, catalog)
        if 'date_of_birth' in provided and merged['date_of_birth'] and valid_date(merged['date_of_birth']):
            dup = self._find_duplicate(
                self._conn(), merged['full_name'], dob=merged['date_of_birth'],
                email=merged['student_email'] or merged['personal_email'], exclude_sid=sid)
            if dup:
                raise SISError('DUPLICATE_STUDENT', 'These changes match another student record. Review the existing record.', 409)
        version = payload.get('version', base['version'])
        if not isinstance(version, int):
            try:
                version = int(version)
            except (TypeError, ValueError):
                raise SISError('INVALID_VERSION', 'Refresh the record and try saving again.', 400)
        changes = self._diff_fields(current, merged, PROFILE_FIELDS)
        if not changes:
            raise SISError('NO_CHANGES', 'No student information changed.', 400)
        # full_name is a derived stored field; include it as a change for audit.
        if current['full_name'] != merged['full_name'] and not any(c['field'] == 'full_name' for c in changes):
            changes.append({'field': 'full_name', 'previous': current['full_name'], 'new': merged['full_name']})
        with self.academic._LOCK:
            with self._transaction() as conn:
                sets = ', '.join(f'{f}=?' for f in PROFILE_FIELDS)
                vals = [merged[f] for f in PROFILE_FIELDS] + [
                    norm(actor.get('email') or actor.get('id')), now_iso(), version + 1, sid, version]
                cur = conn.execute(
                    f"UPDATE student_profiles SET {sets}, updated_by=?, updated_at=?, "
                    "version=version+1 WHERE student_id=? AND version=?", vals)
                if cur.rowcount != 1:
                    raise SISError('STALE_STUDENT', 'This record changed since you opened it. Reload before saving.', 409)
                self._audit(conn, actor, sid, 'student_profile_updated', changes=changes,
                            reason=reason, source=actor.get('source_portal') or 'admin')
            self._sync_legacy(sid)
            self._sync_account_identity(sid, merged['full_name'])
        return self.profile(actor, sid)

    def set_archive_state(self, actor: dict[str, Any], sid: str, payload: dict[str, Any],
                          *, restore: bool = False) -> dict[str, Any]:
        self._require_admin(
            actor, 'Only authorized administrators may restore student records.' if restore
            else 'Only authorized administrators may archive student records.')
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        current = norm(base['profile'].get('enrollment_status')) or 'active'
        reason = norm(payload.get('reason'))
        if not reason:
            raise SISError('REASON_REQUIRED',
                           'Enter a reason for restoring the student record.' if restore
                           else 'Enter a reason for archiving the student record.', 400)
        if restore:
            if current != 'archived':
                raise SISError('NOT_ARCHIVED', 'This student record is not archived.', 400)
            new_status = norm(payload.get('status') or 'active').lower()
            if new_status not in ENROLLMENT_STATUSES or new_status == 'archived':
                raise SISError('INVALID_ENROLLMENT_STATUS', 'Choose a status to restore this student to.', 400)
            action = 'student_restored'
        else:
            if current == 'archived':
                raise SISError('ALREADY_ARCHIVED', 'This student record is already archived.', 400)
            new_status = 'archived'
            action = 'student_archived'
        with self.academic._LOCK:
            with self._transaction() as conn:
                new_version = int(base['version']) + 1
                conn.execute(
                    "UPDATE student_profiles SET enrollment_status=?, updated_by=?, updated_at=?, "
                    "version=version+1 WHERE student_id=? AND version=?",
                    (new_status, norm(actor.get('email') or actor.get('id')), now_iso(), sid, base['version']))
                self._audit(conn, actor, sid, action,
                            changes=[{'field': 'enrollment_status', 'previous': current, 'new': new_status}],
                            reason=reason, source=actor.get('source_portal') or 'admin')
            self._sync_legacy(sid)
        return self.profile(actor, sid)

    def _sync_account_identity(self, sid: str, full_name: str) -> None:
        try:
            store = self._store()
            changed = False
            for a in store.get('accounts', []):
                if a.get('person_type') == 'student' and str(a.get('person_id')) == str(sid):
                    if a.get('name') != full_name:
                        a['name'] = full_name
                        changed = True
            if changed:
                self._save_store(store)
        except Exception:
            pass

    def _sync_account_scope(self, sid: str) -> None:
        """Keep an existing linked login's scope aligned to the canonical record."""
        try:
            bases = self._universe([sid])
            base = bases.get(sid)
            if not base:
                return
            store = self._store()
            main = base.get('mainClass') or {}
            changed = False
            for a in store.get('accounts', []):
                if a.get('person_type') == 'student' and str(a.get('person_id')) == str(sid):
                    desired = {
                        'name': norm(base['profile'].get('full_name')),
                        'campus': base.get('campus') or a.get('campus') or '',
                        'department': base.get('department') or '',
                        'assignment': main.get('class_short') or main.get('class_name') or a.get('assignment') or '',
                    }
                    for k, v in desired.items():
                        if v and a.get(k) != v:
                            a[k] = v
                            changed = True
                    # Snapshot class scope for consumer UIs; authorization still
                    # resolves active enrollments live and never trusts this.
                    snap = sorted({e['class_id'] for e in base['enrollments'] if e['is_active']})
                    if a.get('class_ids') != snap:
                        a['class_ids'] = snap
                        changed = True
            if changed:
                self._save_store(store)
        except Exception:
            pass

    # ── student login account creation / linkage ───────────────────────
    def _generate_username(self, full_name: str, accounts: list[dict[str, Any]]) -> str:
        parts = [re.sub(r'[^a-z0-9]', '', p.lower()) for p in norm(full_name).split()]
        parts = [p for p in parts if p]
        base = '.'.join([parts[0], parts[-1]]) if len(parts) >= 2 else (parts[0] if parts else 'student')
        base = re.sub(r'[^a-z0-9._-]', '', base)[:28] or 'student'
        base = base.lstrip('._-') or 'student'
        taken = {str(a.get('username') or '').lower() for a in accounts}
        candidate = base
        counter = 1
        while candidate in taken or not _USERNAME_RE.match(candidate):
            suffix = str(counter)
            candidate = base[:max(3, 36 - len(suffix))] + suffix
            counter += 1
        return candidate

    def _preflight_account(self, account_req: dict[str, Any], full_name: str = '') -> None:
        store = self._store()
        accounts = store.get('accounts', [])
        username = norm(account_req.get('username') or account_req.get('student_username')).lower()
        if not username:
            username = self._generate_username(full_name or account_req.get('full_name') or '', accounts)
        if not _USERNAME_RE.match(username):
            raise SISError('INVALID_USERNAME',
                           'Username must be 3–40 characters: lowercase letters, digits, dot, dash or underscore.', 400)
        if any(str(a.get('username') or '').lower() == username for a in accounts):
            raise SISError('USERNAME_TAKEN', 'That username is already in use. Choose another login username.', 409)
        email = norm(account_req.get('email') or account_req.get('login_email')).lower()
        if not email:
            email = username if '@' in username else f'{username}@ngis.edu.kh'
        if not valid_email(email):
            raise SISError('INVALID_LOGIN_EMAIL', 'Enter a valid login email address.', 400)
        if any(str(a.get('email') or '').lower() == email or str(a.get('username') or '').lower() == email
               for a in accounts if str(a.get('email') or '').lower() != '' or str(a.get('username') or '').lower() == email):
            raise SISError('LOGIN_EMAIL_TAKEN', 'That login email is already in use. Choose another email address.', 409)
        password = norm(account_req.get('initial_password') or account_req.get('temporary_password') or account_req.get('password'))
        if password:
            if len(password) < 8 or not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
                raise SISError('WEAK_PASSWORD', 'Initial password must be at least 8 characters and contain a letter and a number.', 400)
        activation = 'token'
        if password:
            activation = 'password'
        elif norm(account_req.get('activation')).lower() in ('token', 'invite', 'invitation'):
            activation = 'token'
        account_req.update({
            'username': username, 'email': email, 'activation': activation,
        })

    def _create_account(self, actor: dict[str, Any], sid: str, account_req: dict[str, Any],
                        *, base: dict[str, Any] | None = None,
                        catalog: dict[str, Any] | None = None) -> dict[str, Any]:
        from user_management_api import _provision_one, _audit as _store_audit
        catalog = catalog or self.catalog()
        base = base or self._base_for(actor, sid, catalog=catalog)
        self._preflight_account(account_req, base['profile'].get('full_name', ''))
        store = self._store()
        accounts = store.get('accounts', [])
        linked = next((a for a in accounts if a.get('person_type') == 'student'
                       and str(a.get('person_id')) == sid), None)
        if linked:
            raise SISError('ACCOUNT_EXISTS', 'This student already has a linked login account.', 409)
        if any(str(a.get('username') or '').lower() == account_req['username'] for a in accounts):
            raise SISError('USERNAME_TAKEN', 'That username is already in use.', 409)
        main = base.get('mainClass') or {}
        payload = {
            'person_type': 'student', 'person_id': sid,
            'username': account_req['username'], 'email': account_req['email'],
            'campus': base.get('campus') or '', 'department': base.get('department') or '',
            'assignment': main.get('class_short') or main.get('class_name') or '',
            'activation': account_req.get('activation', 'token'),
            'temporary_password': norm(
                account_req.get('initial_password') or account_req.get('temporary_password')
                or account_req.get('password')),
        }
        actor_email = norm(actor.get('email') or actor.get('account_username') or actor.get('id'))
        result, status = _provision_one(payload, actor_email, store=store)
        if status != 201:
            raise SISError('ACCOUNT_CREATION_FAILED',
                           result.get('error') or 'The student login could not be created.', status or 400)
        try:
            self._save_store(store)
        except Exception:
            # Compensate both stores if the account store could not be written.
            account_id = result.get('account_id')
            store['accounts'] = [a for a in store.get('accounts', []) if a.get('id') != account_id]
            store['reset_tokens'] = {
                k: v for k, v in (store.get('reset_tokens') or {}).items()
                if v.get('account_id') != account_id
            }
            try:
                self._save_store(store)
            except Exception:
                pass
            raise SISError('ACCOUNT_SAVE_FAILED',
                           'The student login could not be saved. The registration was rolled back.', 500)
        try:
            _store_audit(store, actor_email, 'student_account_created',
                         target=result.get('account_id'), target_name=base['profile'].get('full_name', ''),
                         scope=base.get('campus', ''),
                         details={'person_type': 'student', 'person_id': sid,
                                  'username': account_req['username'],
                                  'source': 'student_information_management'})
            self._save_store(store)
        except Exception:
            pass
        with self.academic._LOCK:
            with self._transaction() as conn:
                self._audit(conn, actor, sid, 'student_account_created',
                            changes=[{'field': 'account', 'previous': None, 'new': {
                                'account_id': result.get('account_id'),
                                'username': account_req['username'],
                                'status': result.get('status'),
                                'activation': account_req.get('activation'),
                            }}],
                            reason='Student login account created and linked',
                            source=actor.get('source_portal') or 'admin',
                            extra={'accountId': result.get('account_id')})
        # Keep the once-only secret material only in the create response.
        response = dict(result)
        response.update({'username': account_req['username'], 'email': account_req['email'],
                         'secretsReturnedOnce': bool(
                             response.get('activation_token') or response.get('temporary_password'))})
        return response

    def create_account(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may create student login accounts.')
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        req = dict(payload)
        req['create'] = True
        result = self._create_account(actor, sid, req, base=base, catalog=catalog)
        return {'provisioning': result, 'profile': self.profile(actor, sid)}

    def link_account(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may link student login accounts.')
        catalog = self.catalog()
        base = self._base_for(actor, sid, catalog=catalog)
        store = self._store()
        ident = norm(payload.get('account_id') or payload.get('username') or payload.get('email')).lower()
        if not ident:
            raise SISError('ACCOUNT_REQUIRED', 'Enter the existing login account id, username or email.', 400)
        account = next((a for a in store.get('accounts', [])
                        if str(a.get('id') or '').lower() == ident
                        or str(a.get('username') or '').lower() == ident
                        or str(a.get('email') or '').lower() == ident), None)
        if not account:
            raise SISError('ACCOUNT_NOT_FOUND', 'That login account could not be found.', 404)
        if str(account.get('person_type') or '').lower() != 'student':
            raise SISError('ACCOUNT_ROLE_MISMATCH', 'Only a student login account can be linked to a student record.', 400)
        old_pid = str(account.get('person_id') or '')
        if old_pid == str(sid):
            raise SISError('ACCOUNT_ALREADY_LINKED', 'That login account is already linked to this student.', 409)
        if old_pid:
            known = {s.get('id') for s in self.db.get('students', [])}
            try:
                known |= {r['student_id'] for r in self.academic.query('SELECT student_id FROM student_profiles')}
            except Exception:
                pass
            if old_pid in known:
                raise SISError('ACCOUNT_LINKED_ELSEWHERE',
                               'That login account is already linked to another student. Unlink it there first.', 409)
        old = {k: account.get(k) for k in ('person_id', 'name', 'campus', 'department', 'assignment', 'identity_source', 'class_ids')}
        main = base.get('mainClass') or {}
        account.update({
            'person_id': sid, 'name': base['profile'].get('full_name', ''),
            'person_type': 'student', 'role': 'STUDENT',
            'campus': base.get('campus') or account.get('campus') or '',
            'department': base.get('department') or '',
            'assignment': main.get('class_short') or main.get('class_name') or account.get('assignment') or '',
            'identity_source': 'person',
            'class_ids': sorted({e['class_id'] for e in base['enrollments'] if e['is_active']}),
        })
        try:
            self._save_store(store)
        except Exception:
            account.update(old)
            raise SISError('ACCOUNT_SAVE_FAILED', 'The account link could not be saved.', 500)
        with self.academic._LOCK:
            with self._transaction() as conn:
                self._audit(conn, actor, sid, 'student_account_linked',
                            changes=[{'field': 'account', 'previous': old,
                                      'new': {k: account.get(k) for k in old}}],
                            reason='Existing login account linked to student',
                            source=actor.get('source_portal') or 'admin',
                            extra={'accountId': account.get('id')})
        return self.profile(actor, sid)

    # ── student self-service and reviewed change requests ──────────────
    def _require_self_student(self, actor: dict[str, Any], sid: str) -> None:
        if self._role(actor) != 'student' or str(actor.get('id')) != str(sid):
            raise SISError('FORBIDDEN', 'You can change only your own permitted student information.', 403)

    def self_update(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.ensure_ready()
        self._require_self_student(actor, sid)
        catalog = self.catalog()
        base = self._base_for(actor, sid, catalog=catalog)
        changes_in = payload.get('changes') if isinstance(payload.get('changes'), dict) else payload
        keys = {k for k in changes_in if k not in ('reason', 'version')}
        if not keys:
            raise SISError('NO_CHANGES', 'No self-service fields were supplied.', 400)
        disallowed = keys - set(STUDENT_SELF_FIELDS)
        if disallowed:
            raise SISError(
                'OFFICIAL_FIELD_REQUIRES_REQUEST',
                'That field is an official student record field. Submit a correction request for administrator review instead.',
                403, {'fields': sorted(disallowed)})
        current = {f: norm(base['profile'].get(f)) for f in PROFILE_FIELDS}
        merged = dict(current)
        for k in keys:
            merged[k] = norm(changes_in[k])
        merged = self._normalize_profile(merged, creating=False)
        changes = self._diff_fields(current, merged, PROFILE_FIELDS)
        if not changes:
            raise SISError('NO_CHANGES', 'No permitted details changed.', 400)
        version = payload.get('version', base['version'])
        try:
            version = int(version)
        except (TypeError, ValueError):
            raise SISError('INVALID_VERSION', 'Reload your profile and try again.', 400)
        with self.academic._LOCK:
            with self._transaction() as conn:
                vals = [merged[f] for f in PROFILE_FIELDS] + [
                    norm(actor.get('email') or actor.get('id')), now_iso(), version + 1, sid, version]
                cur = conn.execute(
                    'UPDATE student_profiles SET ' + ', '.join(f'{f}=?' for f in PROFILE_FIELDS)
                    + ', updated_by=?, updated_at=?, version=version+1 WHERE student_id=? AND version=?',
                    vals)
                if cur.rowcount != 1:
                    raise SISError('STALE_STUDENT', 'Your profile changed since it was opened. Reload before saving.', 409)
                self._audit(conn, actor, sid, 'student_self_updated', changes=changes,
                            reason=norm(payload.get('reason')) or 'Permitted self-service update',
                            source='student')
            self._sync_legacy(sid)
        return self.profile(actor, sid)

    def _serialize_request(self, row: dict[str, Any]) -> dict[str, Any]:
        item = dict(row)
        item['changes'] = parse_json(item.pop('changes_json', '{}'), {})
        return item

    def submit_change_request(self, actor: dict[str, Any], sid: str,
                              payload: dict[str, Any]) -> dict[str, Any]:
        self.ensure_ready()
        role = self._role(actor)
        if role == 'student':
            self._require_self_student(actor, sid)
            allowed = set(STUDENT_REQUEST_FIELDS)
        elif role in ('teacher', 'principal'):
            catalog = self.catalog()
            self._base_for(actor, sid, catalog=catalog)
            allowed = set(STAFF_REQUEST_FIELDS)
        else:
            raise SISError('FORBIDDEN', 'Administrators edit records directly. Other roles may submit correction requests.', 403)
        base = self._base_for(actor, sid)
        changes_in = payload.get('changes') if isinstance(payload.get('changes'), dict) else payload.get('changes') or {}
        if not isinstance(changes_in, dict) or not changes_in:
            raise SISError('CHANGES_REQUIRED', 'Provide at least one requested field change.', 400)
        reason = norm(payload.get('reason'))
        if not reason:
            raise SISError('REASON_REQUIRED', 'Explain why the correction is requested.', 400)
        rejected = set(changes_in) - allowed
        if rejected:
            raise SISError('FIELD_NOT_REQUESTABLE',
                           'One or more fields cannot be changed through this correction workflow.',
                           403, {'fields': sorted(rejected)})
        current = {f: norm(base['profile'].get(f)) for f in PROFILE_FIELDS}
        merged = dict(current)
        for k, v in changes_in.items():
            merged[k] = norm(v)
        merged = self._normalize_profile(merged, creating=False)
        proposed = {k: merged[k] for k in changes_in}
        request_changes = self._diff_fields(current, proposed, tuple(proposed.keys()))
        if not request_changes:
            raise SISError('NO_CHANGES', 'The requested values are already stored on the student record.', 400)
        rid = new_key('CHG')
        now = now_iso()
        proposed = {c['field']: c['new'] for c in request_changes}
        with self.academic._LOCK:
            with self._transaction() as conn:
                conn.execute(
                    "INSERT INTO student_change_requests(id,student_id,requested_by_account_id,"
                    "requested_by_name,requested_by_role,changes_json,reason,status,created_at,updated_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (rid, sid, norm(actor.get('account_id')), norm(actor.get('name')) or norm(actor.get('email')),
                     role, json.dumps(proposed, ensure_ascii=False), reason, 'pending', now, now))
                self._audit(conn, actor, sid, 'student_change_requested',
                            changes=request_changes, reason=reason,
                            request_id=rid, source=role,
                            extra={'requestId': rid})
        return {'request': {
            'id': rid, 'student_id': sid, 'requested_by_account_id': actor.get('account_id'),
            'requested_by_name': actor.get('name') or actor.get('email'),
            'requested_by_role': role, 'changes': proposed, 'reason': reason,
            'status': 'pending', 'created_at': now, 'updated_at': now,
        }}

    def list_change_requests(self, actor: dict[str, Any], *, status: str = '',
                             student_id: str = '', limit: int = 100) -> list[dict[str, Any]]:
        self.ensure_ready()
        role = self._role(actor)
        sql = "SELECT * FROM student_change_requests WHERE 1=1"
        args: list[Any] = []
        if role in ('admin', 'superadmin'):
            pass
        elif role == 'principal':
            sql += " AND requested_by_account_id=?"
            args.append(norm(actor.get('account_id')))
        else:
            sql += " AND requested_by_account_id=?"
            args.append(norm(actor.get('account_id')))
        if status:
            sql += " AND lower(status)=?"
            args.append(status.lower())
        if student_id:
            if role == 'student' and str(student_id) != str(actor.get('id')):
                raise SISError('FORBIDDEN', 'You can view only your own requests.', 403)
            sql += " AND student_id=?"
            args.append(norm(student_id))
        sql += " ORDER BY created_at DESC, id DESC LIMIT ?"
        args.append(max(1, min(int(limit or 100), 300)))
        conn = self._conn()
        try:
            rows = [self._serialize_request(dict(r)) for r in conn.execute(sql, args)]
        finally:
            conn.close()
        if role in ('admin', 'superadmin'):
            catalog = self.catalog()
            scope = self._scope(actor, catalog)
            if not scope['global'] or scope['department_ids'] or scope['campuses']:
                sids = sorted({r['student_id'] for r in rows})
                bases = self._universe(sids)
                rows = [r for r in rows if r['student_id'] in bases
                        and self._can_read_base(actor, scope, bases[r['student_id']])]
        elif role in ('student', 'teacher', 'principal'):
            # A requester can only see requests for a student they may read.
            for r in rows:
                try:
                    self._base_for(actor, r['student_id'])
                except SISError:
                    r['_outOfScope'] = True
            rows = [r for r in rows if not r.get('_outOfScope')]
        return rows

    def review_change_request(self, actor: dict[str, Any], rid: str,
                              payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may review student change requests.')
        action = norm(payload.get('action')).lower()
        if action not in ('approve', 'reject'):
            raise SISError('INVALID_REVIEW_ACTION', 'Choose Approve or Reject.', 400)
        note = norm(payload.get('note'))
        if action == 'reject' and not note:
            raise SISError('REVIEW_NOTE_REQUIRED', 'Add a reason for rejecting the request.', 400)
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        conn = self._conn()
        try:
            row = conn.execute('SELECT * FROM student_change_requests WHERE id=?', (rid,)).fetchone()
        finally:
            conn.close()
        if not row:
            raise SISError('REQUEST_NOT_FOUND', 'That change request could not be found.', 404)
        request = dict(row)
        base = self._base_for(actor, request['student_id'], catalog=catalog, scope=scope)
        if request.get('status') != 'pending':
            raise SISError('REQUEST_ALREADY_REVIEWED', 'This change request has already been reviewed.', 409)
        now = now_iso()
        actor_email = norm(actor.get('email') or actor.get('id'))
        if action == 'reject':
            with self.academic._LOCK:
                with self._transaction() as conn:
                    conn.execute(
                        "UPDATE student_change_requests SET status='rejected', reviewed_by=?, "
                        "reviewed_by_name=?, reviewed_at=?, review_note=?, updated_at=? "
                        "WHERE id=? AND status='pending'",
                        (actor_email, norm(actor.get('name')) or actor_email, now, note, now, rid))
                    self._audit(conn, actor, request['student_id'], 'student_change_request_rejected',
                                reason=note, request_id=rid, source=actor.get('source_portal') or 'admin',
                                extra={'requestId': rid})
            return {'request': self._serialize_request({
                **request, 'status': 'rejected', 'reviewed_by': actor_email,
                'reviewed_by_name': norm(actor.get('name')) or actor_email,
                'reviewed_at': now, 'review_note': note, 'updated_at': now})}
        proposed = parse_json(request.get('changes_json'), {})
        if not isinstance(proposed, dict) or not proposed:
            raise SISError('REQUEST_EMPTY', 'The change request has no requested values.', 400)
        requester_role = str(request.get('requested_by_role') or '').lower()
        allowed = set(STUDENT_REQUEST_FIELDS) if requester_role == 'student' else set(STAFF_REQUEST_FIELDS)
        if set(proposed) - allowed:
            raise SISError('FIELD_NOT_REQUESTABLE',
                           'The request contains a field that cannot be applied through this workflow.', 403)
        current = {f: norm(base['profile'].get(f)) for f in PROFILE_FIELDS}
        merged = dict(current)
        for k, v in proposed.items():
            merged[k] = norm(v)
        merged = self._normalize_profile(merged, creating=False)
        self._validate_teacher_refs(merged, catalog)
        requested_fields = tuple(proposed.keys())
        changes = self._diff_fields(current, merged, PROFILE_FIELDS)
        if not changes:
            raise SISError('NO_CHANGES', 'The requested values already match the current record.', 400)
        with self.academic._LOCK:
            with self._transaction() as conn:
                dup = self._find_duplicate(
                    conn, merged['full_name'], dob=merged['date_of_birth'],
                    email=merged['student_email'] or merged['personal_email'],
                    exclude_sid=request['student_id'])
                if dup:
                    raise SISError('DUPLICATE_STUDENT', 'Approving this request would match another student record.', 409)
                cur = conn.execute(
                    'UPDATE student_profiles SET ' + ', '.join(f'{f}=?' for f in PROFILE_FIELDS)
                    + ', updated_by=?, updated_at=?, version=version+1 WHERE student_id=? AND version=?',
                    [merged[f] for f in PROFILE_FIELDS]
                    + [actor_email, now, request['student_id'], base['version']])
                if cur.rowcount != 1:
                    raise SISError('STALE_STUDENT', 'The student record changed while the request was open. Reload and review again.', 409)
                reviewed = conn.execute(
                    "UPDATE student_change_requests SET status='approved', reviewed_by=?, "
                    "reviewed_by_name=?, reviewed_at=?, review_note=?, updated_at=? "
                    "WHERE id=? AND status='pending'",
                    (actor_email, norm(actor.get('name')) or actor_email, now, note, now, rid))
                if reviewed.rowcount != 1:
                    raise SISError('REQUEST_ALREADY_REVIEWED', 'This change request was reviewed in another session.', 409)
                self._audit(conn, actor, request['student_id'], 'student_change_request_approved',
                            changes=changes, reason=note or request.get('reason') or 'Correction approved',
                            request_id=rid, source=actor.get('source_portal') or 'admin',
                            extra={'requestId': rid, 'requestedByAccountId': request.get('requested_by_account_id')})
            self._sync_legacy(request['student_id'])
        return {
            'request': self._serialize_request({
                **request, 'changes_json': request.get('changes_json'),
                'status': 'approved', 'reviewed_by': actor_email,
                'reviewed_by_name': norm(actor.get('name')) or actor_email,
                'reviewed_at': now, 'review_note': note, 'updated_at': now}),
            'profile': self.profile(actor, request['student_id']),
        }

    # ── explicit field-group grants ────────────────────────────────────
    def _active_grants_for_account(self, conn: sqlite3.Connection, account_id: str) -> list[dict[str, Any]]:
        now = now_iso()
        return [dict(r) for r in conn.execute(
            "SELECT * FROM student_field_grants WHERE account_id=? "
            "AND (expires_at='' OR expires_at>=?) ORDER BY field_group",
            (account_id, now))]

    def set_field_grant(self, actor: dict[str, Any], payload: dict[str, Any],
                        revoke: bool = False) -> dict[str, Any]:
        role = self._role(actor)
        if role != 'superadmin':
            raise SISError('FORBIDDEN', 'Only a Super Admin may grant or revoke restricted field access.', 403)
        account_id = norm(payload.get('account_id'))
        group = norm(payload.get('field_group')).lower()
        if group not in GRANT_GROUPS:
            raise SISError('INVALID_FIELD_GROUP', 'Choose a valid restricted field group.', 400)
        store = self._store()
        account = next((a for a in store.get('accounts', []) if a.get('id') == account_id), None)
        if not account:
            raise SISError('ACCOUNT_NOT_FOUND', 'That account could not be found.', 404)
        if account.get('person_type') not in ('teacher', 'principal'):
            raise SISError('INVALID_GRANT_TARGET', 'Restricted field grants apply only to teacher or principal accounts.', 400)
        now = now_iso()
        with self.academic._LOCK:
            if revoke:
                with self._transaction() as conn:
                    conn.execute('DELETE FROM student_field_grants WHERE account_id=? AND field_group=?',
                                 (account_id, group))
                    conn.execute(
                        "INSERT INTO audit_events(actor_id,actor_role,action,entity_type,entity_id,"
                        "reason,details_json,created_at) VALUES (?,?,?,?,?,?,?,?)",
                        (norm(actor.get('id')), norm(actor.get('role')), 'student_field_grant_revoked',
                         'account', account_id, norm(payload.get('reason')) or 'Field grant revoked',
                         json.dumps({'fieldGroup': group, 'actorName': actor.get('name') or ''}), now))
            else:
                reason = norm(payload.get('reason'))
                if not reason:
                    raise SISError('REASON_REQUIRED', 'Enter a reason for granting restricted field access.', 400)
                expires = norm(payload.get('expires_at'))
                if expires:
                    if re.match(r'^\d{4}-\d{2}-\d{2}$', expires):
                        if not valid_date(expires):
                            raise SISError('INVALID_GRANT_EXPIRY', 'Grant expiry must be a valid date.', 400)
                        expires += 'T23:59:59Z'
                    elif not re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}', expires):
                        raise SISError('INVALID_GRANT_EXPIRY', 'Grant expiry must be an ISO date.', 400)
                    if expires < now:
                        raise SISError('INVALID_GRANT_EXPIRY', 'Grant expiry must be in the future.', 400)
                with self._transaction() as conn:
                    conn.execute(
                        "INSERT INTO student_field_grants(account_id,field_group,granted_by,"
                        "granted_at,expires_at,reason) VALUES (?,?,?,?,?,?) "
                        "ON CONFLICT(account_id,field_group) DO UPDATE SET granted_by=excluded.granted_by,"
                        "granted_at=excluded.granted_at,expires_at=excluded.expires_at,reason=excluded.reason",
                        (account_id, group, norm(actor.get('email') or actor.get('id')), now, expires, reason))
                    conn.execute(
                        "INSERT INTO audit_events(actor_id,actor_role,action,entity_type,entity_id,"
                        "reason,details_json,created_at) VALUES (?,?,?,?,?,?,?,?)",
                        (norm(actor.get('id')), norm(actor.get('role')), 'student_field_grant_set',
                         'account', account_id, reason,
                         json.dumps({'fieldGroup': group, 'expiresAt': expires,
                                     'actorName': actor.get('name') or ''}), now))
                conn = self._conn()
                try:
                    grants = self._active_grants_for_account(conn, account_id)
                finally:
                    conn.close()
        conn = self._conn()
        try:
            grants = self._active_grants_for_account(conn, account_id)
        finally:
            conn.close()
        return {'account_id': account_id, 'grants': grants}

    # ── authorized CSV import ─────────────────────────────────────────
    def import_csv(self, actor: dict[str, Any], file_storage) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may import student records.')
        try:
            raw = file_storage.read(2 * 1024 * 1024 + 1)
        except Exception:
            raise SISError('IMPORT_READ_FAILED', 'The CSV file could not be read.', 400)
        if len(raw) > 2 * 1024 * 1024:
            raise SISError('IMPORT_TOO_LARGE', 'Import files must be 2 MB or smaller.', 413)
        try:
            text = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            raise SISError('IMPORT_ENCODING', 'Save the CSV as UTF-8 and try again.', 400)
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise SISError('IMPORT_EMPTY', 'The CSV file has no header row.', 400)
        catalog = self.catalog()
        created = 0
        errors: list[dict[str, Any]] = []
        seen = 0
        for row_no, raw_row in enumerate(reader, 2):
            seen += 1
            if seen > 1000:
                errors.append({'row': row_no, 'code': 'IMPORT_LIMIT', 'message': 'Import is limited to 1000 rows per file.'})
                break
            row = {(k or '').strip().lower().replace(' ', '_'): norm(v)
                   for k, v in raw_row.items() if k is not None}
            try:
                class_value = row.get('class_id') or row.get('class_name') or row.get('class') or ''
                cid = ''
                if class_value:
                    if class_value in catalog['classes']:
                        cid = class_value
                    else:
                        needle = class_value.lower()
                        for key, cls in catalog['classes'].items():
                            if needle in {str(key).lower(), str(cls.get('name') or '').lower(),
                                          str(cls.get('short') or '').lower(),
                                          str(cls.get('section') or '').lower(),
                                          str(cls.get('name') or '').replace('Grade ', '').strip().lower()}:
                                cid = key
                                break
                    if not cid:
                        raise SISError('INVALID_CLASS', f'Class "{class_value}" was not found in the catalog.')
                payload: dict[str, Any] = {
                    f: row.get(f, '') for f in PROFILE_FIELDS
                    if f not in ('main_class', 'department', 'grade', 'academic_year', 'full_name')
                }
                payload['full_name'] = row.get('full_name') or ' '.join(
                    x for x in (row.get('first_name'), row.get('middle_name'), row.get('last_name')) if x)
                if not payload.get('first_name') and not payload.get('last_name') and row.get('full_name'):
                    payload['full_name'] = row['full_name']
                if cid:
                    year_id = self._resolve_year(row.get('academic_year_id') or row.get('academic_year')
                                                 or catalog['current_year_id'], catalog)
                    if not year_id:
                        raise SISError('INVALID_ACADEMIC_YEAR', 'Academic year was not found.')
                    payload['enrollments'] = [{
                        'class_id': cid, 'academic_year_id': year_id,
                        'status': 'active', 'is_main': True,
                        'enrolled_on': row.get('enrollment_date') or '',
                    }]
                self.create_student(actor, payload)
                created += 1
            except SISError as exc:
                errors.append({'row': row_no, 'code': exc.code, 'message': exc.message})
            except Exception as exc:
                errors.append({'row': row_no, 'code': 'IMPORT_ROW_FAILED',
                               'message': 'The row could not be imported. Check the values and retry.'})
        return {'created': created, 'failed': len(errors), 'rows': seen, 'errors': errors[:200]}



    # ── academic enrollment management ─────────────────────────────────
    def _require_admin(self, actor: dict[str, Any], message: str = 'Only authorized administrators may manage enrollments.') -> None:
        if self._role(actor) not in ('admin', 'superadmin'):
            raise SISError('FORBIDDEN', message, 403)

    def _validated_enrollment_fields(self, item: dict[str, Any], catalog: dict[str, Any]) -> dict[str, Any]:
        out = {
            'status': norm(item.get('status') or 'active').lower(),
            'enrolled_on': norm(item.get('enrolled_on')),
            'completion_date': norm(item.get('completion_date')),
            'promotion_status': norm(item.get('promotion_status')),
            'academic_result': norm(item.get('academic_result')),
            'transfer_reason': norm(item.get('transfer_reason')),
            'remarks': norm(item.get('remarks')),
            'homeroom_teacher_id': norm(item.get('homeroom_teacher_id')),
        }
        if out['status'] not in ENROLLMENT_ROW_STATUSES:
            raise SISError('INVALID_ENROLLMENT_STATUS', 'Choose a valid enrollment status.', 400)
        if out['promotion_status'] not in PROMOTION_STATUSES:
            raise SISError('INVALID_PROMOTION_STATUS', 'Choose a valid promotion status.', 400)
        if out['academic_result'] and out['academic_result'].lower() not in ACADEMIC_RESULTS:
            raise SISError('INVALID_ACADEMIC_RESULT', 'Choose a valid academic result.', 400)
        if out['academic_result']:
            out['academic_result'] = out['academic_result'].lower()
        for f in ('enrolled_on', 'completion_date'):
            if out[f] and not valid_date(out[f]):
                raise SISError('INVALID_ENROLLMENT_DATE', f'{f.replace("_", " ").title()} must use YYYY-MM-DD.', 400)
        if out['completion_date'] and out['enrolled_on'] and out['completion_date'] < out['enrolled_on']:
            raise SISError('INVALID_ENROLLMENT_DATES', 'Completion date cannot be before the enrollment date.', 400)
        tid = out['homeroom_teacher_id']
        if tid and tid not in {str(t.get('id')) for t in catalog['teachers']}:
            raise SISError('INVALID_TEACHER', 'The homeroom teacher is not in the staff registry.', 400)
        return out

    def _insert_enrollment(self, conn: sqlite3.Connection, actor: dict[str, Any], sid: str,
                           class_id: str, year_id: str, *, status: str = 'active',
                           fields: dict[str, Any] | None = None, is_main: bool = False,
                           audit: bool = True, now: str = '') -> None:
        catalog = self.catalog()
        cls = catalog['classes'].get(str(class_id))
        if not cls:
            raise SISError('INVALID_CLASS', 'Choose a class from the class catalog.', 400)
        year = catalog['year_by_id'].get(str(year_id))
        if not year:
            raise SISError('INVALID_ACADEMIC_YEAR', 'Choose a configured academic year.', 400)
        exists = conn.execute(
            "SELECT 1 FROM enrollments WHERE student_id=? AND class_id=? AND academic_year_id=?",
            (sid, class_id, year_id)).fetchone()
        if exists:
            raise SISError('DUPLICATE_ENROLLMENT', 'This student is already enrolled in that class for the selected academic year.', 409)
        meta = self._class_meta(class_id, catalog)
        dept_id = meta['department_id']
        grade = meta['grade']
        f = {'status': status}
        f.update(fields or {})
        # Required columns and extended columns.
        conn.execute(
            "INSERT INTO enrollments(student_id,class_id,academic_year_id,status,department_id,"
            "grade,created_at,enrolled_on,completion_date,promotion_status,academic_result,"
            "transfer_reason,remarks,homeroom_teacher_id,updated_at,created_by) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, class_id, year_id, status, dept_id, grade, now,
             norm(f.get('enrolled_on')), norm(f.get('completion_date')),
             norm(f.get('promotion_status')), norm(f.get('academic_result')),
             norm(f.get('transfer_reason')), norm(f.get('remarks')),
             norm(f.get('homeroom_teacher_id')), now,
             norm(actor.get('email') or actor.get('id'))))
        if is_main:
            old = conn.execute(
                "SELECT * FROM student_main_classes WHERE student_id=? AND academic_year_id=?",
                (sid, year_id)).fetchone()
            version = int(old['version']) + 1 if old else 1
            conn.execute(
                "INSERT INTO student_main_classes(student_id,academic_year_id,class_id,version,"
                "updated_by,updated_at) VALUES (?,?,?,?,?,?) "
                "ON CONFLICT(student_id,academic_year_id) DO UPDATE SET "
                "class_id=excluded.class_id,version=excluded.version,"
                "updated_by=excluded.updated_by,updated_at=excluded.updated_at",
                (sid, year_id, class_id, version, norm(actor.get('id') or actor.get('email')), now))
            if audit:
                self._audit(conn, actor, sid, 'main_class_changed',
                            changes=[{
                                'field': 'main_class',
                                'previous': old['class_id'] if old else None,
                                'new': class_id,
                            }],
                            reason=norm(f.get('transfer_reason')) or 'Main Class assigned',
                            source=actor.get('source_portal') or 'admin',
                            extra={'academicYearId': year_id})
        self._refresh_profile_main(conn, sid, catalog)
        if audit:
            self._audit(conn, actor, sid, 'enrollment_added',
                        changes=[{'field': 'enrollment', 'previous': None, 'new': {
                            'class_id': class_id, 'academic_year_id': year_id,
                            'status': status, 'is_main': is_main}}],
                        reason=norm(f.get('remarks')) or 'Enrollment added',
                        source=actor.get('source_portal') or 'admin')

    def add_enrollment(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor)
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        cid = norm(payload.get('class_id'))
        cls = catalog['classes'].get(cid)
        if not cls:
            raise SISError('INVALID_CLASS', 'Choose a class from the class catalog.', 400)
        self._validate_class_scope(actor, scope, cls, catalog)
        year_id = self._resolve_year(payload.get('academic_year_id') or payload.get('academic_year'), catalog)
        if not year_id:
            raise SISError('INVALID_ACADEMIC_YEAR', 'Choose a configured academic year.', 400)
        fields = self._validated_enrollment_fields(payload, catalog)
        is_main = bool(payload.get('is_main'))
        if is_main and fields['status'] != 'active':
            raise SISError('MAIN_CLASS_MUST_BE_ACTIVE', 'The Main Class must be an active enrollment.', 400)
        existing_main = next(
            (m for m in base['main_by_year'].values() if m.get('academic_year_id') == year_id), None)
        with self.academic._LOCK:
            with self._transaction() as conn:
                self._insert_enrollment(
                    conn, actor, sid, cid, year_id, status=fields['status'],
                    fields=fields, is_main=is_main, audit=True, now=now_iso())
            self._sync_legacy(sid)
        return self.profile(actor, sid)

    def update_enrollment(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor)
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        cid = norm(payload.get('class_id'))
        year_id = self._resolve_year(payload.get('academic_year_id') or payload.get('academic_year'), catalog)
        current = next((e for e in base['enrollments']
                        if e['class_id'] == cid and e['academic_year_id'] == year_id), None)
        if not current:
            raise SISError('ENROLLMENT_NOT_FOUND', 'That enrollment could not be found.', 404)
        cls = catalog['classes'].get(cid)
        if not cls:
            raise SISError('INVALID_CLASS', 'Choose a class from the class catalog.', 400)
        self._validate_class_scope(actor, scope, cls, catalog)
        fields = self._validated_enrollment_fields(
            {k: (payload[k] if k in payload else current.get(k)) for k in (
                'status', 'enrolled_on', 'completion_date', 'promotion_status',
                'academic_result', 'transfer_reason', 'remarks', 'homeroom_teacher_id')},
            catalog)
        if current['is_main'] and fields['status'] != 'active':
            raise SISError('MAIN_CLASS_MUST_BE_ACTIVE',
                           'Change the Main Class first; a Main Class cannot be made inactive directly.', 400)
        changes = []
        for k in ('status', 'enrolled_on', 'completion_date', 'promotion_status',
                  'academic_result', 'transfer_reason', 'remarks', 'homeroom_teacher_id'):
            if norm(current.get(k)) != norm(fields[k]):
                changes.append({'field': k, 'previous': current.get(k), 'new': fields[k]})
        if not changes:
            raise SISError('NO_CHANGES', 'No enrollment details changed.', 400)
        with self.academic._LOCK:
            with self._transaction() as conn:
                conn.execute(
                    "UPDATE enrollments SET status=?, enrolled_on=?, completion_date=?, "
                    "promotion_status=?, academic_result=?, transfer_reason=?, remarks=?, "
                    "homeroom_teacher_id=?, updated_at=?, created_by=CASE WHEN created_by='' "
                    "THEN ? ELSE created_by END WHERE student_id=? AND class_id=? AND academic_year_id=?",
                    (fields['status'], fields['enrolled_on'], fields['completion_date'],
                     fields['promotion_status'], fields['academic_result'],
                     fields['transfer_reason'], fields['remarks'], fields['homeroom_teacher_id'],
                     now_iso(), norm(actor.get('email') or actor.get('id')), sid, cid, year_id))
                self._refresh_profile_main(conn, sid, catalog)
                self._audit(conn, actor, sid, 'enrollment_updated', changes=changes,
                            reason=norm(payload.get('reason')) or 'Enrollment details updated',
                            source=actor.get('source_portal') or 'admin',
                            extra={'classId': cid, 'academicYearId': year_id})
            self._sync_legacy(sid)
        return self.profile(actor, sid)

    def withdraw_enrollment(self, actor: dict[str, Any], sid: str, year_id: str, class_id: str,
                            reason: str = '') -> dict[str, Any]:
        """Soft-remove an enrollment by closing it with history preserved."""
        self._require_admin(actor)
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        year_id = self._resolve_year(year_id, catalog)
        current = next((e for e in base['enrollments']
                        if e['class_id'] == class_id and e['academic_year_id'] == year_id), None)
        if not current:
            raise SISError('ENROLLMENT_NOT_FOUND', 'That enrollment could not be found.', 404)
        cls = catalog['classes'].get(class_id)
        if cls:
            self._validate_class_scope(actor, scope, cls, catalog)
        if not reason.strip():
            raise SISError('REASON_REQUIRED', 'Enter a reason for removing the Additional Class.', 400)
        today = date.today().isoformat()
        with self.academic._LOCK:
            with self._transaction() as conn:
                conn.execute(
                    "UPDATE enrollments SET status='withdrawn', completion_date=CASE WHEN "
                    "completion_date='' THEN ? ELSE completion_date END, transfer_reason=?, "
                    "updated_at=? WHERE student_id=? AND class_id=? AND academic_year_id=?",
                    (today, reason.strip(), now_iso(), sid, class_id, year_id))
                self._refresh_profile_main(conn, sid, catalog)
                self._audit(conn, actor, sid, 'enrollment_closed',
                            changes=[{'field': 'enrollment_status', 'previous': current.get('status'),
                                      'new': 'withdrawn'}],
                            reason=reason.strip(), source=actor.get('source_portal') or 'admin',
                            extra={'classId': class_id, 'academicYearId': year_id,
                                   'retainedHistory': True})
            self._sync_legacy(sid)
        return self.profile(actor, sid)

    def set_main_class(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only an administrator in this student’s scope can change the Main Class.')
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        self._base_for(actor, sid, catalog=catalog, scope=scope)
        cid = norm(payload.get('class_id'))
        year_id = self._resolve_year(payload.get('academic_year_id'), catalog)
        if not year_id:
            raise SISError('INVALID_ACADEMIC_YEAR', 'Choose a configured academic year.', 400)
        if not cid or cid not in catalog['classes']:
            raise SISError('INVALID_CLASS', 'Choose a class from the student’s enrollment list.', 400)
        self._validate_class_scope(actor, scope, catalog['classes'][cid], catalog)
        reason = norm(payload.get('reason'))
        if not reason:
            raise SISError('REASON_REQUIRED', 'Enter a reason for changing the Main Class.', 400)
        with self.academic._LOCK:
            with self._transaction() as conn:
                active = conn.execute(
                    "SELECT 1 FROM enrollments WHERE student_id=? AND class_id=? AND academic_year_id=? "
                    "AND lower(status)='active'", (sid, cid, year_id)).fetchone()
                if not active:
                    raise SISError('INVALID_MAIN_CLASS', 'Choose an active enrollment for that academic year.', 400)
                old = conn.execute(
                    "SELECT * FROM student_main_classes WHERE student_id=? AND academic_year_id=?",
                    (sid, year_id)).fetchone()
                current_version = int(old['version']) if old else 0
                if 'version' in payload and payload.get('version') is not None:
                    try:
                        supplied = int(payload['version'])
                    except (TypeError, ValueError):
                        raise SISError('INVALID_VERSION', 'Refresh the record and try again.', 400)
                    if supplied != current_version:
                        raise SISError('STALE_MAIN_CLASS', 'The Main Class changed since you opened it. Reload and retry.', 409)
                if old and old['class_id'] == cid:
                    raise SISError('NO_CHANGES', 'That is already the Main Class for this academic year.', 400)
                conn.execute(
                    "INSERT INTO student_main_classes(student_id,academic_year_id,class_id,version,"
                    "updated_by,updated_at) VALUES (?,?,?,?,?,?) "
                    "ON CONFLICT(student_id,academic_year_id) DO UPDATE SET "
                    "class_id=excluded.class_id,version=excluded.version,"
                    "updated_by=excluded.updated_by,updated_at=excluded.updated_at",
                    (sid, year_id, cid, current_version + 1,
                     norm(actor.get('id') or actor.get('email')), now_iso()))
                self._refresh_profile_main(conn, sid, catalog)
                self._audit(conn, actor, sid, 'main_class_changed',
                            changes=[{'field': 'main_class',
                                      'previous': old['class_id'] if old else None, 'new': cid}],
                            reason=reason, source=actor.get('source_portal') or 'admin',
                            extra={'academicYearId': year_id})
            self._sync_legacy(sid)
        return self.profile(actor, sid)

    def transfer_student(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may transfer students.')
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        reason = norm(payload.get('reason'))
        if not reason:
            raise SISError('REASON_REQUIRED', 'Enter a reason for the transfer.', 400)
        from_cid = norm(payload.get('from_class_id'))
        to_cid = norm(payload.get('to_class_id'))
        from_year = self._resolve_year(payload.get('from_academic_year_id'), catalog)
        to_year = self._resolve_year(payload.get('to_academic_year_id'), catalog)
        source = next((e for e in base['enrollments']
                       if e['class_id'] == from_cid and e['academic_year_id'] == from_year), None)
        if not source:
            raise SISError('ENROLLMENT_NOT_FOUND', 'Select the current enrollment to transfer from.', 404)
        target_cls = catalog['classes'].get(to_cid)
        if not target_cls:
            raise SISError('INVALID_CLASS', 'Choose the destination class from the catalog.', 400)
        if not to_year:
            raise SISError('INVALID_ACADEMIC_YEAR', 'Choose the destination academic year.', 400)
        if from_cid == to_cid and from_year == to_year:
            raise SISError('INVALID_TRANSFER', 'The destination class must differ from the current class.', 400)
        self._validate_class_scope(actor, scope, target_cls, catalog)
        if source.get('is_main'):
            # The destination must be an active Main Class.
            to_fields = self._validated_enrollment_fields(
                {'status': 'active', 'enrolled_on': payload.get('effective_date') or date.today().isoformat(),
                 'remarks': f'Transferred from {source.get("label")}'}, catalog)
        else:
            to_fields = self._validated_enrollment_fields(
                {'status': 'active', 'enrolled_on': payload.get('effective_date') or date.today().isoformat(),
                 'remarks': f'Transferred from {source.get("label")}'}, catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                exists = conn.execute(
                    "SELECT 1 FROM enrollments WHERE student_id=? AND class_id=? AND academic_year_id=?",
                    (sid, to_cid, to_year)).fetchone()
                if exists:
                    raise SISError('DUPLICATE_ENROLLMENT', 'The student is already enrolled in the destination class for that year.', 409)
                conn.execute(
                    "UPDATE enrollments SET status='transferred', promotion_status='transferred', "
                    "completion_date=CASE WHEN completion_date='' THEN ? ELSE completion_date END, "
                    "transfer_reason=?, updated_at=? WHERE student_id=? AND class_id=? AND academic_year_id=?",
                    (norm(payload.get('effective_date')) or date.today().isoformat(), reason,
                     now_iso(), sid, from_cid, from_year))
                self._insert_enrollment(
                    conn, actor, sid, to_cid, to_year, status='active', fields=to_fields,
                    is_main=bool(source.get('is_main')), audit=False, now=now_iso())
                self._refresh_profile_main(conn, sid, catalog)
                self._audit(conn, actor, sid, 'student_transferred',
                            changes=[{'field': 'enrollment',
                                      'previous': {'class_id': from_cid, 'academic_year_id': from_year},
                                      'new': {'class_id': to_cid, 'academic_year_id': to_year}}],
                            reason=reason, source=actor.get('source_portal') or 'admin',
                            extra={'wasMainClass': bool(source.get('is_main')),
                                   'fromClassId': from_cid, 'fromAcademicYearId': from_year,
                                   'toClassId': to_cid, 'toAcademicYearId': to_year})
            self._sync_legacy(sid)
        return self.profile(actor, sid)

    def promote_student(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may promote students.')
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        reason = norm(payload.get('reason'))
        if not reason:
            raise SISError('REASON_REQUIRED', 'Enter a reason for the promotion.', 400)
        from_year = self._resolve_year(payload.get('from_academic_year_id'), catalog)
        to_year = self._resolve_year(payload.get('to_academic_year_id'), catalog)
        to_cid = norm(payload.get('to_class_id'))
        if not from_year or not to_year or not to_cid:
            raise SISError('PROMOTION_REQUIRED', 'Choose the source year, destination year and destination class.', 400)
        if from_year == to_year:
            raise SISError('INVALID_PROMOTION', 'Promotion must move the student to a later academic year.', 400)
        if from_year > to_year:
            raise SISError('INVALID_PROMOTION', 'The destination academic year must follow the source year.', 400)
        target_cls = catalog['classes'].get(to_cid)
        if not target_cls:
            raise SISError('INVALID_CLASS', 'Choose the destination class from the catalog.', 400)
        self._validate_class_scope(actor, scope, target_cls, catalog)
        main = base['main_by_year'].get(from_year)
        if not main or not main.get('class_id'):
            raise SISError('MAIN_CLASS_REQUIRED', 'Assign a Main Class for the source academic year before promoting.', 400)
        from_cid = main['class_id']
        source = next((e for e in base['enrollments']
                       if e['class_id'] == from_cid and e['academic_year_id'] == from_year), None)
        if not source or not source['is_active']:
            raise SISError('MAIN_CLASS_REQUIRED', 'The source Main Class must be an active enrollment.', 400)
        with self.academic._LOCK:
            with self._transaction() as conn:
                exists_target = conn.execute(
                    "SELECT 1 FROM enrollments WHERE student_id=? AND academic_year_id=? "
                    "AND class_id=?", (sid, to_year, to_cid)).fetchone()
                if exists_target:
                    raise SISError('DUPLICATE_ENROLLMENT', 'The destination enrollment already exists.', 409)
                target_main = conn.execute(
                    "SELECT * FROM student_main_classes WHERE student_id=? AND academic_year_id=?",
                    (sid, to_year)).fetchone()
                if target_main and target_main['class_id'] and target_main['class_id'] != to_cid:
                    raise SISError('MAIN_CLASS_EXISTS', 'The destination year already has a Main Class. Change it explicitly first.', 409)
                conn.execute(
                    "UPDATE enrollments SET status='completed', completion_date=CASE WHEN completion_date='' "
                    "THEN ? ELSE completion_date END, promotion_status='promoted', academic_result=?, "
                    "updated_at=? WHERE student_id=? AND class_id=? AND academic_year_id=?",
                    (norm(payload.get('effective_date')) or date.today().isoformat(),
                     norm(payload.get('academic_result')) or 'pass', now_iso(), sid, from_cid, from_year))
                fields = self._validated_enrollment_fields({
                    'status': 'active', 'enrolled_on': norm(payload.get('effective_date')) or date.today().isoformat(),
                    'remarks': f'Promoted from {source.get("label")} ({source.get("academic_year")})',
                }, catalog)
                self._insert_enrollment(
                    conn, actor, sid, to_cid, to_year, status='active', fields=fields,
                    is_main=True, audit=False, now=now_iso())
                self._refresh_profile_main(conn, sid, catalog)
                self._audit(conn, actor, sid, 'student_promoted',
                            changes=[{'field': 'enrollment',
                                      'previous': {'class_id': from_cid, 'academic_year_id': from_year},
                                      'new': {'class_id': to_cid, 'academic_year_id': to_year}}],
                            reason=reason, source=actor.get('source_portal') or 'admin',
                            extra={'fromAcademicYearId': from_year, 'toAcademicYearId': to_year})
            self._sync_legacy(sid)
        return self.profile(actor, sid)

    def complete_academic_year(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may complete an academic year.')
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        year = self._resolve_year(payload.get('academic_year_id'), catalog)
        if not year:
            raise SISError('INVALID_ACADEMIC_YEAR', 'Choose the academic year to complete.', 400)
        reason = norm(payload.get('reason'))
        if not reason:
            raise SISError('REASON_REQUIRED', 'Enter a reason for completing the academic year.', 400)
        active = [e for e in base['enrollments'] if e['academic_year_id'] == year and e['is_active']]
        if not active:
            raise SISError('NO_ACTIVE_ENROLLMENT', 'There are no active enrollments for that academic year.', 400)
        for e in active:
            cls = catalog['classes'].get(e['class_id'])
            if cls:
                self._validate_class_scope(actor, scope, cls, catalog)
        completion = norm(payload.get('completion_date')) or date.today().isoformat()
        if not valid_date(completion):
            raise SISError('INVALID_DATE', 'Completion date must use YYYY-MM-DD.', 400)
        promotion = norm(payload.get('promotion_status') or 'completed')
        if promotion not in PROMOTION_STATUSES:
            raise SISError('INVALID_PROMOTION_STATUS', 'Choose a valid promotion status.', 400)
        result = norm(payload.get('academic_result') or 'pending')
        if result not in ACADEMIC_RESULTS:
            raise SISError('INVALID_ACADEMIC_RESULT', 'Choose a valid academic result.', 400)
        with self.academic._LOCK:
            with self._transaction() as conn:
                for e in active:
                    conn.execute(
                        "UPDATE enrollments SET status='completed', completion_date=?, "
                        "promotion_status=?, academic_result=?, updated_at=? "
                        "WHERE student_id=? AND class_id=? AND academic_year_id=?",
                        (completion, promotion, result, now_iso(), sid,
                         e['class_id'], e['academic_year_id']))
                self._refresh_profile_main(conn, sid, catalog)
                self._audit(conn, actor, sid, 'academic_year_completed',
                            changes=[{'field': 'academic_year_status',
                                      'previous': 'active', 'new': 'completed'}],
                            reason=reason, source=actor.get('source_portal') or 'admin',
                            extra={'academicYearId': year, 'completionDate': completion,
                                   'promotionStatus': promotion, 'academicResult': result,
                                   'enrollmentCount': len(active)})
            self._sync_legacy(sid)
        return self.profile(actor, sid)

    # ── guardians ──────────────────────────────────────────────────────
    def _resolve_link_account_id(self, value: str) -> str:
        value = norm(value)
        if not value:
            return ''
        try:
            accounts = self._store().get('accounts', [])
        except Exception:
            accounts = []
        acc = next((a for a in accounts if str(a.get('id')) == value
                    or str(a.get('username') or '').lower() == value.lower()
                    or str(a.get('email') or '').lower() == value.lower()), None)
        if not acc:
            raise SISError('INVALID_LINKED_ACCOUNT', 'The linked parent account was not found.', 400)
        if str(acc.get('person_type') or '').lower() not in ('parent', 'guardian'):
            raise SISError('INVALID_LINKED_ACCOUNT',
                           'Only an existing parent or guardian account can be linked to a guardian record.', 400)
        if acc.get('status') in ('disabled', 'suspended'):
            raise SISError('INVALID_LINKED_ACCOUNT', 'The linked account is not active.', 400)
        return str(acc.get('id'))

    def _normalize_guardian(self, g: dict[str, Any], existing: dict[str, Any] | None = None) -> dict[str, Any]:
        data = {f: norm((existing or {}).get(f, '')) for f in GUARDIAN_FIELDS}
        for f in GUARDIAN_FIELDS:
            if f in g and f != 'linked_account_id':
                data[f] = norm(g[f])
        for f in GUARDIAN_BOOL_FIELDS:
            if f in g:
                data[f] = as_bool(g[f])
            else:
                data[f] = int((existing or {}).get(f) or 0)
        data['emergency_priority'] = int(g.get('emergency_priority', (existing or {}).get('emergency_priority', 0)) or 0)
        data['kind'] = (data.get('kind') or 'guardian').lower()
        if data['kind'] not in ('father', 'mother', 'guardian'):
            raise SISError('INVALID_GUARDIAN_KIND', 'Choose father, mother or guardian.', 400)
        data['gender'] = canonical_gender(data.get('gender'))
        if not data['full_name']:
            raise SISError('GUARDIAN_NAME_REQUIRED', 'Enter the guardian’s full name.', 400)
        if not data['relationship']:
            data['relationship'] = {'father': 'Father', 'mother': 'Mother'}.get(data['kind'], '')
        if data['kind'] == 'guardian' and not data['relationship']:
            raise SISError('GUARDIAN_RELATIONSHIP_REQUIRED', 'Enter the guardian’s relationship to the student.', 400)
        if data['date_of_birth'] and not valid_date(data['date_of_birth']):
            raise SISError('INVALID_GUARDIAN_DATE', 'Guardian date of birth must use YYYY-MM-DD.', 400)
        if data['email'] and not valid_email(data['email']):
            raise SISError('INVALID_GUARDIAN_EMAIL', 'Guardian email is not valid.', 400)
        for f in ('primary_phone', 'secondary_phone'):
            if data[f] and not _PHONE_RE.match(data[f]):
                raise SISError('INVALID_GUARDIAN_PHONE', 'Guardian phone contains unsupported characters.', 400)
        if 'linked_account_id' in g:
            data['linked_account_id'] = self._resolve_link_account_id(norm(g['linked_account_id']))
        else:
            data['linked_account_id'] = norm((existing or {}).get('linked_account_id'))
        return data

    def _validate_guardian(self, g: dict[str, Any]) -> None:
        self._normalize_guardian(g)

    def _insert_guardian(self, conn: sqlite3.Connection, sid: str, g: dict[str, Any],
                         actor: dict[str, Any], *, audit: bool = True, now: str = '') -> str:
        gid = new_key('GRD')
        data = self._normalize_guardian(g)
        now = now or now_iso()
        cols = ['id', 'student_id'] + list(GUARDIAN_FIELDS) + list(GUARDIAN_BOOL_FIELDS) + [
            'emergency_priority', 'status', 'created_at', 'updated_at']
        vals = [gid, sid] + [data.get(f, '') for f in GUARDIAN_FIELDS] + [
            data.get(f, 0) for f in GUARDIAN_BOOL_FIELDS] + [
            data.get('emergency_priority', 0), norm(g.get('status') or 'active'), now, now]
        conn.execute(
            f"INSERT INTO student_guardians ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",
            vals)
        if audit:
            self._audit(conn, actor, sid, 'guardian_added',
                        changes=[{'field': 'guardian', 'previous': None, 'new': data}],
                        reason='Guardian added', source=actor.get('source_portal') or 'admin',
                        extra={'guardianId': gid})
        return gid

    def add_guardian(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may manage guardians.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                gid = self._insert_guardian(conn, sid, payload, actor)
        return self.profile(actor, sid)

    def update_guardian(self, actor: dict[str, Any], sid: str, gid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may manage guardians.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                row = conn.execute(
                    'SELECT * FROM student_guardians WHERE id=? AND student_id=?', (gid, sid)).fetchone()
                if not row:
                    raise SISError('GUARDIAN_NOT_FOUND', 'That guardian record could not be found.', 404)
                existing = dict(row)
                data = self._normalize_guardian(payload, existing=existing)
                changes = self._diff_fields(existing, data, GUARDIAN_FIELDS + GUARDIAN_BOOL_FIELDS + ('emergency_priority',))
                if not changes:
                    raise SISError('NO_CHANGES', 'No guardian details changed.', 400)
                sets = ', '.join(f'{f}=?' for f in GUARDIAN_FIELDS + GUARDIAN_BOOL_FIELDS + ('emergency_priority',))
                vals = [data.get(f, '') for f in GUARDIAN_FIELDS] + [
                    data.get(f, 0) for f in GUARDIAN_BOOL_FIELDS] + [
                    data.get('emergency_priority', 0), now_iso(), gid, sid]
                conn.execute(
                    f"UPDATE student_guardians SET {sets}, updated_at=? WHERE id=? AND student_id=?", vals)
                self._audit(conn, actor, sid, 'guardian_updated', changes=changes,
                            reason=norm(payload.get('reason')) or 'Guardian updated',
                            source=actor.get('source_portal') or 'admin', extra={'guardianId': gid})
        return self.profile(actor, sid)

    def delete_guardian(self, actor: dict[str, Any], sid: str, gid: str) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may manage guardians.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                row = conn.execute(
                    'SELECT * FROM student_guardians WHERE id=? AND student_id=?', (gid, sid)).fetchone()
                if not row:
                    raise SISError('GUARDIAN_NOT_FOUND', 'That guardian record could not be found.', 404)
                old = dict(row)
                conn.execute('DELETE FROM student_guardians WHERE id=? AND student_id=?', (gid, sid))
                self._audit(conn, actor, sid, 'guardian_removed',
                            changes=[{'field': 'guardian', 'previous': {
                                k: old.get(k) for k in GUARDIAN_FIELDS + GUARDIAN_BOOL_FIELDS},
                                'new': None}],
                            reason='Guardian removed', source=actor.get('source_portal') or 'admin',
                            extra={'guardianId': gid})
        return self.profile(actor, sid)

    # ── emergency contacts ─────────────────────────────────────────────
    def _normalize_emergency(self, c: dict[str, Any], existing: dict[str, Any] | None = None) -> dict[str, Any]:
        data = {f: norm((existing or {}).get(f, '')) for f in EMERGENCY_FIELDS}
        for f in EMERGENCY_FIELDS:
            if f in c:
                data[f] = norm(c[f])
        for f in EMERGENCY_BOOL_FIELDS:
            data[f] = as_bool(c[f]) if f in c else int((existing or {}).get(f) or 0)
        try:
            data['priority'] = int(c.get('priority', (existing or {}).get('priority', 0)) or 0)
        except (TypeError, ValueError):
            raise SISError('INVALID_CONTACT_PRIORITY', 'Contact priority must be a whole number.', 400)
        data['gender'] = canonical_gender(data.get('gender'))
        data['status'] = (data.get('status') or 'active').lower()
        if data['status'] not in ('active', 'inactive'):
            raise SISError('INVALID_CONTACT_STATUS', 'Choose Active or Inactive for the emergency contact.', 400)
        if not data['full_name'] or not data['relationship']:
            raise SISError('EMERGENCY_CONTACT_REQUIRED',
                           'Enter the contact person’s name and relationship to the student.', 400)
        if not (data['primary_phone'] or data['secondary_phone']):
            raise SISError('EMERGENCY_CONTACT_PHONE_REQUIRED', 'Enter at least one phone number for the emergency contact.', 400)
        if data['email'] and not valid_email(data['email']):
            raise SISError('INVALID_CONTACT_EMAIL', 'Emergency contact email is not valid.', 400)
        for f in ('primary_phone', 'secondary_phone'):
            if data[f] and not _PHONE_RE.match(data[f]):
                raise SISError('INVALID_CONTACT_PHONE', 'Emergency contact phone contains unsupported characters.', 400)
        return data

    def _validate_emergency(self, c: dict[str, Any]) -> None:
        self._normalize_emergency(c)

    def _insert_contact(self, conn: sqlite3.Connection, sid: str, c: dict[str, Any],
                        actor: dict[str, Any], *, audit: bool = True, now: str = '') -> str:
        data = self._normalize_emergency(c)
        cid = new_key('EMG')
        now = now or now_iso()
        if 'priority' not in c or c.get('priority') in (None, ''):
            row = conn.execute(
                'SELECT COALESCE(MAX(priority), -1) AS m FROM student_emergency_contacts WHERE student_id=?',
                (sid,)).fetchone()
            data['priority'] = int(row['m']) + 1
        cols = ['id', 'student_id'] + list(EMERGENCY_FIELDS) + list(EMERGENCY_BOOL_FIELDS) + [
            'priority', 'status', 'created_at', 'updated_at']
        vals = [cid, sid] + [data.get(f, '') for f in EMERGENCY_FIELDS] + [
            data.get(f, 0) for f in EMERGENCY_BOOL_FIELDS] + [
            data.get('priority', 0), data.get('status', 'active'), now, now]
        conn.execute(
            f"INSERT INTO student_emergency_contacts ({','.join(cols)}) "
            f"VALUES ({','.join('?' for _ in cols)})", vals)
        if audit:
            self._audit(conn, actor, sid, 'emergency_contact_added',
                        changes=[{'field': 'emergency_contact', 'previous': None, 'new': data}],
                        reason='Emergency contact added',
                        source=actor.get('source_portal') or 'admin', extra={'contactId': cid})
        return cid

    def add_emergency_contact(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may manage emergency contacts.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                self._insert_contact(conn, sid, payload, actor)
        return self.profile(actor, sid)

    def update_emergency_contact(self, actor: dict[str, Any], sid: str, cid: str,
                                 payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may manage emergency contacts.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                row = conn.execute(
                    "SELECT * FROM student_emergency_contacts WHERE id=? AND student_id=?",
                    (cid, sid)).fetchone()
                if not row:
                    raise SISError('EMERGENCY_CONTACT_NOT_FOUND', 'That emergency contact could not be found.', 404)
                existing = dict(row)
                data = self._normalize_emergency(payload, existing=existing)
                changes = self._diff_fields(
                    existing, data, EMERGENCY_FIELDS + EMERGENCY_BOOL_FIELDS + ('priority',))
                if not changes:
                    raise SISError('NO_CHANGES', 'No emergency contact details changed.', 400)
                sets = ', '.join(f'{f}=?' for f in EMERGENCY_FIELDS + EMERGENCY_BOOL_FIELDS + ('priority',))
                vals = [data.get(f, '') for f in EMERGENCY_FIELDS] + [
                    data.get(f, 0) for f in EMERGENCY_BOOL_FIELDS] + [
                    data.get('priority', 0), now_iso(), cid, sid]
                conn.execute(
                    f"UPDATE student_emergency_contacts SET {sets}, updated_at=? "
                    "WHERE id=? AND student_id=?", vals)
                self._audit(conn, actor, sid, 'emergency_contact_updated', changes=changes,
                            reason=norm(payload.get('reason')) or 'Emergency contact updated',
                            source=actor.get('source_portal') or 'admin', extra={'contactId': cid})
        return self.profile(actor, sid)

    def delete_emergency_contact(self, actor: dict[str, Any], sid: str, cid: str) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may manage emergency contacts.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                row = conn.execute(
                    "SELECT * FROM student_emergency_contacts WHERE id=? AND student_id=?",
                    (cid, sid)).fetchone()
                if not row:
                    raise SISError('EMERGENCY_CONTACT_NOT_FOUND', 'That emergency contact could not be found.', 404)
                old = dict(row)
                conn.execute("DELETE FROM student_emergency_contacts WHERE id=? AND student_id=?", (cid, sid))
                self._audit(conn, actor, sid, 'emergency_contact_removed',
                            changes=[{'field': 'emergency_contact', 'previous': {
                                k: old.get(k) for k in EMERGENCY_FIELDS + EMERGENCY_BOOL_FIELDS}, 'new': None}],
                            reason='Emergency contact removed',
                            source=actor.get('source_portal') or 'admin', extra={'contactId': cid})
        return self.profile(actor, sid)

    def reorder_emergency_contacts(self, actor: dict[str, Any], sid: str,
                                   ids: list[str]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may reorder emergency contacts.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        if not isinstance(ids, list) or [str(x) for x in ids] == []:
            raise SISError('CONTACT_ORDER_REQUIRED', 'Send the emergency contacts in their new order.', 400)
        ids = [str(x) for x in ids]
        with self.academic._LOCK:
            with self._transaction() as conn:
                rows = [r['id'] for r in conn.execute(
                    'SELECT id FROM student_emergency_contacts WHERE student_id=?', (sid,))]
                if len(ids) != len(rows) or set(ids) != set(rows):
                    raise SISError('CONTACT_ORDER_INCOMPLETE',
                                   'Reload the contacts and include every contact exactly once.', 400)
                for i, cid in enumerate(ids):
                    conn.execute(
                        'UPDATE student_emergency_contacts SET priority=?, updated_at=? WHERE id=? AND student_id=?',
                        (i, now_iso(), cid, sid))
                self._audit(conn, actor, sid, 'emergency_contacts_reordered',
                            changes=[{'field': 'priority', 'previous': None, 'new': ids}],
                            reason='Emergency contacts reordered',
                            source=actor.get('source_portal') or 'admin')
        return self.profile(actor, sid)

    # ── transportation ─────────────────────────────────────────────────
    def _normalize_transport(self, data_in: dict[str, Any],
                             existing: dict[str, Any] | None = None) -> dict[str, Any]:
        data = {f: norm((existing or {}).get(f, '')) for f in TRANSPORT_FIELDS}
        data['transportation_required'] = int((existing or {}).get('transportation_required') or 0)
        for f in TRANSPORT_FIELDS:
            if f in data_in:
                data[f] = norm(data_in[f])
        if 'transportation_required' in data_in:
            data['transportation_required'] = as_bool(data_in['transportation_required'])
        data['driver_gender'] = canonical_gender(data.get('driver_gender'))
        if data['driver_date_of_birth'] and not valid_date(data['driver_date_of_birth']):
            raise SISError('INVALID_DRIVER_DATE', 'Driver date of birth must use YYYY-MM-DD.', 400)
        for f in ('driver_primary_phone', 'driver_secondary_phone'):
            if data[f] and not _PHONE_RE.match(data[f]):
                raise SISError('INVALID_DRIVER_PHONE', 'Driver phone contains unsupported characters.', 400)
        for f in ('pickup_time', 'dropoff_time'):
            if data[f] and not re.match(r'^([01][0-9]|2[0-3]):[0-5][0-9]$', data[f]):
                raise SISError('INVALID_TRANSPORT_TIME', 'Pickup and drop-off times must use HH:MM.', 400)
        return data

    def _validate_transport(self, t: dict[str, Any]) -> None:
        self._normalize_transport(t)

    def _upsert_transport(self, conn: sqlite3.Connection, sid: str, t: dict[str, Any],
                          actor: dict[str, Any], *, audit: bool = True, now: str = '') -> None:
        row = conn.execute('SELECT * FROM student_transportation WHERE student_id=?', (sid,)).fetchone()
        existing = dict(row) if row else None
        data = self._normalize_transport(t, existing=existing)
        now = now or now_iso()
        all_fields = TRANSPORT_FIELDS + TRANSPORT_BOOL_FIELDS
        changes = self._diff_fields(existing or {}, data, all_fields) if existing else [
            {'field': f, 'previous': None, 'new': data.get(f)} for f in all_fields
            if norm(data.get(f)) not in ('', '0')]
        if existing and not changes:
            return
        cols = ['student_id'] + list(TRANSPORT_FIELDS) + list(TRANSPORT_BOOL_FIELDS) + [
            'updated_at', 'updated_by']
        vals = [sid] + [data.get(f, '') for f in TRANSPORT_FIELDS] + [
            data.get(f, 0) for f in TRANSPORT_BOOL_FIELDS] + [
            now, norm(actor.get('email') or actor.get('id'))]
        updates = ', '.join(f'{f}=excluded.{f}' for f in (
            list(TRANSPORT_FIELDS) + list(TRANSPORT_BOOL_FIELDS) + ['updated_at', 'updated_by']))
        conn.execute(
            f"INSERT INTO student_transportation ({','.join(cols)}) "
            f"VALUES ({','.join('?' for _ in cols)}) "
            f"ON CONFLICT(student_id) DO UPDATE SET {updates}", vals)
        if audit:
            self._audit(conn, actor, sid, 'transportation_updated', changes=changes,
                        reason=norm(t.get('reason')) or 'Transportation details updated',
                        source=actor.get('source_portal') or 'admin')

    def update_transportation(self, actor: dict[str, Any], sid: str,
                              payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may manage transportation.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                self._upsert_transport(conn, sid, payload, actor)
        return self.profile(actor, sid)

    # ── medical ────────────────────────────────────────────────────────
    def _normalize_medical(self, data_in: dict[str, Any],
                           existing: dict[str, Any] | None = None) -> dict[str, Any]:
        data = {f: norm((existing or {}).get(f, '')) for f in MEDICAL_FIELDS}
        for f in MEDICAL_FIELDS:
            if f in data_in:
                data[f] = norm(data_in[f])
        if data['blood_group'] and data['blood_group'].upper() not in (
                'A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'UNKNOWN'):
            raise SISError('INVALID_BLOOD_GROUP', 'Choose a valid blood group.', 400)
        if data['blood_group']:
            data['blood_group'] = data['blood_group'].upper()
        if data['doctor_phone'] and not _PHONE_RE.match(data['doctor_phone']):
            raise SISError('INVALID_DOCTOR_PHONE', 'Doctor phone contains unsupported characters.', 400)
        for f in MEDICAL_FIELDS:
            if len(data[f]) > 8000:
                raise SISError('FIELD_TOO_LONG', 'A medical field is too long.', 400)
        return data

    def _validate_medical(self, m: dict[str, Any]) -> None:
        self._normalize_medical(m)

    def _upsert_medical(self, conn: sqlite3.Connection, sid: str, m: dict[str, Any],
                        actor: dict[str, Any], *, audit: bool = True, now: str = '') -> None:
        row = conn.execute('SELECT * FROM student_medical_records WHERE student_id=?', (sid,)).fetchone()
        existing = dict(row) if row else None
        data = self._normalize_medical(m, existing=existing)
        now = now or now_iso()
        changes = self._diff_fields(existing or {}, data, MEDICAL_FIELDS) if existing else [
            {'field': f, 'previous': None, 'new': data.get(f)} for f in MEDICAL_FIELDS if data.get(f)]
        if existing and not changes:
            return
        cols = ['student_id'] + list(MEDICAL_FIELDS) + ['updated_at', 'updated_by']
        vals = [sid] + [data.get(f, '') for f in MEDICAL_FIELDS] + [
            now, norm(actor.get('email') or actor.get('id'))]
        updates = ', '.join(f'{f}=excluded.{f}' for f in (list(MEDICAL_FIELDS) + ['updated_at', 'updated_by']))
        conn.execute(
            f"INSERT INTO student_medical_records ({','.join(cols)}) "
            f"VALUES ({','.join('?' for _ in cols)}) "
            f"ON CONFLICT(student_id) DO UPDATE SET {updates}", vals)
        if audit:
            self._audit(conn, actor, sid, 'medical_record_updated', changes=changes,
                        reason=norm(m.get('reason')) or 'Health record updated',
                        source=actor.get('source_portal') or 'admin')

    def update_medical(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self._role(actor) not in ('admin', 'superadmin'):
            raise SISError('FORBIDDEN', 'Only authorized administrative or medical personnel may update health records.', 403)
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                self._upsert_medical(conn, sid, payload, actor)
        return self.profile(actor, sid)

    # ── activities / school records ────────────────────────────────────
    def _normalize_activity(self, a: dict[str, Any],
                            existing: dict[str, Any] | None = None) -> dict[str, Any]:
        data = {f: norm((existing or {}).get(f, '')) for f in ACTIVITY_FIELDS}
        for f in ACTIVITY_FIELDS:
            if f in a:
                data[f] = norm(a[f])
        data['category'] = (data.get('category') or 'activity').lower().replace(' ', '_')
        if data['category'] not in ACTIVITY_CATEGORIES:
            raise SISError('INVALID_ACTIVITY_CATEGORY', 'Choose a valid activity or school-record category.', 400)
        data['status'] = (data.get('status') or 'active').lower()
        if data['status'] not in ACTIVITY_STATUSES:
            raise SISError('INVALID_ACTIVITY_STATUS', 'Choose a valid activity status.', 400)
        if not data['title']:
            raise SISError('ACTIVITY_TITLE_REQUIRED', 'Enter a title for the activity or record.', 400)
        for f in ('start_date', 'end_date'):
            if data[f] and not valid_date(data[f]):
                raise SISError('INVALID_ACTIVITY_DATE', 'Activity dates must use YYYY-MM-DD.', 400)
        if data['start_date'] and data['end_date'] and data['end_date'] < data['start_date']:
            raise SISError('INVALID_ACTIVITY_DATES', 'End date cannot be before start date.', 400)
        return data

    def _validate_activity(self, a: dict[str, Any]) -> None:
        self._normalize_activity(a)

    def _insert_activity(self, conn: sqlite3.Connection, sid: str, a: dict[str, Any],
                         actor: dict[str, Any], *, audit: bool = True, now: str = '') -> str:
        data = self._normalize_activity(a)
        aid = new_key('ACT')
        now = now or now_iso()
        cols = ['id', 'student_id'] + list(ACTIVITY_FIELDS) + ['created_at', 'updated_at', 'created_by']
        vals = [aid, sid] + [data[f] for f in ACTIVITY_FIELDS] + [
            now, now, norm(actor.get('email') or actor.get('id'))]
        conn.execute(
            f"INSERT INTO student_activities ({','.join(cols)}) "
            f"VALUES ({','.join('?' for _ in cols)})", vals)
        if audit:
            self._audit(conn, actor, sid, 'activity_added',
                        changes=[{'field': 'activity', 'previous': None, 'new': data}],
                        reason='Activity or school record added',
                        source=actor.get('source_portal') or 'admin', extra={'activityId': aid})
        return aid

    def add_activity(self, actor: dict[str, Any], sid: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may manage activities and school records.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                self._insert_activity(conn, sid, payload, actor)
        return self.profile(actor, sid)

    def update_activity(self, actor: dict[str, Any], sid: str, aid: str,
                        payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may manage activities and school records.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                row = conn.execute(
                    'SELECT * FROM student_activities WHERE id=? AND student_id=?', (aid, sid)).fetchone()
                if not row:
                    raise SISError('ACTIVITY_NOT_FOUND', 'That activity or school record could not be found.', 404)
                existing = dict(row)
                data = self._normalize_activity(payload, existing=existing)
                changes = self._diff_fields(existing, data, ACTIVITY_FIELDS)
                if not changes:
                    raise SISError('NO_CHANGES', 'No activity details changed.', 400)
                sets = ', '.join(f'{f}=?' for f in ACTIVITY_FIELDS)
                vals = [data[f] for f in ACTIVITY_FIELDS] + [now_iso(), aid, sid]
                conn.execute(
                    f"UPDATE student_activities SET {sets}, updated_at=? WHERE id=? AND student_id=?", vals)
                self._audit(conn, actor, sid, 'activity_updated', changes=changes,
                            reason=norm(payload.get('reason')) or 'Activity or school record updated',
                            source=actor.get('source_portal') or 'admin', extra={'activityId': aid})
        return self.profile(actor, sid)

    def delete_activity(self, actor: dict[str, Any], sid: str, aid: str) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may manage activities and school records.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                row = conn.execute(
                    'SELECT * FROM student_activities WHERE id=? AND student_id=?', (aid, sid)).fetchone()
                if not row:
                    raise SISError('ACTIVITY_NOT_FOUND', 'That activity or school record could not be found.', 404)
                old = dict(row)
                conn.execute('DELETE FROM student_activities WHERE id=? AND student_id=?', (aid, sid))
                self._audit(conn, actor, sid, 'activity_removed',
                            changes=[{'field': 'activity', 'previous': {
                                k: old.get(k) for k in ACTIVITY_FIELDS}, 'new': None}],
                            reason='Activity or school record removed',
                            source=actor.get('source_portal') or 'admin', extra={'activityId': aid})
        return self.profile(actor, sid)

    # ── protected documents ────────────────────────────────────────────
    def _sniff_document(self, file_storage) -> dict[str, Any]:
        from werkzeug.utils import secure_filename
        filename = secure_filename(getattr(file_storage, 'filename', '') or '')
        if not filename:
            raise SISError('DOCUMENT_FILE_REQUIRED', 'Choose a document file to upload.', 400)
        ext = Path(filename).suffix.lower()
        if ext not in DOCUMENT_EXTENSIONS:
            raise SISError('UNSUPPORTED_DOCUMENT_TYPE',
                           'Upload a PDF, image (PNG/JPG/WebP) or Word document.', 400)
        stream = file_storage.stream
        try:
            stream.seek(0)
        except Exception:
            pass
        blob = stream.read(MAX_DOCUMENT_BYTES + 1)
        if not blob:
            raise SISError('DOCUMENT_EMPTY', 'The selected document is empty.', 400)
        if len(blob) > MAX_DOCUMENT_BYTES:
            raise SISError('DOCUMENT_TOO_LARGE', 'Documents must be 10 MB or smaller.', 413)
        signature_ok = (
            (ext == '.pdf' and blob.startswith(b'%PDF-')) or
            (ext == '.png' and blob.startswith(b'\x89PNG\r\n\x1a\n')) or
            (ext in ('.jpg', '.jpeg') and blob.startswith(b'\xff\xd8\xff')) or
            (ext == '.webp' and blob[:4] == b'RIFF' and blob[8:12] == b'WEBP') or
            (ext == '.docx' and blob.startswith(b'PK\x03\x04')) or
            (ext == '.doc' and blob.startswith(b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'))
        )
        if not signature_ok:
            raise SISError('DOCUMENT_CONTENT_MISMATCH',
                           'The file contents do not match its extension. Choose the original document file.', 400)
        guessed_mime = {
            '.pdf': 'application/pdf', '.png': 'image/png', '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg', '.webp': 'image/webp',
            '.doc': 'application/msword',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        }.get(ext, 'application/octet-stream')
        mime = normalize_mime = getattr(file_storage, 'mimetype', '') or guessed_mime
        if not mime or mime == 'application/octet-stream' or normalize_mime == guessed_mime:
            mime = guessed_mime
        return {
            'file_name': filename[:255], 'ext': ext, 'blob': blob,
            'mime_type': mime, 'size_bytes': len(blob),
            'sha256': hashlib.sha256(blob).hexdigest(),
        }

    def _document_path(self, stored_name: str) -> Path:
        # stored_name is service-generated (<sid>/<docid>-vN.ext), never a
        # client-supplied path.
        base = self.storage_dir.resolve()
        target = (base / stored_name).resolve()
        if base != target and base not in target.parents:
            raise SISError('INVALID_DOCUMENT_PATH', 'The document path is invalid.', 400)
        return target

    def _doc_type_flags(self, doc_type: str, payload: dict[str, Any], *,
                        default_principal: bool | None = None) -> dict[str, Any]:
        doc_type = norm(doc_type)
        if doc_type not in DOCUMENT_TYPES:
            raise SISError('INVALID_DOCUMENT_TYPE', 'Choose a document type from the list.', 400)
        sensitive = doc_type in SENSITIVE_DOCUMENT_TYPES
        is_photo = doc_type == 'Student Profile Photo'
        if default_principal is None:
            default_principal = not sensitive and doc_type not in ('Admission Application',)
        flags = {
            'is_sensitive': int(sensitive),
            'is_profile_photo': int(is_photo),
            'student_visible': as_bool(payload.get('student_visible')) if 'student_visible' in payload
            else int(is_photo),
            'principal_visible': as_bool(payload.get('principal_visible')) if 'principal_visible' in payload
            else int(is_photo or default_principal),
            'teacher_visible': as_bool(payload.get('teacher_visible')) if 'teacher_visible' in payload
            else 0,
        }
        if is_photo:
            flags.update({'is_sensitive': 0, 'student_visible': 1, 'principal_visible': 1,
                          'teacher_visible': 1})
        if doc_type == 'Medical Documents':
            flags['student_visible'] = 0
        return flags

    def _store_document(self, actor: dict[str, Any], sid: str, file_storage,
                        payload: dict[str, Any], *, source: str = 'admin') -> dict[str, Any]:
        base = self._base_for(actor, sid)
        meta = self._sniff_document(file_storage)
        doc_id = new_key('DOC')
        filename = norm(payload.get('file_name')) or meta['file_name']
        flags = self._doc_type_flags(norm(payload.get('document_type')), payload)
        verification = norm(payload.get('verification_status') or 'pending').lower()
        if verification not in DOCUMENT_VERIFICATION_STATUSES:
            raise SISError('INVALID_DOCUMENT_STATUS', 'Choose a valid document verification status.', 400)
        expiry = norm(payload.get('expiry_date'))
        if expiry and not valid_date(expiry):
            raise SISError('INVALID_DOCUMENT_EXPIRY', 'Document expiry date must use YYYY-MM-DD.', 400)
        rel = f"{sid}/{doc_id}-v1{meta['ext']}"
        target = self._document_path(rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        now = now_iso()
        actor_label = norm(actor.get('email') or actor.get('id'))
        try:
            target.write_bytes(meta['blob'])
            with self.academic._LOCK:
                with self._transaction() as conn:
                    conn.execute(
                        "INSERT INTO student_documents(id,student_id,document_type,file_name,"
                        "stored_name,mime_type,size_bytes,sha256,uploaded_at,uploaded_by,"
                        "uploaded_by_name,verification_status,verified_at,verified_by,expiry_date,"
                        "remarks,is_sensitive,student_visible,principal_visible,teacher_visible,"
                        "is_profile_photo,version,is_deleted,created_at,updated_at) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (doc_id, sid, norm(payload.get('document_type')), filename, rel,
                         meta['mime_type'], meta['size_bytes'], meta['sha256'], now,
                         actor_label, norm(actor.get('name')) or actor_label,
                         verification, now if verification == 'verified' else '',
                         actor_label if verification == 'verified' else '',
                         expiry, norm(payload.get('remarks')), flags['is_sensitive'],
                         flags['student_visible'], flags['principal_visible'],
                         flags['teacher_visible'], flags['is_profile_photo'], 1, 0, now, now))
                    if flags['is_profile_photo']:
                        conn.execute(
                            "UPDATE student_profiles SET photo_document_id=?, updated_at=?, "
                            "updated_by=?, version=version+1 WHERE student_id=?",
                            (doc_id, now, actor_label, sid))
                    self._audit(conn, actor, sid, 'document_uploaded',
                                changes=[{'field': 'document', 'previous': None, 'new': {
                                    'id': doc_id, 'document_type': norm(payload.get('document_type')),
                                    'file_name': filename, 'verification_status': verification}}],
                                reason='Document uploaded', source=source,
                                extra={'documentId': doc_id})
        except Exception:
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
            raise
        self._sync_legacy(sid)
        return self.profile(actor, sid)

    def upload_document(self, actor: dict[str, Any], sid: str, file_storage,
                        payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may upload documents.')
        return self._store_document(actor, sid, file_storage, payload, source='admin')

    def _document_row(self, conn: sqlite3.Connection, sid: str, doc_id: str) -> dict[str, Any]:
        row = conn.execute(
            'SELECT * FROM student_documents WHERE id=? AND student_id=?', (doc_id, sid)).fetchone()
        if not row:
            raise SISError('DOCUMENT_NOT_FOUND', 'That document could not be found.', 404)
        return dict(row)

    def update_document(self, actor: dict[str, Any], sid: str, doc_id: str,
                        payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may verify or update documents.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                old = self._document_row(conn, sid, doc_id)
                if old.get('is_deleted'):
                    raise SISError('DOCUMENT_DELETED', 'Restore or upload a new version of a deleted document.', 409)
                new = dict(old)
                doc_type = norm(payload.get('document_type') or old.get('document_type'))
                flags = self._doc_type_flags(doc_type, {
                    **{k: old.get(k) for k in ('student_visible', 'principal_visible', 'teacher_visible')},
                    **{k: payload[k] for k in ('student_visible', 'principal_visible', 'teacher_visible') if k in payload},
                }, default_principal=bool(old.get('principal_visible')))
                if old.get('is_profile_photo') and doc_type == 'Student Profile Photo':
                    flags.update({'student_visible': 1, 'principal_visible': 1, 'teacher_visible': 1})
                fields = {
                    'document_type': doc_type, 'expiry_date': norm(payload.get('expiry_date', old.get('expiry_date'))),
                    'remarks': norm(payload.get('remarks', old.get('remarks'))),
                    'verification_status': norm(payload.get('verification_status', old.get('verification_status'))).lower(),
                    **{k: flags[k] for k in ('is_sensitive', 'student_visible', 'principal_visible',
                                             'teacher_visible', 'is_profile_photo')},
                }
                if fields['verification_status'] not in DOCUMENT_VERIFICATION_STATUSES:
                    raise SISError('INVALID_DOCUMENT_STATUS', 'Choose a valid document verification status.', 400)
                if fields['expiry_date'] and not valid_date(fields['expiry_date']):
                    raise SISError('INVALID_DOCUMENT_EXPIRY', 'Document expiry date must use YYYY-MM-DD.', 400)
                now = now_iso()
                actor_label = norm(actor.get('email') or actor.get('id'))
                if fields['verification_status'] == 'verified' and old.get('verification_status') != 'verified':
                    fields.update({'verified_at': now, 'verified_by': actor_label})
                elif fields['verification_status'] != 'verified':
                    fields.update({'verified_at': '', 'verified_by': ''})
                changes = self._diff_fields(old, fields, tuple(fields.keys()))
                if not changes:
                    raise SISError('NO_CHANGES', 'No document details changed.', 400)
                sets = ', '.join(f'{k}=?' for k in fields)
                conn.execute(
                    f"UPDATE student_documents SET {sets}, updated_at=? WHERE id=? AND student_id=?",
                    list(fields.values()) + [now, doc_id, sid])
                if fields['is_profile_photo'] and not old.get('is_profile_photo'):
                    conn.execute(
                        'UPDATE student_documents SET is_profile_photo=0 WHERE student_id=? AND id<>?',
                        (sid, doc_id))
                    conn.execute(
                        'UPDATE student_profiles SET photo_document_id=?, updated_at=?, version=version+1 '
                        'WHERE student_id=?', (doc_id, now, sid))
                self._audit(conn, actor, sid, 'document_updated', changes=changes,
                            reason=norm(payload.get('reason')) or 'Document updated',
                            source=actor.get('source_portal') or 'admin',
                            extra={'documentId': doc_id})
        return self.profile(actor, sid)

    def replace_document(self, actor: dict[str, Any], sid: str, doc_id: str,
                         file_storage, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may replace documents.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        meta = self._sniff_document(file_storage)
        with self.academic._LOCK:
            conn = self._conn()
            try:
                old = self._document_row(conn, sid, doc_id)
            finally:
                conn.close()
            if old.get('is_deleted'):
                raise SISError('DOCUMENT_DELETED', 'Deleted documents cannot be replaced.', 409)
            version = int(old.get('version') or 1) + 1
            rel = f"{sid}/{doc_id}-v{version}{meta['ext']}"
            target = self._document_path(rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            old_path = self._document_path(old['stored_name']) if old.get('stored_name') else None
            now = now_iso()
            actor_label = norm(actor.get('email') or actor.get('id'))
            try:
                target.write_bytes(meta['blob'])
                with self._transaction() as conn:
                    new_fields = {
                        'file_name': norm(payload.get('file_name')) or meta['file_name'],
                        'stored_name': rel, 'mime_type': meta['mime_type'],
                        'size_bytes': meta['size_bytes'], 'sha256': meta['sha256'],
                        'uploaded_at': now, 'uploaded_by': actor_label,
                        'uploaded_by_name': norm(actor.get('name')) or actor_label,
                        'verification_status': 'pending', 'verified_at': '', 'verified_by': '',
                        'version': version,
                    }
                    if payload.get('remarks') is not None:
                        new_fields['remarks'] = norm(payload.get('remarks'))
                    sets = ', '.join(f'{k}=?' for k in new_fields)
                    conn.execute(
                        f"UPDATE student_documents SET {sets}, updated_at=? WHERE id=? AND student_id=?",
                        list(new_fields.values()) + [now, doc_id, sid])
                    self._audit(conn, actor, sid, 'document_replaced',
                                changes=[{'field': 'document_file',
                                          'previous': {'file_name': old.get('file_name'),
                                                       'version': old.get('version')},
                                          'new': {'file_name': new_fields['file_name'],
                                                  'version': version}}],
                                reason=norm(payload.get('reason')) or 'Document replaced',
                                source=actor.get('source_portal') or 'admin',
                                extra={'documentId': doc_id})
            except Exception:
                try:
                    target.unlink(missing_ok=True)
                except OSError:
                    pass
                raise
            # Keep old versions for document history; no file is removed.
        return self.profile(actor, sid)

    def delete_document(self, actor: dict[str, Any], sid: str, doc_id: str, reason: str = '') -> dict[str, Any]:
        self._require_admin(actor, 'Only authorized administrators may delete documents.')
        catalog = self.catalog()
        self._base_for(actor, sid, catalog=catalog)
        with self.academic._LOCK:
            with self._transaction() as conn:
                old = self._document_row(conn, sid, doc_id)
                if old.get('is_deleted'):
                    raise SISError('NO_CHANGES', 'That document is already deleted.', 400)
                now = now_iso()
                actor_label = norm(actor.get('email') or actor.get('id'))
                conn.execute(
                    "UPDATE student_documents SET is_deleted=1, deleted_at=?, deleted_by=?, "
                    "updated_at=? WHERE id=? AND student_id=?",
                    (now, actor_label, now, doc_id, sid))
                if old.get('is_profile_photo'):
                    conn.execute(
                        "UPDATE student_profiles SET photo_document_id='', updated_at=?, "
                        "updated_by=?, version=version+1 WHERE student_id=?", (now, actor_label, sid))
                self._audit(conn, actor, sid, 'document_deleted',
                            changes=[{'field': 'document', 'previous': {
                                'id': doc_id, 'document_type': old.get('document_type'),
                                'file_name': old.get('file_name'), 'version': old.get('version')},
                                'new': None}],
                            reason=norm(reason) or 'Document deleted',
                            source=actor.get('source_portal') or 'admin',
                            extra={'documentId': doc_id, 'retainedHistory': True})
        self._sync_legacy(sid)
        return self.profile(actor, sid)

    def document_bytes(self, actor: dict[str, Any], sid: str, doc_id: str) -> tuple[dict[str, Any], Path]:
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        conn = self._conn()
        try:
            d = self._document_row(conn, sid, doc_id)
        finally:
            conn.close()
        if d.get('is_deleted'):
            raise SISError('DOCUMENT_NOT_FOUND', 'That document is no longer available.', 404)
        role = scope['role']
        grants = self.grants(actor)
        caps = self.actor_capabilities(actor, grants)
        dtype = norm(d.get('document_type'))
        sensitive = bool(d.get('is_sensitive')) or dtype in SENSITIVE_DOCUMENT_TYPES
        if role in ('admin', 'superadmin'):
            allowed = True
        elif role == 'principal':
            allowed = bool(d.get('principal_visible')) or bool(d.get('is_profile_photo'))
            if sensitive and not caps.get('canViewSensitiveDocuments'):
                allowed = False
        elif role == 'student':
            allowed = (bool(d.get('student_visible')) or bool(d.get('is_profile_photo')))
            if dtype == 'Medical Documents':
                allowed = False
        else:
            allowed = False
        # Any role that can read the student may view the official profile photo.
        if d.get('is_profile_photo') and self._can_read_base(actor, scope, base):
            allowed = True
        if not allowed:
            raise SISError('DOCUMENT_FORBIDDEN', 'This document is restricted for your role.', 403)
        path = self._document_path(d['stored_name'])
        if not path.is_file():
            raise SISError('DOCUMENT_MISSING_FILE', 'The stored document file is unavailable.', 404)
        return d, path

    def student_photo(self, actor: dict[str, Any], sid: str) -> tuple[dict[str, Any], Path]:
        catalog = self.catalog()
        scope = self._scope(actor, catalog)
        base = self._base_for(actor, sid, catalog=catalog, scope=scope)
        doc_id = base.get('photo_document_id')
        if not doc_id:
            raise SISError('PHOTO_NOT_FOUND', 'No profile photo is available for this student.', 404)
        return self.document_bytes(actor, sid, doc_id)

    def upload_self_photo(self, actor: dict[str, Any], sid: str, file_storage) -> dict[str, Any]:
        if self._role(actor) != 'student' or str(actor.get('id')) != str(sid):
            raise SISError('FORBIDDEN', 'You can update only your own profile photo.', 403)
        payload = {
            'document_type': 'Student Profile Photo',
            'student_visible': 1, 'principal_visible': 1, 'teacher_visible': 1,
            'verification_status': 'pending',
            'remarks': 'Uploaded by student; awaiting verification.',
        }
        # Student uploads are audited as a student source portal; the service's
        # store_document helper does not check admin role, callers do.
        return self._store_document(actor, sid, file_storage, payload, source='student')


class _Transaction:
    """Context manager for the autocommit academic connection.

    The academic store opens sqlite connections with isolation_level=None, so
    transactions must be started explicitly.  All SIS writes use BEGIN IMMEDIATE
    under academic_store._LOCK to remain compatible with the existing store.
    """

    def __init__(self, service: StudentInformationService):
        self.service = service
        self.conn: sqlite3.Connection | None = None

    def __enter__(self) -> sqlite3.Connection:
        self.conn = self.service._conn()
        self.conn.execute('BEGIN IMMEDIATE')
        return self.conn

    def __exit__(self, exc_type, exc, tb) -> bool:
        assert self.conn is not None
        try:
            if exc_type is None:
                self.conn.commit()
            else:
                self.conn.rollback()
        except Exception:
            try:
                self.conn.rollback()
            except Exception:
                pass
            raise
        finally:
            self.conn.close()
        return False
