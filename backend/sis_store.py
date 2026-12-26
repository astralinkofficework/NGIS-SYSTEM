"""Canonical Student Information Management (SIS) domain layer.

The legacy roster JSON remains a compatibility projection.  The relational
student profile and all SIS-owned related records live in the existing
academic SQLite database so enrollments, Main Class decisions, academic grades
and student audit events share one transactional store.

Authorization is deliberately *not* performed by this module's low-level
helpers: callers pass an already resolved actor and every public service
method applies its own role/scope check.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import threading
import unicodedata
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


SIS_SCHEMA_VERSION = 1

PROFILE_FIELDS = (
    'title', 'first_name', 'middle_name', 'last_name', 'full_name',
    'latin_name', 'khmer_name', 'chinese_name', 'preferred_name', 'gender',
    'date_of_birth', 'place_of_birth', 'country_of_birth', 'nationality',
    'second_nationality', 'religion', 'ethnicity', 'national_id_number',
    'birth_certificate_number', 'passport_number', 'passport_issuing_country',
    'passport_issue_date', 'passport_expiry_date', 'student_card_number',
    'primary_phone', 'secondary_phone', 'student_email', 'personal_email',
    'telegram_contact', 'current_address', 'permanent_address', 'house_number',
    'street', 'village', 'commune', 'district', 'province', 'country',
    'postcode', 'admission_date', 'enrollment_date', 'admission_type',
    'previous_school', 'previous_school_location', 'previous_student_id',
    'campus', 'department', 'academic_year', 'faculty', 'grade', 'main_class',
    'assigned_homeroom_teacher_id', 'assigned_academic_advisor_id',
    'student_category', 'scholarship_status', 'scholarship_percentage',
    'enrollment_status', 'admin_remarks', 'language_at_home',
    'preferred_communication_language', 'special_learning_support',
    'general_admin_notes', 'document_verification_status',
)

PATCHABLE_PROFILE_FIELDS = tuple(f for f in PROFILE_FIELDS if f not in (
    'full_name', 'main_class', 'academic_year', 'grade', 'department',
    'campus',
))

STUDENT_SELF_FIELDS = (
    'preferred_name', 'personal_email', 'primary_phone', 'current_address',
)

STUDENT_REQUEST_FIELDS = (
    'preferred_name', 'personal_email', 'primary_phone', 'current_address',
    'secondary_phone', 'student_email', 'khmer_name', 'latin_name',
    'chinese_name', 'date_of_birth', 'gender', 'place_of_birth',
    'country_of_birth', 'nationality', 'religion', 'ethnicity',
    'permanent_address', 'house_number', 'street', 'village', 'commune',
    'district', 'province', 'country', 'postcode', 'telegram_contact',
)

STAFF_REQUEST_FIELDS = STUDENT_REQUEST_FIELDS + (
    'first_name', 'middle_name', 'last_name', 'previous_school',
    'previous_school_location', 'previous_student_id', 'admission_date',
)

IDENTITY_PRIVATE_FIELDS = (
    'national_id_number', 'birth_certificate_number', 'passport_number',
    'passport_issuing_country', 'passport_issue_date', 'passport_expiry_date',
    'student_card_number',
)

MEDICAL_FIELDS = (
    'blood_group', 'known_allergies', 'food_allergies', 'medication_allergies',
    'medical_conditions', 'medical_history', 'current_medication',
    'medication_instructions', 'emergency_medical_instructions',
    'doctor_name', 'hospital_clinic', 'doctor_phone', 'insurance_provider',
    'insurance_policy_number', 'physical_restrictions', 'dietary_requirements',
)

GENDERS = ('', 'male', 'female', 'other', 'unspecified')
TITLES = ('', 'mr', 'ms', 'mrs', 'other')
ADMISSION_TYPES = ('', 'new', 'returning', 'transfer')
ENROLLMENT_STATUSES = (
    'active', 'pending', 'inactive', 'transferred', 'withdrawn', 'graduated',
    'completed', 'suspended', 'archived',
)
ENROLLMENT_ROW_STATUSES = (
    'active', 'transferred', 'completed', 'withdrawn', 'inactive',
    'graduated', 'failed',
)
PROMOTION_STATUSES = ('', 'pending', 'promoted', 'retained', 'completed', 'transferred')
ACADEMIC_RESULTS = ('', 'pass', 'fail', 'incomplete', 'pending')
SCHOLARSHIP_STATUSES = ('', 'none', 'pending', 'partial', 'full')
DOCUMENT_VERIFICATION_STATUSES = ('pending', 'verified', 'needs_correction', 'rejected')
DOCUMENT_TYPES = (
    'Student Profile Photo', 'Birth Certificate', 'Passport Copy',
    'National ID Copy', 'Previous School Transcript', 'Transfer Certificate',
    'Admission Application', 'Enrollment Agreement',
    'Parent / Guardian Identification', 'Medical Documents',
    'Scholarship Documents', 'Other Supporting Documents',
)
DOCUMENT_EXTENSIONS = {
    '.pdf', '.png', '.jpg', '.jpeg', '.webp', '.doc', '.docx',
}
SENSITIVE_DOCUMENT_TYPES = {
    'Birth Certificate', 'Passport Copy', 'National ID Copy',
    'Parent / Guardian Identification', 'Medical Documents',
}
MAX_DOCUMENT_BYTES = 10 * 1024 * 1024

GENDERS_LEGACY = {'male': 'M', 'female': 'F', 'other': 'O', 'unspecified': 'U', '': ''}
IMAGE_MIME_BY_EXT = {
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
    '.webp': 'image/webp',
}

GRANT_GROUPS = (
    'medical', 'sensitive_documents', 'identity_private', 'learning_support',
    'emergency_medical', 'guardian_contact', 'emergency_contacts',
    'transportation', 'student_contact', 'audit_view',
)

_NOW_LOCK = threading.RLock()


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def norm(value: Any) -> str:
    return str(value if value is not None else '').strip()


def norm_name(value: Any) -> str:
    value = unicodedata.normalize('NFKD', norm(value).lower())
    value = ''.join(c for c in value if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9\u1780-\u17ff]+', ' ', value).strip()


def as_bool(value: Any) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(bool(value))
    return int(str(value).strip().lower() in ('1', 'true', 'yes', 'on'))


def new_key(prefix: str) -> str:
    return f'{prefix}-{uuid.uuid4().hex[:12].upper()}'


def valid_date(value: str) -> bool:
    if not value:
        return True
    try:
        datetime.strptime(value, '%Y-%m-%d')
        return True
    except (TypeError, ValueError):
        return False


def valid_email(value: str) -> bool:
    return not value or bool(re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', value))


def split_full_name(full_name: str) -> tuple[str, str, str]:
    parts = [p for p in norm(full_name).split() if p]
    if not parts:
        return '', '', ''
    if len(parts) == 1:
        return parts[0], '', ''
    if len(parts) == 2:
        return parts[0], '', parts[1]
    return parts[0], ' '.join(parts[1:-1]), parts[-1]


def canonical_gender(value: Any) -> str:
    raw = norm(value).lower()
    return {'m': 'male', 'f': 'female', 'male': 'male', 'female': 'female'}.get(raw, raw)


def campus_key(value: Any) -> str:
    """Collapse known campus aliases into a stable scope key."""
    raw = re.sub(r'\s+', ' ', norm(value).lower())
    if not raw:
        return ''
    if 'tuol kork' in raw or raw in ('tk', 'tk main') or raw.startswith('tk '):
        return 'tuolkork'
    if 'chamkarmon' in raw:
        return 'chamkarmon'
    if 'stem' in raw or 'robotics' in raw:
        return 'stem'
    if 'sen sok' in raw or 'sensok' in raw:
        return 'sensok'
    return re.sub(r'[^a-z0-9]+', '', raw)


def split_scope_campuses(value: Any) -> set[str]:
    raw = norm(value)
    if not raw:
        return set()
    if raw.lower() in ('all', 'all campuses', 'school-wide', 'schoolwide'):
        return {'*'}
    parts = re.split(r'\s*(?:&|,|;|\+|/|\band\b)\s*', raw, flags=re.I)
    keys = {campus_key(p) for p in parts if campus_key(p)}
    if not keys:
        keys = {campus_key(raw)} if campus_key(raw) else set()
    return keys


def _add_column(conn: sqlite3.Connection, table: str, name: str, ddl: str) -> bool:
    cols = {r['name'] for r in conn.execute(f'PRAGMA table_info({table})')}
    if name in cols:
        return False
    conn.execute(f'ALTER TABLE {table} ADD COLUMN {name} {ddl}')
    return True


ENROLLMENT_COLUMNS = {
    'enrolled_on': "TEXT NOT NULL DEFAULT ''",
    'completion_date': "TEXT NOT NULL DEFAULT ''",
    'promotion_status': "TEXT NOT NULL DEFAULT ''",
    'academic_result': "TEXT NOT NULL DEFAULT ''",
    'transfer_reason': "TEXT NOT NULL DEFAULT ''",
    'remarks': "TEXT NOT NULL DEFAULT ''",
    'homeroom_teacher_id': "TEXT NOT NULL DEFAULT ''",
    'updated_at': "TEXT NOT NULL DEFAULT ''",
    'created_by': "TEXT NOT NULL DEFAULT ''",
}

PROFILE_COLUMN_DDL = {
    'student_id': 'TEXT PRIMARY KEY', 'title': "TEXT NOT NULL DEFAULT ''",
    'first_name': "TEXT NOT NULL DEFAULT ''", 'middle_name': "TEXT NOT NULL DEFAULT ''",
    'last_name': "TEXT NOT NULL DEFAULT ''", 'full_name': "TEXT NOT NULL DEFAULT ''",
    'latin_name': "TEXT NOT NULL DEFAULT ''", 'khmer_name': "TEXT NOT NULL DEFAULT ''",
    'chinese_name': "TEXT NOT NULL DEFAULT ''", 'preferred_name': "TEXT NOT NULL DEFAULT ''",
    'gender': "TEXT NOT NULL DEFAULT ''", 'date_of_birth': "TEXT NOT NULL DEFAULT ''",
    'place_of_birth': "TEXT NOT NULL DEFAULT ''", 'country_of_birth': "TEXT NOT NULL DEFAULT ''",
    'nationality': "TEXT NOT NULL DEFAULT ''", 'second_nationality': "TEXT NOT NULL DEFAULT ''",
    'religion': "TEXT NOT NULL DEFAULT ''", 'ethnicity': "TEXT NOT NULL DEFAULT ''",
    'national_id_number': "TEXT NOT NULL DEFAULT ''",
    'birth_certificate_number': "TEXT NOT NULL DEFAULT ''",
    'passport_number': "TEXT NOT NULL DEFAULT ''",
    'passport_issuing_country': "TEXT NOT NULL DEFAULT ''",
    'passport_issue_date': "TEXT NOT NULL DEFAULT ''",
    'passport_expiry_date': "TEXT NOT NULL DEFAULT ''",
    'student_card_number': "TEXT NOT NULL DEFAULT ''",
    'primary_phone': "TEXT NOT NULL DEFAULT ''", 'secondary_phone': "TEXT NOT NULL DEFAULT ''",
    'student_email': "TEXT NOT NULL DEFAULT ''", 'personal_email': "TEXT NOT NULL DEFAULT ''",
    'telegram_contact': "TEXT NOT NULL DEFAULT ''",
    'current_address': "TEXT NOT NULL DEFAULT ''", 'permanent_address': "TEXT NOT NULL DEFAULT ''",
    'house_number': "TEXT NOT NULL DEFAULT ''", 'street': "TEXT NOT NULL DEFAULT ''",
    'village': "TEXT NOT NULL DEFAULT ''", 'commune': "TEXT NOT NULL DEFAULT ''",
    'district': "TEXT NOT NULL DEFAULT ''", 'province': "TEXT NOT NULL DEFAULT ''",
    'country': "TEXT NOT NULL DEFAULT ''", 'postcode': "TEXT NOT NULL DEFAULT ''",
    'admission_date': "TEXT NOT NULL DEFAULT ''", 'enrollment_date': "TEXT NOT NULL DEFAULT ''",
    'admission_type': "TEXT NOT NULL DEFAULT ''", 'previous_school': "TEXT NOT NULL DEFAULT ''",
    'previous_school_location': "TEXT NOT NULL DEFAULT ''",
    'previous_student_id': "TEXT NOT NULL DEFAULT ''",
    'campus': "TEXT NOT NULL DEFAULT ''", 'department': "TEXT NOT NULL DEFAULT ''",
    'academic_year': "TEXT NOT NULL DEFAULT ''", 'faculty': "TEXT NOT NULL DEFAULT ''",
    'grade': "TEXT NOT NULL DEFAULT ''", 'main_class': "TEXT NOT NULL DEFAULT ''",
    'assigned_homeroom_teacher_id': "TEXT NOT NULL DEFAULT ''",
    'assigned_academic_advisor_id': "TEXT NOT NULL DEFAULT ''",
    'student_category': "TEXT NOT NULL DEFAULT ''", 'scholarship_status': "TEXT NOT NULL DEFAULT ''",
    'scholarship_percentage': "TEXT NOT NULL DEFAULT ''",
    'enrollment_status': "TEXT NOT NULL DEFAULT 'active'", 'admin_remarks': "TEXT NOT NULL DEFAULT ''",
    'language_at_home': "TEXT NOT NULL DEFAULT ''",
    'preferred_communication_language': "TEXT NOT NULL DEFAULT ''",
    'special_learning_support': "TEXT NOT NULL DEFAULT ''",
    'general_admin_notes': "TEXT NOT NULL DEFAULT ''",
    'document_verification_status': "TEXT NOT NULL DEFAULT ''",
    'photo_document_id': "TEXT NOT NULL DEFAULT ''",
    'created_at': "TEXT NOT NULL DEFAULT ''", 'updated_at': "TEXT NOT NULL DEFAULT ''",
    'created_by': "TEXT NOT NULL DEFAULT ''", 'updated_by': "TEXT NOT NULL DEFAULT ''",
    'version': 'INTEGER NOT NULL DEFAULT 1',
}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS student_profiles (
  student_id TEXT PRIMARY KEY,
  title TEXT NOT NULL DEFAULT '', first_name TEXT NOT NULL DEFAULT '',
  middle_name TEXT NOT NULL DEFAULT '', last_name TEXT NOT NULL DEFAULT '',
  full_name TEXT NOT NULL DEFAULT '', latin_name TEXT NOT NULL DEFAULT '',
  khmer_name TEXT NOT NULL DEFAULT '', chinese_name TEXT NOT NULL DEFAULT '',
  preferred_name TEXT NOT NULL DEFAULT '', gender TEXT NOT NULL DEFAULT '',
  date_of_birth TEXT NOT NULL DEFAULT '', place_of_birth TEXT NOT NULL DEFAULT '',
  country_of_birth TEXT NOT NULL DEFAULT '', nationality TEXT NOT NULL DEFAULT '',
  second_nationality TEXT NOT NULL DEFAULT '', religion TEXT NOT NULL DEFAULT '',
  ethnicity TEXT NOT NULL DEFAULT '', national_id_number TEXT NOT NULL DEFAULT '',
  birth_certificate_number TEXT NOT NULL DEFAULT '', passport_number TEXT NOT NULL DEFAULT '',
  passport_issuing_country TEXT NOT NULL DEFAULT '', passport_issue_date TEXT NOT NULL DEFAULT '',
  passport_expiry_date TEXT NOT NULL DEFAULT '', student_card_number TEXT NOT NULL DEFAULT '',
  primary_phone TEXT NOT NULL DEFAULT '', secondary_phone TEXT NOT NULL DEFAULT '',
  student_email TEXT NOT NULL DEFAULT '', personal_email TEXT NOT NULL DEFAULT '',
  telegram_contact TEXT NOT NULL DEFAULT '', current_address TEXT NOT NULL DEFAULT '',
  permanent_address TEXT NOT NULL DEFAULT '', house_number TEXT NOT NULL DEFAULT '',
  street TEXT NOT NULL DEFAULT '', village TEXT NOT NULL DEFAULT '',
  commune TEXT NOT NULL DEFAULT '', district TEXT NOT NULL DEFAULT '',
  province TEXT NOT NULL DEFAULT '', country TEXT NOT NULL DEFAULT '',
  postcode TEXT NOT NULL DEFAULT '', admission_date TEXT NOT NULL DEFAULT '',
  enrollment_date TEXT NOT NULL DEFAULT '', admission_type TEXT NOT NULL DEFAULT '',
  previous_school TEXT NOT NULL DEFAULT '', previous_school_location TEXT NOT NULL DEFAULT '',
  previous_student_id TEXT NOT NULL DEFAULT '', campus TEXT NOT NULL DEFAULT '',
  department TEXT NOT NULL DEFAULT '', academic_year TEXT NOT NULL DEFAULT '',
  faculty TEXT NOT NULL DEFAULT '', grade TEXT NOT NULL DEFAULT '',
  main_class TEXT NOT NULL DEFAULT '', assigned_homeroom_teacher_id TEXT NOT NULL DEFAULT '',
  assigned_academic_advisor_id TEXT NOT NULL DEFAULT '',
  student_category TEXT NOT NULL DEFAULT '', scholarship_status TEXT NOT NULL DEFAULT '',
  scholarship_percentage TEXT NOT NULL DEFAULT '',
  enrollment_status TEXT NOT NULL DEFAULT 'active', admin_remarks TEXT NOT NULL DEFAULT '',
  language_at_home TEXT NOT NULL DEFAULT '',
  preferred_communication_language TEXT NOT NULL DEFAULT '',
  special_learning_support TEXT NOT NULL DEFAULT '',
  general_admin_notes TEXT NOT NULL DEFAULT '',
  document_verification_status TEXT NOT NULL DEFAULT '',
  photo_document_id TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT '',
  created_by TEXT NOT NULL DEFAULT '', updated_by TEXT NOT NULL DEFAULT '',
  version INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS student_guardians (
  id TEXT PRIMARY KEY,
  student_id TEXT NOT NULL REFERENCES student_profiles(student_id) ON DELETE CASCADE,
  kind TEXT NOT NULL DEFAULT 'guardian', full_name TEXT NOT NULL DEFAULT '',
  khmer_name TEXT NOT NULL DEFAULT '', relationship TEXT NOT NULL DEFAULT '',
  gender TEXT NOT NULL DEFAULT '', date_of_birth TEXT NOT NULL DEFAULT '',
  nationality TEXT NOT NULL DEFAULT '', religion TEXT NOT NULL DEFAULT '',
  occupation TEXT NOT NULL DEFAULT '', company TEXT NOT NULL DEFAULT '',
  position TEXT NOT NULL DEFAULT '', education_level TEXT NOT NULL DEFAULT '',
  primary_phone TEXT NOT NULL DEFAULT '', secondary_phone TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL DEFAULT '', address TEXT NOT NULL DEFAULT '',
  telegram_contact TEXT NOT NULL DEFAULT '', is_legal_guardian INTEGER NOT NULL DEFAULT 0,
  is_primary_contact INTEGER NOT NULL DEFAULT 0,
  authorized_pickup INTEGER NOT NULL DEFAULT 0,
  authorized_notifications INTEGER NOT NULL DEFAULT 0,
  emergency_priority INTEGER NOT NULL DEFAULT 0,
  linked_account_id TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'active',
  created_at TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS student_emergency_contacts (
  id TEXT PRIMARY KEY,
  student_id TEXT NOT NULL REFERENCES student_profiles(student_id) ON DELETE CASCADE,
  full_name TEXT NOT NULL DEFAULT '', khmer_name TEXT NOT NULL DEFAULT '',
  relationship TEXT NOT NULL DEFAULT '', gender TEXT NOT NULL DEFAULT '',
  primary_phone TEXT NOT NULL DEFAULT '', secondary_phone TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL DEFAULT '', address TEXT NOT NULL DEFAULT '',
  priority INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'active',
  authorized_pickup INTEGER NOT NULL DEFAULT 0,
  authorized_notifications INTEGER NOT NULL DEFAULT 0,
  notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS student_transportation (
  student_id TEXT PRIMARY KEY REFERENCES student_profiles(student_id) ON DELETE CASCADE,
  travel_method TEXT NOT NULL DEFAULT '', transportation_required INTEGER NOT NULL DEFAULT 0,
  service_type TEXT NOT NULL DEFAULT '', bus_route TEXT NOT NULL DEFAULT '',
  bus_number TEXT NOT NULL DEFAULT '', pickup_location TEXT NOT NULL DEFAULT '',
  pickup_address TEXT NOT NULL DEFAULT '', pickup_time TEXT NOT NULL DEFAULT '',
  dropoff_location TEXT NOT NULL DEFAULT '', dropoff_address TEXT NOT NULL DEFAULT '',
  dropoff_time TEXT NOT NULL DEFAULT '', assigned_bus_stop TEXT NOT NULL DEFAULT '',
  transport_schedule TEXT NOT NULL DEFAULT '', transportation_status TEXT NOT NULL DEFAULT '',
  special_instructions TEXT NOT NULL DEFAULT '', driver_full_name TEXT NOT NULL DEFAULT '',
  driver_khmer_name TEXT NOT NULL DEFAULT '', driver_gender TEXT NOT NULL DEFAULT '',
  driver_date_of_birth TEXT NOT NULL DEFAULT '', driver_primary_phone TEXT NOT NULL DEFAULT '',
  driver_secondary_phone TEXT NOT NULL DEFAULT '', driver_address TEXT NOT NULL DEFAULT '',
  driver_license_number TEXT NOT NULL DEFAULT '',
  vehicle_registration_number TEXT NOT NULL DEFAULT '', vehicle_type TEXT NOT NULL DEFAULT '',
  vehicle_plate_number TEXT NOT NULL DEFAULT '', assigned_bus TEXT NOT NULL DEFAULT '',
  assigned_route TEXT NOT NULL DEFAULT '', driver_emergency_contact TEXT NOT NULL DEFAULT '',
  driver_status TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT '',
  updated_by TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS student_medical_records (
  student_id TEXT PRIMARY KEY REFERENCES student_profiles(student_id) ON DELETE CASCADE,
  blood_group TEXT NOT NULL DEFAULT '', known_allergies TEXT NOT NULL DEFAULT '',
  food_allergies TEXT NOT NULL DEFAULT '', medication_allergies TEXT NOT NULL DEFAULT '',
  medical_conditions TEXT NOT NULL DEFAULT '', medical_history TEXT NOT NULL DEFAULT '',
  current_medication TEXT NOT NULL DEFAULT '', medication_instructions TEXT NOT NULL DEFAULT '',
  emergency_medical_instructions TEXT NOT NULL DEFAULT '', doctor_name TEXT NOT NULL DEFAULT '',
  hospital_clinic TEXT NOT NULL DEFAULT '', doctor_phone TEXT NOT NULL DEFAULT '',
  insurance_provider TEXT NOT NULL DEFAULT '', insurance_policy_number TEXT NOT NULL DEFAULT '',
  physical_restrictions TEXT NOT NULL DEFAULT '', dietary_requirements TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL DEFAULT '', updated_by TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS student_documents (
  id TEXT PRIMARY KEY,
  student_id TEXT NOT NULL REFERENCES student_profiles(student_id) ON DELETE CASCADE,
  document_type TEXT NOT NULL DEFAULT '', file_name TEXT NOT NULL DEFAULT '',
  stored_name TEXT NOT NULL DEFAULT '', mime_type TEXT NOT NULL DEFAULT '',
  size_bytes INTEGER NOT NULL DEFAULT 0, sha256 TEXT NOT NULL DEFAULT '',
  uploaded_at TEXT NOT NULL DEFAULT '', uploaded_by TEXT NOT NULL DEFAULT '',
  uploaded_by_name TEXT NOT NULL DEFAULT '', verification_status TEXT NOT NULL DEFAULT 'pending',
  verified_at TEXT NOT NULL DEFAULT '', verified_by TEXT NOT NULL DEFAULT '',
  expiry_date TEXT NOT NULL DEFAULT '', remarks TEXT NOT NULL DEFAULT '',
  is_sensitive INTEGER NOT NULL DEFAULT 0, student_visible INTEGER NOT NULL DEFAULT 0,
  principal_visible INTEGER NOT NULL DEFAULT 0, teacher_visible INTEGER NOT NULL DEFAULT 0,
  is_profile_photo INTEGER NOT NULL DEFAULT 0, version INTEGER NOT NULL DEFAULT 1,
  is_deleted INTEGER NOT NULL DEFAULT 0, deleted_at TEXT NOT NULL DEFAULT '',
  deleted_by TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS student_activities (
  id TEXT PRIMARY KEY,
  student_id TEXT NOT NULL REFERENCES student_profiles(student_id) ON DELETE CASCADE,
  category TEXT NOT NULL DEFAULT 'activity', title TEXT NOT NULL DEFAULT '',
  organization TEXT NOT NULL DEFAULT '', role TEXT NOT NULL DEFAULT '',
  start_date TEXT NOT NULL DEFAULT '', end_date TEXT NOT NULL DEFAULT '',
  description TEXT NOT NULL DEFAULT '', achievement TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'active', created_at TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL DEFAULT '', created_by TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS student_change_requests (
  id TEXT PRIMARY KEY,
  student_id TEXT NOT NULL REFERENCES student_profiles(student_id) ON DELETE CASCADE,
  requested_by_account_id TEXT NOT NULL DEFAULT '',
  requested_by_name TEXT NOT NULL DEFAULT '', requested_by_role TEXT NOT NULL DEFAULT '',
  changes_json TEXT NOT NULL DEFAULT '{}', reason TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'pending', reviewed_by TEXT NOT NULL DEFAULT '',
  reviewed_by_name TEXT NOT NULL DEFAULT '', reviewed_at TEXT NOT NULL DEFAULT '',
  review_note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS student_field_grants (
  account_id TEXT NOT NULL, field_group TEXT NOT NULL, granted_by TEXT NOT NULL DEFAULT '',
  granted_at TEXT NOT NULL DEFAULT '', expires_at TEXT NOT NULL DEFAULT '',
  reason TEXT NOT NULL DEFAULT '', PRIMARY KEY(account_id, field_group)
);

CREATE INDEX IF NOT EXISTS idx_sis_profile_name ON student_profiles(full_name);
CREATE INDEX IF NOT EXISTS idx_sis_profile_campus ON student_profiles(campus, enrollment_status);
CREATE INDEX IF NOT EXISTS idx_sis_enrollments_student ON enrollments(student_id, academic_year_id);
CREATE INDEX IF NOT EXISTS idx_sis_enrollments_class ON enrollments(class_id, academic_year_id, status);
CREATE INDEX IF NOT EXISTS idx_sis_guardians_student ON student_guardians(student_id, kind);
CREATE INDEX IF NOT EXISTS idx_sis_contacts_student ON student_emergency_contacts(student_id, priority);
CREATE INDEX IF NOT EXISTS idx_sis_docs_student ON student_documents(student_id, is_deleted);
CREATE INDEX IF NOT EXISTS idx_sis_activities_student ON student_activities(student_id, category);
CREATE INDEX IF NOT EXISTS idx_sis_requests_student ON student_change_requests(student_id, status);
CREATE INDEX IF NOT EXISTS idx_sis_grants_account ON student_field_grants(account_id, field_group);
CREATE INDEX IF NOT EXISTS idx_sis_audit_entity ON audit_events(entity_type, entity_id, id);
"""


def apply_schema(academic, backup: bool = True) -> dict[str, Any]:
    """Idempotently migrate the existing academic database.

    Returns a compact report.  A SQLite backup is written only when at least
    one schema object/column is actually added, so repeated runs are no-ops.
    """
    with academic._LOCK:
        conn = academic._conn()
        try:
            existing_tables = {
                r['name'] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")
            }
            enrollment_cols = {r['name'] for r in conn.execute('PRAGMA table_info(enrollments)')}
            missing_enrollment = [c for c in ENROLLMENT_COLUMNS if c not in enrollment_cols]
            missing_tables = [
                t for t in (
                    'student_profiles', 'student_guardians',
                    'student_emergency_contacts', 'student_transportation',
                    'student_medical_records', 'student_documents',
                    'student_activities', 'student_change_requests',
                    'student_field_grants',
                ) if t not in existing_tables
            ]
            changed = bool(missing_tables or missing_enrollment)
            backup_path = ''
            if changed and backup:
                target = Path(str(academic.DB_PATH)).parent / (
                    'pre-sis-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.sqlite3')
                target.parent.mkdir(parents=True, exist_ok=True)
                dest = sqlite3.connect(str(target))
                try:
                    conn.backup(dest)
                finally:
                    dest.close()
                backup_path = str(target)
            for column, ddl in ENROLLMENT_COLUMNS.items():
                if column not in enrollment_cols:
                    conn.execute(f'ALTER TABLE enrollments ADD COLUMN {column} {ddl}')
            conn.executescript(SCHEMA_SQL)
            return {
                'changed': changed,
                'backup': backup_path,
                'tablesAdded': missing_tables,
                'columnsAdded': missing_enrollment,
                'schemaVersion': SIS_SCHEMA_VERSION,
            }
        finally:
            conn.close()


def profile_from_legacy(student: dict[str, Any], *, current_year: str = '',
                        main_meta: dict[str, Any] | None = None) -> dict[str, Any]:
    """Create a canonical profile seed from a legacy roster row without inventing data."""
    full = norm(student.get('name'))
    first, middle, last = split_full_name(full)
    data = {field: '' for field in PROFILE_FIELDS}
    data.update({
        'first_name': first, 'middle_name': middle, 'last_name': last,
        'full_name': full, 'gender': canonical_gender(student.get('gender')),
        'date_of_birth': norm(student.get('dob')),
        'khmer_name': norm(student.get('khmerName')),
        'primary_phone': norm(student.get('phone')),
        'student_email': norm(student.get('email') or student.get('studentEmail')),
        'personal_email': norm(student.get('personalEmail')),
        'campus': norm(student.get('campus')),
        'department': norm(student.get('department')),
        'academic_year': norm(student.get('academic_year') or current_year),
        'grade': norm(student.get('grade')),
        'assigned_academic_advisor_id': norm(student.get('advisor')),
        'enrollment_status': norm(student.get('status') or 'active'),
    })
    if main_meta:
        data.update({
            'campus': norm(main_meta.get('campus')) or data['campus'],
            'department': norm(main_meta.get('department')) or data['department'],
            'academic_year': norm(main_meta.get('academicYearName')) or data['academic_year'],
            'grade': norm(main_meta.get('grade')) or data['grade'],
            'main_class': norm(main_meta.get('label')),
        })
    return data


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any]:
    return dict(row) if row is not None else {}


def parse_json(value: Any, default: Any) -> Any:
    if value in (None, ''):
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default
