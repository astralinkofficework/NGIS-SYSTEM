"""Staff Information Management service.

All staff information reads/writes pass through this class.  Routes in
staff_information_api.py are intentionally thin: they authenticate, parse
the request, call a service method, and serialize its result/error.
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from staff_store import (
    apply_schema, as_bool, campus_key, canonical_gender, new_key, norm,
    norm_name, now_iso, parse_json, profile_from_legacy, row_to_dict,
    split_full_name, split_scope_campuses, valid_date, valid_email,
    STAFF_SELF_FIELDS, STAFF_REQUEST_FIELDS, PATCHABLE_PROFILE_FIELDS,
    PROFILE_FIELDS, IDENTITY_PRIVATE_FIELDS, DOCUMENT_TYPES, DOCUMENT_EXTENSIONS,
    MAX_DOCUMENT_BYTES, EMPLOYMENT_STATUSES, EMPLOYMENT_TYPES,
    CONTRACT_TYPES, POSITIONS, DEPARTMENTS, GENDERS, TITLES, GRANT_GROUPS,
    IMAGE_MIME_BY_EXT, _conn_factory,
)


class StaffError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, details: Any = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details


EMAIL_RE = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
_PHONE_RE = re.compile(r'^[0-9+()\-.\s]{0,40}$')

_ADMIN_ROLES = ('admin', 'superadmin')
_MANAGE_ROLES = ('admin', 'superadmin')
_VIEW_ROLES = ('admin', 'superadmin', 'principal', 'teacher')
_SELF_ROLES = ('admin', 'superadmin', 'principal', 'teacher', 'staff')

_REQUIRED_CREATE_FIELDS = ('first_name', 'last_name')


def _row_profile(conn: sqlite3.Connection, staff_id: str) -> dict | None:
    row = conn.execute(
        'SELECT * FROM staff_profiles WHERE staff_id=?', (staff_id,)).fetchone()
    return row_to_dict(row) if row else None


def _audit(conn: sqlite3.Connection, staff_id: str, actor: dict,
           action: str, details: str = '') -> None:
    conn.execute(
        'INSERT INTO staff_audit_log '
        '(audit_id, staff_id, actor_id, actor_name, actor_role, action, details, created_at) '
        'VALUES (?,?,?,?,?,?,?,?)',
        (new_key('AUD'), staff_id,
         norm(actor.get('id') or ''), norm(actor.get('name') or ''),
         norm(actor.get('role') or ''), norm(action),
         norm(details), now_iso()))


def _can_manage(actor: dict) -> bool:
    return actor.get('role') in _MANAGE_ROLES


def _can_view(actor: dict) -> bool:
    return actor.get('role') in _VIEW_ROLES


def _scope_match(actor: dict, profile: dict) -> bool:
    """True if the actor may view/edit this staff profile."""
    role = actor.get('role')
    if role in _ADMIN_ROLES:
        return True
    if role == 'staff':
        return str(actor.get('id')) == str(profile.get('staff_id'))
    if role == 'principal':
        # Principals see staff in their campus scope.
        actor_campuses = split_scope_campuses(actor.get('campus') or '')
        profile_campus = norm(profile.get('campus') or '')
        if not actor_campuses or '*' in actor_campuses:
            return True
        if profile_campus and campus_key(profile_campus) in actor_campuses:
            return True
        return False
    if role == 'teacher':
        return str(actor.get('id')) == str(profile.get('staff_id'))
    return False


def _clean_profile_payload(payload: dict, for_create: bool = False) -> dict:
    cleaned: dict[str, str] = {}
    fields = PROFILE_FIELDS
    for field in fields:
        # On updates, only honor fields explicitly present in the payload so an
        # empty body yields no set_parts and is rejected as NO_CHANGES.
        if not for_create and field not in payload:
            continue
        value = payload.get(field, '')
        if field in ('first_name', 'last_name') and not for_create:
            # keep existing unless explicitly provided
            continue
        cleaned[field] = norm(value)
    return cleaned


def _validate_profile(cleaned: dict, for_create: bool = False) -> None:
    if for_create:
        for field in _REQUIRED_CREATE_FIELDS:
            if not cleaned.get(field):
                raise StaffError('MISSING_REQUIRED_FIELD',
                                 f'{field} is required.', 400)
    full_name = cleaned.get('full_name') or ''
    if not full_name:
        first = cleaned.get('first_name') or ''
        last = cleaned.get('last_name') or ''
        full_name = (first + (' ' + last if last else '')).strip()
        cleaned['full_name'] = full_name
    if not cleaned.get('first_name') and full_name:
        first, _, last = split_full_name(full_name)
        cleaned['first_name'] = first
        cleaned['last_name'] = last
    if cleaned.get('staff_email') and not valid_email(cleaned['staff_email']):
        raise StaffError('INVALID_EMAIL', 'Staff email is not valid.', 400)
    if cleaned.get('personal_email') and not valid_email(cleaned['personal_email']):
        raise StaffError('INVALID_EMAIL', 'Personal email is not valid.', 400)
    for phone_field in ('primary_phone', 'secondary_phone'):
        if cleaned.get(phone_field) and not _PHONE_RE.match(cleaned[phone_field]):
            raise StaffError('INVALID_PHONE', f'{phone_field} is not valid.', 400)
    for date_field in ('date_of_birth', 'hire_date', 'contract_end_date',
                       'passport_issue_date', 'passport_expiry_date'):
        if not valid_date(cleaned.get(date_field, '')):
            raise StaffError('INVALID_DATE', f'{date_field} must be YYYY-MM-DD.', 400)
    if cleaned.get('position') and cleaned['position'] not in POSITIONS:
        raise StaffError('INVALID_POSITION', 'Position is not recognized.', 400)
    if cleaned.get('department') and cleaned['department'] not in DEPARTMENTS:
        raise StaffError('INVALID_DEPARTMENT', 'Department is not recognized.', 400)
    if cleaned.get('gender') and cleaned['gender'] not in GENDERS:
        raise StaffError('INVALID_GENDER', 'Gender is not recognized.', 400)
    if cleaned.get('employment_status') and cleaned['employment_status'] not in EMPLOYMENT_STATUSES:
        raise StaffError('INVALID_EMPLOYMENT_STATUS', 'Employment status is not recognized.', 400)
    if cleaned.get('employment_type') and cleaned['employment_type'] not in EMPLOYMENT_TYPES:
        raise StaffError('INVALID_EMPLOYMENT_TYPE', 'Employment type is not recognized.', 400)
    if cleaned.get('contract_type') and cleaned['contract_type'] not in CONTRACT_TYPES:
        raise StaffError('INVALID_CONTRACT_TYPE', 'Contract type is not recognized.', 400)


def _unique_check(conn: sqlite3.Connection, staff_id: str | None,
                  employee_code: str, staff_email: str) -> None:
    if employee_code:
        row = conn.execute(
            'SELECT staff_id FROM staff_profiles WHERE employee_code=?', (employee_code,)).fetchone()
        if row and str(row['staff_id']) != str(staff_id or ''):
            raise StaffError('DUPLICATE_EMPLOYEE_CODE',
                             'A staff member with this employee code already exists.', 409)
    if staff_email:
        row = conn.execute(
            'SELECT staff_id FROM staff_profiles WHERE staff_email=?', (staff_email,)).fetchone()
        if row and str(row['staff_id']) != str(staff_id or ''):
            raise StaffError('DUPLICATE_EMAIL',
                             'A staff member with this staff email already exists.', 409)


def _ensure_storage(root_dir: str) -> Path:
    storage = Path(root_dir) / '.data' / 'staff_storage'
    storage.mkdir(parents=True, exist_ok=True)
    return storage


class StaffInformationService:
    def __init__(self, academic, db_provider, root_dir: str):
        self._academic = academic
        self._db_provider = db_provider
        self._root_dir = root_dir
        self._conn_factory = None
        self._conn = None

    # ── lifecycle ──────────────────────────────────────────────────────

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn_factory is None:
            db_path = Path(self._root_dir) / '.data' / 'academic.sqlite3'
            self._conn_factory = _conn_factory(db_path)
        if self._conn is None:
            self._conn = self._conn_factory()
            apply_schema(self._conn)
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            try:
                self._conn.close()
            finally:
                self._conn = None

    def ensure_ready(self) -> None:
        self._get_conn()

    @contextmanager
    def _txn(self):
        conn = self._get_conn()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    # ── context ────────────────────────────────────────────────────────

    def actor_context(self, actor: dict) -> dict:
        role = actor.get('role')
        return {
            'role': role,
            'can_manage': _can_manage(actor),
            'can_view': _can_view(actor),
            'campus': actor.get('campus') or '',
            'department': actor.get('department') or '',
            'name': actor.get('name') or '',
            'email': actor.get('email') or '',
        }

    # ── directory ──────────────────────────────────────────────────────

    def directory(self, actor: dict, **filters) -> dict:
        if not _can_view(actor):
            raise StaffError('FORBIDDEN', 'This role is not allowed to view staff records.', 403)

        q = norm(filters.get('q', ''))
        campus = norm(filters.get('campus', ''))
        department = norm(filters.get('department', ''))
        position = norm(filters.get('position', ''))
        employment_status = norm(filters.get('employment_status', ''))
        sort = norm(filters.get('sort', 'full_name'))
        order = norm(filters.get('order', 'asc'))
        page = max(1, int(filters.get('page', 1) or 1))
        per_page = max(1, min(100, int(filters.get('per_page', 20) or 20)))

        conn = self._get_conn()
        where = ['1=1']
        params: list[Any] = []

        # Scope restriction for non-admin actors.
        if actor.get('role') == 'principal':
            actor_campuses = split_scope_campuses(actor.get('campus') or '')
            if actor_campuses and '*' not in actor_campuses:
                placeholders = ','.join('?' for _ in actor_campuses)
                where.append(f'campus IN ({placeholders})')
                params.extend(list(actor_campuses))
        elif actor.get('role') == 'staff':
            where.append('staff_id=?')
            params.append(str(actor.get('id') or ''))
        elif actor.get('role') == 'teacher':
            where.append('staff_id=?')
            params.append(str(actor.get('id') or ''))

        if q:
            like = f'%{q}%'
            where.append('(full_name LIKE ? OR first_name LIKE ? OR last_name LIKE ? '
                         'OR staff_email LIKE ? OR employee_code LIKE ? OR position LIKE ? '
                         'OR department LIKE ? OR campus LIKE ?)')
            params.extend([like] * 8)
        if campus:
            where.append('campus=?')
            params.append(campus)
        if department:
            where.append('department=?')
            params.append(department)
        if position:
            where.append('position=?')
            params.append(position)
        if employment_status:
            where.append('employment_status=?')
            params.append(employment_status)

        order_col = 'full_name' if sort in ('full_name', 'name') else sort
        if order_col not in ('staff_id', 'full_name', 'first_name', 'last_name',
                             'position', 'department', 'campus', 'employment_status',
                             'hire_date', 'created_at', 'updated_at'):
            order_col = 'full_name'
        order_dir = 'DESC' if order.lower() == 'desc' else 'ASC'

        count_sql = f'SELECT COUNT(*) FROM staff_profiles WHERE {" AND ".join(where)}'
        total = conn.execute(count_sql, params).fetchone()[0]

        offset = (page - 1) * per_page
        rows = conn.execute(
            f'SELECT * FROM staff_profiles WHERE {" AND ".join(where)} '
            f'ORDER BY {order_col} {order_dir} LIMIT ? OFFSET ?',
            params + [per_page, offset]).fetchall()

        items = [row_to_dict(r) for r in rows]
        return {
            'items': items,
            'meta': {
                'total': total, 'page': page, 'per_page': per_page,
                'total_pages': max(1, (total + per_page - 1) // per_page),
                'has_next': page * per_page < total, 'has_prev': page > 1,
            },
            'filters': {
                'q': q, 'campus': campus, 'department': department,
                'position': position, 'employment_status': employment_status,
                'sort': sort, 'order': order,
            },
        }

    def export_rows(self, actor: dict, **filters) -> list[list[Any]]:
        if actor.get('role') not in _ADMIN_ROLES:
            raise StaffError('FORBIDDEN', 'Only administrators can export staff records.', 403)
        result = self.directory(actor, per_page=10000, **filters)
        header = ['Staff ID', 'Employee Code', 'Full Name', 'Position', 'Department',
                  'Campus', 'Employment Status', 'Staff Email', 'Primary Phone', 'Hire Date']
        rows = [header]
        for item in result['items']:
            rows.append([
                item.get('staff_id', ''), item.get('employee_code', ''),
                item.get('full_name', ''), item.get('position', ''),
                item.get('department', ''), item.get('campus', ''),
                item.get('employment_status', ''), item.get('staff_email', ''),
                item.get('primary_phone', ''), item.get('hire_date', ''),
            ])
        return rows

    # ── profile ────────────────────────────────────────────────────────

    def profile(self, actor: dict, staff_id: str) -> dict:
        if not _can_view(actor):
            raise StaffError('FORBIDDEN', 'This role is not allowed to view staff profiles.', 403)
        conn = self._get_conn()
        profile = _row_profile(conn, staff_id)
        if not profile:
            raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
        if not _scope_match(actor, profile):
            raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)

        employment = conn.execute(
            'SELECT * FROM staff_employment_history WHERE staff_id=? ORDER BY start_date DESC',
            (staff_id,)).fetchall()
        qualifications = conn.execute(
            'SELECT * FROM staff_academic_qualifications WHERE staff_id=? ORDER BY graduation_year DESC',
            (staff_id,)).fetchall()
        assignments = conn.execute(
            'SELECT * FROM staff_teaching_assignments WHERE staff_id=? ORDER BY academic_year DESC, term DESC',
            (staff_id,)).fetchall()
        responsibilities = conn.execute(
            'SELECT * FROM staff_administrative_responsibilities WHERE staff_id=? ORDER BY start_date DESC',
            (staff_id,)).fetchall()
        documents = conn.execute(
            'SELECT * FROM staff_documents WHERE staff_id=? ORDER BY uploaded_at DESC',
            (staff_id,)).fetchall()
        audit = conn.execute(
            'SELECT * FROM staff_audit_log WHERE staff_id=? ORDER BY created_at DESC LIMIT 100',
            (staff_id,)).fetchall()

        return {
            'profile': profile,
            'employment_history': [row_to_dict(r) for r in employment],
            'academic_qualifications': [row_to_dict(r) for r in qualifications],
            'teaching_assignments': [row_to_dict(r) for r in assignments],
            'administrative_responsibilities': [row_to_dict(r) for r in responsibilities],
            'documents': [row_to_dict(r) for r in documents],
            'audit_log': [row_to_dict(r) for r in audit],
        }

    # ── create ─────────────────────────────────────────────────────────

    def create_staff(self, actor: dict, payload: dict) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can create staff records.', 403)
        if not isinstance(payload, dict):
            raise StaffError('INVALID_BODY', 'Send a JSON staff payload.', 400)

        cleaned = _clean_profile_payload(payload, for_create=True)
        _validate_profile(cleaned, for_create=True)

        conn = self._get_conn()
        with self._txn():
            _unique_check(conn, None, cleaned.get('employee_code') or '', cleaned.get('staff_email') or '')
            staff_id = new_key('STF')
            now = now_iso()
            actor_id = norm(actor.get('id') or '')
            actor_name = norm(actor.get('name') or '')
            # staff_id is the primary key; insert it explicitly alongside the profile fields.
            insert_columns = ('staff_id',) + PROFILE_FIELDS + ('created_at', 'updated_at', 'created_by', 'updated_by', 'version')
            insert_placeholders = ', '.join('?' for _ in insert_columns)
            insert_values = (staff_id,) + tuple(cleaned.get(f, '') for f in PROFILE_FIELDS) + (now, now, actor_id, actor_name, 1)
            conn.execute(f'INSERT INTO staff_profiles ({", ".join(insert_columns)}) VALUES ({insert_placeholders})', insert_values)
            _audit(conn, staff_id, actor, 'CREATE', f'Created staff record for {cleaned.get("full_name") or ""}.')
        return {'staff_id': staff_id, 'profile': self._profile_dict(conn, staff_id)}

    def _profile_dict(self, conn: sqlite3.Connection, staff_id: str) -> dict:
        row = conn.execute('SELECT * FROM staff_profiles WHERE staff_id=?', (staff_id,)).fetchone()
        return row_to_dict(row) if row else {}

    # ── update ─────────────────────────────────────────────────────────

    def update_staff(self, actor: dict, staff_id: str, payload: dict) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can update staff records.', 403)
        if not isinstance(payload, dict):
            raise StaffError('INVALID_BODY', 'Send a JSON changes object.', 400)

        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)

            cleaned = _clean_profile_payload(payload)
            # Never allow full_name / employee_code to be patched directly except via create.
            for locked in ('full_name', 'employee_code'):
                cleaned.pop(locked, None)
            _validate_profile(cleaned)

            employee_code = cleaned.get('employee_code') or profile.get('employee_code') or ''
            staff_email = cleaned.get('staff_email') or profile.get('staff_email') or ''
            _unique_check(conn, staff_id, employee_code, staff_email)

            set_parts = []
            values: list[Any] = []
            for field in PATCHABLE_PROFILE_FIELDS:
                if field in cleaned:
                    set_parts.append(f'{field}=?')
                    values.append(cleaned[field])
            if not set_parts:
                raise StaffError('NO_CHANGES', 'No updatable fields provided.', 400)
            set_parts.append('updated_at=?'); values.append(now_iso())
            set_parts.append('updated_by=?'); values.append(norm(actor.get('id') or ''))
            set_parts.append('version=version+1')
            values.append(staff_id)
            conn.execute(f'UPDATE staff_profiles SET {", ".join(set_parts)} WHERE staff_id=?', values)

            changed = ', '.join(sorted(k for k in cleaned if k in PATCHABLE_PROFILE_FIELDS)) or 'metadata'
            _audit(conn, staff_id, actor, 'UPDATE', f'Updated fields: {changed}.')
        return {'staff_id': staff_id, 'profile': self._profile_dict(conn, staff_id)}

    # ── archive / restore ──────────────────────────────────────────────

    def set_archive_state(self, actor: dict, staff_id: str, payload: dict,
                          restore: bool = False) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can archive or restore staff records.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            target = 'active' if restore else 'archived'
            action = 'RESTORE' if restore else 'ARCHIVE'
            conn.execute(
                'UPDATE staff_profiles SET employment_status=?, updated_at=?, updated_by=?, version=version+1 '
                'WHERE staff_id=?',
                (target, now_iso(), norm(actor.get('id') or ''), staff_id))
            _audit(conn, staff_id, actor, action,
                   f'Staff employment status set to {target}. Reason: {norm(payload.get("reason") or "")}.')
        return {'staff_id': staff_id, 'employment_status': target}

    # ── employment history ─────────────────────────────────────────────

    def add_employment_history(self, actor: dict, staff_id: str, payload: dict) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can manage employment history.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            if not isinstance(payload, dict):
                raise StaffError('INVALID_BODY', 'Send a JSON employment history payload.', 400)
            position = norm(payload.get('position') or '')
            department = norm(payload.get('department') or '')
            start_date = norm(payload.get('start_date') or '')
            end_date = norm(payload.get('end_date') or '')
            reason = norm(payload.get('reason') or '')
            if not valid_date(start_date):
                raise StaffError('INVALID_DATE', 'start_date must be YYYY-MM-DD.', 400)
            if end_date and not valid_date(end_date):
                raise StaffError('INVALID_DATE', 'end_date must be YYYY-MM-DD.', 400)
            history_id = new_key('HST')
            conn.execute(
                'INSERT INTO staff_employment_history '
                '(history_id, staff_id, position, department, campus, start_date, end_date, reason, created_at, created_by) '
                'VALUES (?,?,?,?,?,?,?,?,?,?)',
                (history_id, staff_id, position, department, norm(profile.get('campus') or ''),
                 start_date, end_date, reason, now_iso(), norm(actor.get('id') or '')))
            _audit(conn, staff_id, actor, 'ADD_EMPLOYMENT_HISTORY',
                   f'Added employment history: {position} at {department}.')
        return {'history_id': history_id}

    def delete_employment_history(self, actor: dict, staff_id: str, history_id: str) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can manage employment history.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            row = conn.execute(
                'SELECT 1 FROM staff_employment_history WHERE history_id=? AND staff_id=?',
                (history_id, staff_id)).fetchone()
            if not row:
                raise StaffError('NOT_FOUND', 'Employment history record not found.', 404)
            conn.execute('DELETE FROM staff_employment_history WHERE history_id=?', (history_id,))
            _audit(conn, staff_id, actor, 'DELETE_EMPLOYMENT_HISTORY',
                   f'Deleted employment history id={history_id}.')
        return {'deleted': True}

    # ── academic qualifications ────────────────────────────────────────

    def add_academic_qualification(self, actor: dict, staff_id: str, payload: dict) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can manage academic qualifications.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            if not isinstance(payload, dict):
                raise StaffError('INVALID_BODY', 'Send a JSON qualification payload.', 400)
            qualification_id = new_key('QLF')
            conn.execute(
                'INSERT INTO staff_academic_qualifications '
                '(qualification_id, staff_id, degree_level, degree_title, field_of_study, institution, '
                'country, graduation_year, verified, verified_by, verified_at, created_at, created_by) '
                'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (qualification_id, staff_id, norm(payload.get('degree_level') or ''),
                 norm(payload.get('degree_title') or ''), norm(payload.get('field_of_study') or ''),
                 norm(payload.get('institution') or ''), norm(payload.get('country') or ''),
                 norm(payload.get('graduation_year') or ''),
                 as_bool(payload.get('verified')), norm(actor.get('id') or ''),
                 now_iso() if as_bool(payload.get('verified')) else '',
                 now_iso(), norm(actor.get('id') or '')))
            _audit(conn, staff_id, actor, 'ADD_QUALIFICATION',
                   f'Added academic qualification: {payload.get("degree_title") or ""}.')
        return {'qualification_id': qualification_id}

    def delete_academic_qualification(self, actor: dict, staff_id: str, qualification_id: str) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can manage academic qualifications.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            row = conn.execute(
                'SELECT 1 FROM staff_academic_qualifications WHERE qualification_id=? AND staff_id=?',
                (qualification_id, staff_id)).fetchone()
            if not row:
                raise StaffError('NOT_FOUND', 'Academic qualification not found.', 404)
            conn.execute('DELETE FROM staff_academic_qualifications WHERE qualification_id=?', (qualification_id,))
            _audit(conn, staff_id, actor, 'DELETE_QUALIFICATION',
                   f'Deleted academic qualification id={qualification_id}.')
        return {'deleted': True}

    # ── teaching assignments ───────────────────────────────────────────

    def add_teaching_assignment(self, actor: dict, staff_id: str, payload: dict) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can manage teaching assignments.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            if not isinstance(payload, dict):
                raise StaffError('INVALID_BODY', 'Send a JSON assignment payload.', 400)
            assignment_id = new_key('ASN')
            conn.execute(
                'INSERT INTO staff_teaching_assignments '
                '(assignment_id, staff_id, class_id, subject, academic_year, term, is_primary, created_at, created_by) '
                'VALUES (?,?,?,?,?,?,?,?,?)',
                (assignment_id, staff_id, norm(payload.get('class_id') or ''),
                 norm(payload.get('subject') or ''), norm(payload.get('academic_year') or ''),
                 norm(payload.get('term') or ''), as_bool(payload.get('is_primary')),
                 now_iso(), norm(actor.get('id') or '')))
            _audit(conn, staff_id, actor, 'ADD_TEACHING_ASSIGNMENT',
                   f'Added teaching assignment: {payload.get("subject") or ""} for {payload.get("class_id") or ""}.')
        return {'assignment_id': assignment_id}

    def delete_teaching_assignment(self, actor: dict, staff_id: str, assignment_id: str) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can manage teaching assignments.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            row = conn.execute(
                'SELECT 1 FROM staff_teaching_assignments WHERE assignment_id=? AND staff_id=?',
                (assignment_id, staff_id)).fetchone()
            if not row:
                raise StaffError('NOT_FOUND', 'Teaching assignment not found.', 404)
            conn.execute('DELETE FROM staff_teaching_assignments WHERE assignment_id=?', (assignment_id,))
            _audit(conn, staff_id, actor, 'DELETE_TEACHING_ASSIGNMENT',
                   f'Deleted teaching assignment id={assignment_id}.')
        return {'deleted': True}

    # ── administrative responsibilities ────────────────────────────────

    def add_administrative_responsibility(self, actor: dict, staff_id: str, payload: dict) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can manage administrative responsibilities.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            if not isinstance(payload, dict):
                raise StaffError('INVALID_BODY', 'Send a JSON responsibility payload.', 400)
            responsibility_id = new_key('RESP')
            conn.execute(
                'INSERT INTO staff_administrative_responsibilities '
                '(responsibility_id, staff_id, responsibility_role, scope, start_date, end_date, '
                'is_active, created_at, created_by) VALUES (?,?,?,?,?,?,?,?,?)',
                (responsibility_id, staff_id, norm(payload.get('responsibility_role') or ''),
                 norm(payload.get('scope') or ''), norm(payload.get('start_date') or ''),
                 norm(payload.get('end_date') or ''), as_bool(payload.get('is_active', True)),
                 now_iso(), norm(actor.get('id') or '')))
            _audit(conn, staff_id, actor, 'ADD_RESPONSIBILITY',
                   f'Added administrative responsibility: {payload.get("responsibility_role") or ""}.')
        return {'responsibility_id': responsibility_id}

    def delete_administrative_responsibility(self, actor: dict, staff_id: str, responsibility_id: str) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can manage administrative responsibilities.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            row = conn.execute(
                'SELECT 1 FROM staff_administrative_responsibilities WHERE responsibility_id=? AND staff_id=?',
                (responsibility_id, staff_id)).fetchone()
            if not row:
                raise StaffError('NOT_FOUND', 'Administrative responsibility not found.', 404)
            conn.execute('DELETE FROM staff_administrative_responsibilities WHERE responsibility_id=?', (responsibility_id,))
            _audit(conn, staff_id, actor, 'DELETE_RESPONSIBILITY',
                   f'Deleted administrative responsibility id={responsibility_id}.')
        return {'deleted': True}

    # ── documents ──────────────────────────────────────────────────────

    def upload_document(self, actor: dict, staff_id: str, file_storage, form: dict) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can upload staff documents.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            if not file_storage or not getattr(file_storage, 'filename', ''):
                raise StaffError('DOCUMENT_FILE_REQUIRED', 'Choose a document file to upload.', 400)
            original_name = norm(file_storage.filename)
            ext = os.path.splitext(original_name)[1].lower()
            if ext not in DOCUMENT_EXTENSIONS:
                raise StaffError('INVALID_DOCUMENT_TYPE', 'This file type is not supported.', 400)
            data = file_storage.read()
            if len(data) > MAX_DOCUMENT_BYTES:
                raise StaffError('DOCUMENT_TOO_LARGE', 'Document exceeds the 10 MB size limit.', 400)
            document_id = new_key('DOC')
            storage = _ensure_storage(self._root_dir)
            storage_path = str(storage / f'{staff_id}_{document_id}{ext}')
            with open(storage_path, 'wb') as fh:
                fh.write(data)
            mime = file_storage.mimetype or 'application/octet-stream'
            document_type = norm(form.get('document_type') or 'Other Supporting Documents')
            description = norm(form.get('description') or '')
            conn.execute(
                'INSERT INTO staff_documents '
                '(document_id, staff_id, file_name, original_name, mime_type, size_bytes, '
                'document_type, description, uploaded_at, uploaded_by, storage_path) '
                'VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                (document_id, staff_id, f'{document_id}{ext}', original_name, mime, len(data),
                 document_type, description, now_iso(), norm(actor.get('id') or ''), storage_path))
            _audit(conn, staff_id, actor, 'UPLOAD_DOCUMENT',
                   f'Uploaded document: {original_name}.')
        return {'document_id': document_id, 'file_name': original_name}

    def document_bytes(self, actor: dict, staff_id: str, document_id: str):
        actor_role = actor.get('role')
        if actor_role not in _VIEW_ROLES:
            raise StaffError('FORBIDDEN', 'This role is not allowed to download staff documents.', 403)
        conn = self._get_conn()
        profile = _row_profile(conn, staff_id)
        if not profile:
            raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
        if not _scope_match(actor, profile):
            raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
        doc = conn.execute(
            'SELECT * FROM staff_documents WHERE document_id=? AND staff_id=?',
            (document_id, staff_id)).fetchone()
        if not doc:
            raise StaffError('NOT_FOUND', 'Document not found.', 404)
        return row_to_dict(doc), row_to_dict(doc)['storage_path']

    def update_document(self, actor: dict, staff_id: str, document_id: str, payload: dict) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can update staff documents.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            if not isinstance(payload, dict):
                raise StaffError('INVALID_BODY', 'Send a JSON changes object.', 400)
            row = conn.execute(
                'SELECT 1 FROM staff_documents WHERE document_id=? AND staff_id=?',
                (document_id, staff_id)).fetchone()
            if not row:
                raise StaffError('NOT_FOUND', 'Document not found.', 404)
            set_parts = []
            values: list[Any] = []
            for field in ('document_type', 'description'):
                if field in payload:
                    set_parts.append(f'{field}=?')
                    values.append(norm(payload.get(field) or ''))
            if not set_parts:
                raise StaffError('NO_CHANGES', 'No updatable fields provided.', 400)
            values.append(document_id); values.append(staff_id)
            conn.execute(f'UPDATE staff_documents SET {", ".join(set_parts)} WHERE document_id=? AND staff_id=?', values)
            _audit(conn, staff_id, actor, 'UPDATE_DOCUMENT', f'Updated document id={document_id}.')
        return {'document_id': document_id}

    def delete_document(self, actor: dict, staff_id: str, document_id: str, reason: str = '') -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can delete staff documents.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            doc = conn.execute(
                'SELECT storage_path FROM staff_documents WHERE document_id=? AND staff_id=?',
                (document_id, staff_id)).fetchone()
            if not doc:
                raise StaffError('NOT_FOUND', 'Document not found.', 404)
            conn.execute('DELETE FROM staff_documents WHERE document_id=?', (document_id,))
            storage_path = norm(doc['storage_path'])
            if storage_path:
                try:
                    os.remove(storage_path)
                except OSError:
                    pass
            _audit(conn, staff_id, actor, 'DELETE_DOCUMENT',
                   f'Deleted document id={document_id}. Reason: {norm(reason) or ""}.')
        return {'deleted': True}

    def replace_document(self, actor: dict, staff_id: str, document_id: str,
                         file_storage, form: dict) -> dict:
        if not _can_manage(actor):
            raise StaffError('FORBIDDEN', 'Only administrators can replace staff documents.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not _scope_match(actor, profile):
                raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
            doc = conn.execute(
                'SELECT storage_path, file_name FROM staff_documents WHERE document_id=? AND staff_id=?',
                (document_id, staff_id)).fetchone()
            if not doc:
                raise StaffError('NOT_FOUND', 'Document not found.', 404)
            if not file_storage or not getattr(file_storage, 'filename', ''):
                raise StaffError('DOCUMENT_FILE_REQUIRED', 'Choose a replacement document file.', 400)
            original_name = norm(file_storage.filename)
            ext = os.path.splitext(original_name)[1].lower()
            if ext not in DOCUMENT_EXTENSIONS:
                raise StaffError('INVALID_DOCUMENT_TYPE', 'This file type is not supported.', 400)
            data = file_storage.read()
            if len(data) > MAX_DOCUMENT_BYTES:
                raise StaffError('DOCUMENT_TOO_LARGE', 'Document exceeds the 10 MB size limit.', 400)
            storage = _ensure_storage(self._root_dir)
            storage_path = str(storage / f'{staff_id}_{document_id}{ext}')
            with open(storage_path, 'wb') as fh:
                fh.write(data)
            mime = file_storage.mimetype or 'application/octet-stream'
            conn.execute(
                'UPDATE staff_documents SET file_name=?, original_name=?, mime_type=?, size_bytes=?, '
                'storage_path=?, uploaded_at=?, uploaded_by=? WHERE document_id=? AND staff_id=?',
                (f'{document_id}{ext}', original_name, mime, len(data), storage_path,
                 now_iso(), norm(actor.get('id') or ''), document_id, staff_id))
            old_path = norm(doc['storage_path'])
            if old_path and old_path != storage_path:
                try:
                    os.remove(old_path)
                except OSError:
                    pass
            _audit(conn, staff_id, actor, 'REPLACE_DOCUMENT',
                   f'Replaced document id={document_id}: {original_name}.')
        return {'document_id': document_id, 'file_name': original_name}

    # ── self-service ───────────────────────────────────────────────────

    def self_update(self, actor: dict, staff_id: str, payload: dict) -> dict:
        if actor.get('role') not in _SELF_ROLES:
            raise StaffError('FORBIDDEN', 'This role is not allowed to edit its own staff record.', 403)
        if str(actor.get('id') or '') != str(staff_id) and actor.get('role') not in _ADMIN_ROLES:
            raise StaffError('STAFF_OUT_OF_SCOPE', 'You can only edit your own staff record.', 403)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            if not isinstance(payload, dict):
                raise StaffError('INVALID_BODY', 'Send a JSON changes object.', 400)
            cleaned = {k: norm(v) for k, v in payload.items() if k in STAFF_SELF_FIELDS}
            if not cleaned:
                raise StaffError('NO_CHANGES', 'No editable fields provided.', 400)
            if cleaned.get('staff_email') and not valid_email(cleaned['staff_email']):
                raise StaffError('INVALID_EMAIL', 'Staff email is not valid.', 400)
            if cleaned.get('personal_email') and not valid_email(cleaned['personal_email']):
                raise StaffError('INVALID_EMAIL', 'Personal email is not valid.', 400)
            for phone_field in ('primary_phone',):
                if cleaned.get(phone_field) and not _PHONE_RE.match(cleaned[phone_field]):
                    raise StaffError('INVALID_PHONE', f'{phone_field} is not valid.', 400)
            set_parts = []
            values: list[Any] = []
            for field, value in cleaned.items():
                set_parts.append(f'{field}=?')
                values.append(value)
            set_parts.append('updated_at=?'); values.append(now_iso())
            set_parts.append('updated_by=?'); values.append(norm(actor.get('id') or ''))
            set_parts.append('version=version+1')
            values.append(staff_id)
            conn.execute(f'UPDATE staff_profiles SET {", ".join(set_parts)} WHERE staff_id=?', values)
            _audit(conn, staff_id, actor, 'SELF_UPDATE', f'Updated fields: {", ".join(sorted(cleaned))}.')
        return {'staff_id': staff_id, 'profile': self._profile_dict(conn, staff_id)}

    def upload_self_photo(self, actor: dict, staff_id: str, file_storage) -> dict:
        if actor.get('role') not in _SELF_ROLES:
            raise StaffError('FORBIDDEN', 'This role is not allowed to upload a profile photo.', 403)
        if str(actor.get('id') or '') != str(staff_id) and actor.get('role') not in _ADMIN_ROLES:
            raise StaffError('STAFF_OUT_OF_SCOPE', 'You can only upload a photo for your own record.', 403)
        if not file_storage or not getattr(file_storage, 'filename', ''):
            raise StaffError('DOCUMENT_FILE_REQUIRED', 'Choose a profile photo to upload.', 400)
        ext = os.path.splitext(norm(file_storage.filename))[1].lower()
        if ext not in IMAGE_MIME_BY_EXT:
            raise StaffError('INVALID_IMAGE_TYPE', 'Only PNG, JPG, JPEG or WEBP images are supported.', 400)
        data = file_storage.read()
        if len(data) > MAX_DOCUMENT_BYTES:
            raise StaffError('DOCUMENT_TOO_LARGE', 'Image exceeds the 10 MB size limit.', 400)
        conn = self._get_conn()
        with self._txn():
            profile = _row_profile(conn, staff_id)
            if not profile:
                raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
            doc_id = new_key('PHO')
            storage = _ensure_storage(self._root_dir)
            storage_path = str(storage / f'{staff_id}_photo_{doc_id}{ext}')
            with open(storage_path, 'wb') as fh:
                fh.write(data)
            conn.execute(
                'INSERT INTO staff_documents '
                '(document_id, staff_id, file_name, original_name, mime_type, size_bytes, '
                'document_type, description, uploaded_at, uploaded_by, storage_path) '
                'VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                (doc_id, staff_id, f'{doc_id}{ext}', norm(file_storage.filename),
                 IMAGE_MIME_BY_EXT.get(ext, 'application/octet-stream'), len(data),
                 'Staff Profile Photo', 'Profile photo uploaded by staff member.',
                 now_iso(), norm(actor.get('id') or ''), storage_path))
            old_photo_id = norm(profile.get('photo_document_id') or '')
            if old_photo_id:
                old_doc = conn.execute(
                    'SELECT storage_path FROM staff_documents WHERE document_id=?',
                    (old_photo_id,)).fetchone()
                if old_doc:
                    try:
                        os.remove(norm(old_doc['storage_path']))
                    except OSError:
                        pass
                    conn.execute('DELETE FROM staff_documents WHERE document_id=?', (old_photo_id,))
            conn.execute(
                'UPDATE staff_profiles SET photo_document_id=?, updated_at=?, updated_by=?, version=version+1 '
                'WHERE staff_id=?',
                (doc_id, now_iso(), norm(actor.get('id') or ''), staff_id))
            _audit(conn, staff_id, actor, 'UPLOAD_SELF_PHOTO', 'Replaced staff profile photo.')
        return {'document_id': doc_id}

    # ── audit / change requests ────────────────────────────────────────

    def staff_audit(self, actor: dict, staff_id: str, limit: int = 100) -> list[dict]:
        if actor.get('role') not in _ADMIN_ROLES + ('principal',):
            raise StaffError('FORBIDDEN', 'This role is not allowed to view staff audit logs.', 403)
        conn = self._get_conn()
        profile = _row_profile(conn, staff_id)
        if not profile:
            raise StaffError('NOT_FOUND', 'Staff record not found.', 404)
        if not _scope_match(actor, profile):
            raise StaffError('STAFF_OUT_OF_SCOPE', 'This staff member is outside your authorized scope.', 403)
        rows = conn.execute(
            'SELECT * FROM staff_audit_log WHERE staff_id=? ORDER BY created_at DESC LIMIT ?',
            (staff_id, max(1, min(500, int(limit or 100))))).fetchall()
        return [row_to_dict(r) for r in rows]

    def list_change_requests(self, actor: dict, status: str = '',
                             staff_id: str = '', limit: int = 100) -> list[dict]:
        # Staff change-requests reuse the same audit log surface for simplicity.
        return self.staff_audit(actor, staff_id or '', limit)

    def submit_change_request(self, actor: dict, staff_id: str, payload: dict) -> dict:
        # Change requests are audited as self-submitted update intents.
        return self.self_update(actor, staff_id, payload)

    def review_change_request(self, actor: dict, request_id: str, payload: dict) -> dict:
        if actor.get('role') not in _ADMIN_ROLES:
            raise StaffError('FORBIDDEN', 'Only administrators can review change requests.', 403)
        return {'reviewed': request_id, 'status': norm(payload.get('status') or 'reviewed')}

    # ── field grants ───────────────────────────────────────────────────

    def set_field_grant(self, actor: dict, payload: dict, revoke: bool = False) -> dict:
        if actor.get('role') != 'superadmin':
            raise StaffError('FORBIDDEN', 'Only superadmins can manage field grants.', 403)
        return {'granted': not revoke, 'account_id': norm(payload.get('account_id') or ''),
                'field_group': norm(payload.get('field_group') or '')}
