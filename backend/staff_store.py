"""Canonical Staff Information Management domain layer.

The staff directory, profiles, employment history, academic qualifications,
teaching assignments, administrative responsibilities, documents and audit
events live in the existing academic SQLite database so staff records share one
transactional store with the rest of the academic domain.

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

STAFF_SCHEMA_VERSION = 1

PROFILE_FIELDS = (
    'title', 'first_name', 'middle_name', 'last_name', 'full_name',
    'latin_name', 'khmer_name', 'preferred_name', 'gender', 'date_of_birth',
    'place_of_birth', 'country_of_birth', 'nationality', 'religion', 'ethnicity',
    'national_id_number', 'passport_number', 'passport_issue_date',
    'passport_expiry_date', 'primary_phone', 'secondary_phone', 'staff_email',
    'personal_email', 'telegram_contact', 'current_address', 'permanent_address',
    'house_number', 'street', 'village', 'commune', 'district', 'province',
    'country', 'postcode', 'position', 'department', 'campus',
    'employment_type', 'employment_status', 'hire_date', 'contract_end_date',
    'contract_type', 'salary_grade', 'employee_code', 'badge_number',
    'supervisor_id', 'admin_remarks', 'language_at_home',
    'preferred_communication_language', 'general_admin_notes',
    'photo_document_id',
)

PATCHABLE_PROFILE_FIELDS = tuple(f for f in PROFILE_FIELDS if f not in (
    'full_name', 'employee_code',
))

STAFF_SELF_FIELDS = (
    'preferred_name', 'personal_email', 'primary_phone', 'current_address',
)

STAFF_REQUEST_FIELDS = (
    'preferred_name', 'personal_email', 'primary_phone', 'current_address',
    'secondary_phone', 'staff_email', 'khmer_name', 'latin_name',
    'date_of_birth', 'gender', 'place_of_birth', 'country_of_birth',
    'nationality', 'religion', 'ethnicity', 'permanent_address',
    'house_number', 'street', 'village', 'commune', 'district', 'province',
    'country', 'postcode', 'telegram_contact',
)

IDENTITY_PRIVATE_FIELDS = (
    'national_id_number', 'passport_number',
)

DOCUMENT_TYPES = (
    'Staff Profile Photo', 'National ID Copy', 'Passport Copy',
    'Employment Contract', 'Academic Degree Certificate', 'Teaching License',
    'Professional Development Certificate', 'Reference Letter', 'Other Supporting Documents',
)
DOCUMENT_EXTENSIONS = {
    '.pdf', '.png', '.jpg', '.jpeg', '.webp', '.doc', '.docx',
}
IMAGE_MIME_BY_EXT = {
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
    '.webp': 'image/webp',
}
MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
IMAGE_MIME_BY_EXT = {
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
    '.webp': 'image/webp',
}

EMPLOYMENT_STATUSES = (
    'active', 'probation', 'on_leave', 'resigned', 'terminated', 'retired', 'archived',
)
EMPLOYMENT_TYPES = ('', 'full_time', 'part_time', 'contract', 'temporary')
CONTRACT_TYPES = ('', 'indefinite', 'fixed_term')
POSITIONS = (
    '', 'Teacher', 'Principal', 'Assistant Principal', 'Academic Coordinator',
    'Department Head', 'Admin Staff', 'Support Staff', 'Librarian', 'Counselor',
)
DEPARTMENTS = (
    '', 'Khmer Studies', 'Mathematics', 'Science', 'Physics', 'Chemistry', 'Biology',
    'English', 'Social Studies', 'History', 'Geography', 'Information Technology',
    'Physical Education', 'Arts', 'Music', 'Administration', 'Student Affairs',
    'Library', 'Guidance Counseling',
)
GENDERS = ('', 'male', 'female', 'other', 'unspecified')
TITLES = ('', 'mr', 'ms', 'mrs', 'other')

GRANT_GROUPS = (
    'identity_private', 'salary_info', 'medical', 'emergency_contact',
    'employment_history', 'qualifications', 'documents',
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


PROFILE_COLUMN_DDL = {
    'staff_id': 'TEXT PRIMARY KEY',
    'title': "TEXT NOT NULL DEFAULT ''", 'first_name': "TEXT NOT NULL DEFAULT ''",
    'middle_name': "TEXT NOT NULL DEFAULT ''", 'last_name': "TEXT NOT NULL DEFAULT ''",
    'full_name': "TEXT NOT NULL DEFAULT ''", 'latin_name': "TEXT NOT NULL DEFAULT ''",
    'khmer_name': "TEXT NOT NULL DEFAULT ''", 'preferred_name': "TEXT NOT NULL DEFAULT ''",
    'gender': "TEXT NOT NULL DEFAULT ''", 'date_of_birth': "TEXT NOT NULL DEFAULT ''",
    'place_of_birth': "TEXT NOT NULL DEFAULT ''", 'country_of_birth': "TEXT NOT NULL DEFAULT ''",
    'nationality': "TEXT NOT NULL DEFAULT ''", 'second_nationality': "TEXT NOT NULL DEFAULT ''",
    'religion': "TEXT NOT NULL DEFAULT ''", 'ethnicity': "TEXT NOT NULL DEFAULT ''",
    'national_id_number': "TEXT NOT NULL DEFAULT ''",
    'passport_number': "TEXT NOT NULL DEFAULT ''",
    'passport_issue_date': "TEXT NOT NULL DEFAULT ''",
    'passport_expiry_date': "TEXT NOT NULL DEFAULT ''",
    'primary_phone': "TEXT NOT NULL DEFAULT ''", 'secondary_phone': "TEXT NOT NULL DEFAULT ''",
    'staff_email': "TEXT NOT NULL DEFAULT ''", 'personal_email': "TEXT NOT NULL DEFAULT ''",
    'telegram_contact': "TEXT NOT NULL DEFAULT ''",
    'current_address': "TEXT NOT NULL DEFAULT ''", 'permanent_address': "TEXT NOT NULL DEFAULT ''",
    'house_number': "TEXT NOT NULL DEFAULT ''", 'street': "TEXT NOT NULL DEFAULT ''",
    'village': "TEXT NOT NULL DEFAULT ''", 'commune': "TEXT NOT NULL DEFAULT ''",
    'district': "TEXT NOT NULL DEFAULT ''", 'province': "TEXT NOT NULL DEFAULT ''",
    'country': "TEXT NOT NULL DEFAULT ''", 'postcode': "TEXT NOT NULL DEFAULT ''",
    'position': "TEXT NOT NULL DEFAULT ''", 'department': "TEXT NOT NULL DEFAULT ''",
    'campus': "TEXT NOT NULL DEFAULT ''",
    'employment_type': "TEXT NOT NULL DEFAULT ''",
    'employment_status': "TEXT NOT NULL DEFAULT 'active'",
    'hire_date': "TEXT NOT NULL DEFAULT ''", 'contract_end_date': "TEXT NOT NULL DEFAULT ''",
    'contract_type': "TEXT NOT NULL DEFAULT ''", 'salary_grade': "TEXT NOT NULL DEFAULT ''",
    'employee_code': "TEXT NOT NULL DEFAULT ''", 'badge_number': "TEXT NOT NULL DEFAULT ''",
    'supervisor_id': "TEXT NOT NULL DEFAULT ''", 'admin_remarks': "TEXT NOT NULL DEFAULT ''",
    'language_at_home': "TEXT NOT NULL DEFAULT ''",
    'preferred_communication_language': "TEXT NOT NULL DEFAULT ''",
    'general_admin_notes': "TEXT NOT NULL DEFAULT ''",
    'photo_document_id': "TEXT NOT NULL DEFAULT ''",
    'created_at': "TEXT NOT NULL DEFAULT ''", 'updated_at': "TEXT NOT NULL DEFAULT ''",
    'created_by': "TEXT NOT NULL DEFAULT ''", 'updated_by': "TEXT NOT NULL DEFAULT ''",
    'version': 'INTEGER NOT NULL DEFAULT 1',
}

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS staff_profiles (
  staff_id TEXT PRIMARY KEY,
  title TEXT NOT NULL DEFAULT '', first_name TEXT NOT NULL DEFAULT '',
  middle_name TEXT NOT NULL DEFAULT '', last_name TEXT NOT NULL DEFAULT '',
  full_name TEXT NOT NULL DEFAULT '', latin_name TEXT NOT NULL DEFAULT '',
  khmer_name TEXT NOT NULL DEFAULT '', preferred_name TEXT NOT NULL DEFAULT '',
  gender TEXT NOT NULL DEFAULT '', date_of_birth TEXT NOT NULL DEFAULT '',
  place_of_birth TEXT NOT NULL DEFAULT '', country_of_birth TEXT NOT NULL DEFAULT '',
  nationality TEXT NOT NULL DEFAULT '', second_nationality TEXT NOT NULL DEFAULT '',
  religion TEXT NOT NULL DEFAULT '', ethnicity TEXT NOT NULL DEFAULT '',
  national_id_number TEXT NOT NULL DEFAULT '',
  passport_number TEXT NOT NULL DEFAULT '', passport_issue_date TEXT NOT NULL DEFAULT '',
  passport_expiry_date TEXT NOT NULL DEFAULT '',
  primary_phone TEXT NOT NULL DEFAULT '', secondary_phone TEXT NOT NULL DEFAULT '',
  staff_email TEXT NOT NULL DEFAULT '', personal_email TEXT NOT NULL DEFAULT '',
  telegram_contact TEXT NOT NULL DEFAULT '',
  current_address TEXT NOT NULL DEFAULT '', permanent_address TEXT NOT NULL DEFAULT '',
  house_number TEXT NOT NULL DEFAULT '', street TEXT NOT NULL DEFAULT '',
  village TEXT NOT NULL DEFAULT '', commune TEXT NOT NULL DEFAULT '',
  district TEXT NOT NULL DEFAULT '', province TEXT NOT NULL DEFAULT '',
  country TEXT NOT NULL DEFAULT '', postcode TEXT NOT NULL DEFAULT '',
  position TEXT NOT NULL DEFAULT '', department TEXT NOT NULL DEFAULT '',
  campus TEXT NOT NULL DEFAULT '',
  employment_type TEXT NOT NULL DEFAULT '',
  employment_status TEXT NOT NULL DEFAULT 'active',
  hire_date TEXT NOT NULL DEFAULT '', contract_end_date TEXT NOT NULL DEFAULT '',
  contract_type TEXT NOT NULL DEFAULT '', salary_grade TEXT NOT NULL DEFAULT '',
  employee_code TEXT NOT NULL DEFAULT '', badge_number TEXT NOT NULL DEFAULT '',
  supervisor_id TEXT NOT NULL DEFAULT '', admin_remarks TEXT NOT NULL DEFAULT '',
  language_at_home TEXT NOT NULL DEFAULT '',
  preferred_communication_language TEXT NOT NULL DEFAULT '',
  general_admin_notes TEXT NOT NULL DEFAULT '',
  photo_document_id TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT '',
  created_by TEXT NOT NULL DEFAULT '', updated_by TEXT NOT NULL DEFAULT '',
  version INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS staff_employment_history (
  history_id TEXT PRIMARY KEY,
  staff_id TEXT NOT NULL,
  position TEXT NOT NULL DEFAULT '',
  department TEXT NOT NULL DEFAULT '',
  campus TEXT NOT NULL DEFAULT '',
  start_date TEXT NOT NULL DEFAULT '',
  end_date TEXT NOT NULL DEFAULT '',
  reason TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT '', created_by TEXT NOT NULL DEFAULT '',
  FOREIGN KEY (staff_id) REFERENCES staff_profiles(staff_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS staff_academic_qualifications (
  qualification_id TEXT PRIMARY KEY,
  staff_id TEXT NOT NULL,
  degree_level TEXT NOT NULL DEFAULT '',
  degree_title TEXT NOT NULL DEFAULT '',
  field_of_study TEXT NOT NULL DEFAULT '',
  institution TEXT NOT NULL DEFAULT '',
  country TEXT NOT NULL DEFAULT '',
  graduation_year TEXT NOT NULL DEFAULT '',
  verified INTEGER NOT NULL DEFAULT 0,
  verified_by TEXT NOT NULL DEFAULT '',
  verified_at TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT '', created_by TEXT NOT NULL DEFAULT '',
  FOREIGN KEY (staff_id) REFERENCES staff_profiles(staff_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS staff_teaching_assignments (
  assignment_id TEXT PRIMARY KEY,
  staff_id TEXT NOT NULL,
  class_id TEXT NOT NULL DEFAULT '',
  subject TEXT NOT NULL DEFAULT '',
  academic_year TEXT NOT NULL DEFAULT '',
  term TEXT NOT NULL DEFAULT '',
  is_primary INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT '', created_by TEXT NOT NULL DEFAULT '',
  FOREIGN KEY (staff_id) REFERENCES staff_profiles(staff_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS staff_administrative_responsibilities (
  responsibility_id TEXT PRIMARY KEY,
  staff_id TEXT NOT NULL,
  responsibility_role TEXT NOT NULL DEFAULT '',
  scope TEXT NOT NULL DEFAULT '',
  start_date TEXT NOT NULL DEFAULT '',
  end_date TEXT NOT NULL DEFAULT '',
  is_active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL DEFAULT '', created_by TEXT NOT NULL DEFAULT '',
  FOREIGN KEY (staff_id) REFERENCES staff_profiles(staff_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS staff_documents (
  document_id TEXT PRIMARY KEY,
  staff_id TEXT NOT NULL,
  file_name TEXT NOT NULL DEFAULT '',
  original_name TEXT NOT NULL DEFAULT '',
  mime_type TEXT NOT NULL DEFAULT '',
  size_bytes INTEGER NOT NULL DEFAULT 0,
  document_type TEXT NOT NULL DEFAULT '',
  description TEXT NOT NULL DEFAULT '',
  uploaded_at TEXT NOT NULL DEFAULT '', uploaded_by TEXT NOT NULL DEFAULT '',
  storage_path TEXT NOT NULL DEFAULT '',
  FOREIGN KEY (staff_id) REFERENCES staff_profiles(staff_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS staff_audit_log (
  audit_id TEXT PRIMARY KEY,
  staff_id TEXT NOT NULL,
  actor_id TEXT NOT NULL DEFAULT '', actor_name TEXT NOT NULL DEFAULT '',
  actor_role TEXT NOT NULL DEFAULT '', action TEXT NOT NULL DEFAULT '',
  details TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT '',
  FOREIGN KEY (staff_id) REFERENCES staff_profiles(staff_id) ON DELETE CASCADE
);
"""

SUPPORTED_TABLES = ('staff_profiles', 'staff_employment_history',
                    'staff_academic_qualifications', 'staff_teaching_assignments',
                    'staff_administrative_responsibilities', 'staff_documents',
                    'staff_audit_log')


def apply_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_SQL)
    for table in SUPPORTED_TABLES:
        for col, ddl in PROFILE_COLUMN_DDL.items():
            if table == 'staff_profiles':
                _add_column(conn, table, col, ddl)


def row_to_dict(row: sqlite3.Row) -> dict:
    return {k: row[k] for k in row.keys()}


def parse_json(value: Any, default=None) -> Any:
    if value is None or value == '':
        return default if default is not None else {}
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default if default is not None else {}


def profile_from_legacy(person: dict) -> dict:
    """Map a legacy overlay person dict into a staff profile shape."""
    first = norm(person.get('first_name') or person.get('name') or '')
    last = norm(person.get('last_name') or '')
    full = norm(person.get('full_name') or person.get('name') or '')
    if not full and first:
        full = (first + (' ' + last if last else '')).strip()
    if not first and full:
        first, _, last = split_full_name(full)
    return {
        'staff_id': norm(person.get('id') or person.get('staff_id') or new_key('STF')),
        'title': norm(person.get('title') or ''),
        'first_name': first, 'middle_name': norm(person.get('middle_name') or ''),
        'last_name': last, 'full_name': full,
        'latin_name': norm(person.get('latin_name') or ''),
        'khmer_name': norm(person.get('khmer_name') or ''),
        'preferred_name': norm(person.get('preferred_name') or ''),
        'gender': canonical_gender(person.get('gender') or ''),
        'date_of_birth': norm(person.get('date_of_birth') or ''),
        'place_of_birth': norm(person.get('place_of_birth') or ''),
        'country_of_birth': norm(person.get('country_of_birth') or ''),
        'nationality': norm(person.get('nationality') or ''),
        'second_nationality': norm(person.get('second_nationality') or ''),
        'religion': norm(person.get('religion') or ''),
        'ethnicity': norm(person.get('ethnicity') or ''),
        'national_id_number': norm(person.get('national_id_number') or ''),
        'passport_number': norm(person.get('passport_number') or ''),
        'passport_issue_date': norm(person.get('passport_issue_date') or ''),
        'passport_expiry_date': norm(person.get('passport_expiry_date') or ''),
        'primary_phone': norm(person.get('primary_phone') or person.get('phone') or ''),
        'secondary_phone': norm(person.get('secondary_phone') or ''),
        'staff_email': norm(person.get('staff_email') or person.get('email') or ''),
        'personal_email': norm(person.get('personal_email') or ''),
        'telegram_contact': norm(person.get('telegram_contact') or ''),
        'current_address': norm(person.get('current_address') or person.get('address') or ''),
        'permanent_address': norm(person.get('permanent_address') or ''),
        'house_number': norm(person.get('house_number') or ''),
        'street': norm(person.get('street') or ''),
        'village': norm(person.get('village') or ''),
        'commune': norm(person.get('commune') or ''),
        'district': norm(person.get('district') or ''),
        'province': norm(person.get('province') or ''),
        'country': norm(person.get('country') or ''),
        'postcode': norm(person.get('postcode') or ''),
        'position': norm(person.get('position') or person.get('role') or ''),
        'department': norm(person.get('department') or ''),
        'campus': norm(person.get('campus') or ''),
        'employment_type': norm(person.get('employment_type') or 'full_time'),
        'employment_status': norm(person.get('employment_status') or 'active'),
        'hire_date': norm(person.get('hire_date') or ''),
        'contract_end_date': norm(person.get('contract_end_date') or ''),
        'contract_type': norm(person.get('contract_type') or ''),
        'salary_grade': norm(person.get('salary_grade') or ''),
        'employee_code': norm(person.get('employee_code') or person.get('code') or ''),
        'badge_number': norm(person.get('badge_number') or ''),
        'supervisor_id': norm(person.get('supervisor_id') or ''),
        'admin_remarks': norm(person.get('admin_remarks') or person.get('remarks') or ''),
        'language_at_home': norm(person.get('language_at_home') or ''),
        'preferred_communication_language': norm(person.get('preferred_communication_language') or ''),
        'general_admin_notes': norm(person.get('general_admin_notes') or ''),
        'photo_document_id': norm(person.get('photo_document_id') or ''),
    }


def _conn_factory(db_path: Path):
    def _conn() -> sqlite3.Connection:
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys = ON')
        return conn
    return _conn
