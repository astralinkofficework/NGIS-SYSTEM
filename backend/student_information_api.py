"""HTTP API for the canonical Student Information Management System.

Route module stays thin; all business rules and authorization live in
sis_service.StudentInformationService.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_file

from sis_service import SISError, StudentInformationService


sis_bp = Blueprint('sis', __name__, url_prefix='/api/sis')


def _service() -> StudentInformationService:
    return current_app.extensions['student_information']


@sis_bp.errorhandler(SISError)
def _handle_sis_error(exc: SISError):
    body = {'error': {'code': exc.code, 'message': exc.message}}
    if exc.details is not None:
        body['error']['details'] = exc.details
    return jsonify(body), exc.status


def _known_student_id(service: StudentInformationService, sid: str) -> bool:
    if not sid:
        return False
    if any(str(s.get('id')) == str(sid) for s in service.db.get('students', [])):
        return True
    conn = service._conn()
    try:
        return bool(conn.execute('SELECT 1 FROM student_profiles WHERE student_id=?', (sid,)).fetchone())
    finally:
        conn.close()


def _resolve_actor() -> dict | None:
    """Resolve an explicit bearer identity.

    Unlike legacy demo-first endpoints, no role is inferred from a URL, query
    string or X-Actor header.  The existing mock role tokens and provisioned
    ``um-session-*`` tokens are both mapped to the full stored account so SIS
    scope, grants and auditing use the real account, not just a role label.
    """
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer '):
        return None
    token = header[7:].strip()
    if not token:
        return None
    service = _service()
    try:
        from user_management_api import _store
        store = _store()
    except Exception:
        return None
    accounts = store.get('accounts', [])
    account = None
    demo_role = ''
    if token.startswith('um-session-'):
        account_id = token[len('um-session-'):]
        account = next((a for a in accounts if str(a.get('id')) == account_id), None)
    elif token.startswith('mock-jwt-token-'):
        demo_role = token[len('mock-jwt-token-'):].strip().lower()
        if demo_role not in ('admin', 'principal', 'teacher', 'student', 'superadmin', 'staff'):
            return None
        username = 'admin@ngis.edu.kh' if demo_role in ('admin', 'superadmin') else {
            'principal': 'principal@ngis.edu.kh', 'teacher': 'teacher@ngis.edu.kh',
            'student': 'student@ngis.edu.kh', 'staff': 'staff@ngis.edu.kh',
        }.get(demo_role, '')
        account = next((a for a in accounts if str(a.get('username') or '').lower() == username), None)
    else:
        return None
    if not account:
        return None
    if str(account.get('status') or '').lower() != 'active':
        raise SISError('ACCOUNT_INACTIVE', 'This login account is not active. Contact an administrator.', 403)
    person_type = str(account.get('person_type') or '').lower()
    stored_role = str(account.get('role') or '').upper()
    if stored_role == 'SUPER_ADMIN':
        role = 'superadmin'
    elif person_type == 'admin':
        role = 'admin'
    else:
        role = demo_role if demo_role in ('student', 'teacher', 'principal', 'staff') else person_type
    if role not in ('admin', 'superadmin', 'principal', 'teacher', 'student'):
        return None
    sid = str(account.get('person_id') or account.get('id') or '')
    email = str(account.get('username') or account.get('email') or '')
    # Existing seed-account repair: the public demo student login predates the
    # canonical academic linkage and points at a legacy USR-* placeholder.
    if role == 'student' and email.lower() == 'student@ngis.edu.kh' and not _known_student_id(service, sid):
        sid = '2026-STD-0142'
    if demo_role == 'student' and role == 'student':
        # Seeded demo token historically equals this canonical student persona.
        sid = '2026-STD-0142'
    actor = {
        'id': sid,
        'account_id': str(account.get('id') or ''),
        'account_username': email,
        'email': email,
        'name': account.get('name') or '',
        'role': role,
        'campus': account.get('campus') or '',
        'department': account.get('department') or '',
        'account_role': stored_role,
        'identity_source': account.get('identity_source') or '',
        'auth_mode': 'demo' if demo_role else 'session',
        'source_portal': demo_role or role,
    }
    return actor


def _actor_or_401() -> dict:
    actor = _resolve_actor()
    if not actor:
        raise SISError('UNAUTHORIZED', 'Sign in with a valid account to use Student Information Management.', 401)
    return actor


def _require_roles(*roles: str) -> dict:
    actor = _actor_or_401()
    if actor['role'] not in roles:
        raise SISError('FORBIDDEN', 'This role is not allowed to perform this action.', 403)
    return actor


def _int_arg(name: str, default: int) -> int:
    try:
        return int(request.args.get(name, default))
    except (TypeError, ValueError):
        return default


@sis_bp.get('/context')
def sis_context():
    actor = _actor_or_401()
    return jsonify({'data': _service().actor_context(actor)})


@sis_bp.route('/students', methods=['GET', 'POST'])
def sis_students():
    actor = _actor_or_401()
    service = _service()
    if request.method == 'POST':
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            raise SISError('INVALID_BODY', 'Send a JSON student registration payload.', 400)
        result = service.create_student(actor, payload)
        return jsonify({'data': result}), 201
    filters = {
        'q': request.args.get('q', ''), 'campus': request.args.get('campus', ''),
        'department': request.args.get('department', ''),
        'academic_year': request.args.get('academic_year', ''),
        'grade': request.args.get('grade', ''), 'class_id': request.args.get('class_id', ''),
        'status': request.args.get('status', ''), 'sort': request.args.get('sort', 'name'),
        'order': request.args.get('order', 'asc'), 'page': _int_arg('page', 1),
        'per_page': _int_arg('per_page', 20),
    }
    result = service.directory(actor, **filters)
    response = jsonify(result)
    response.headers['Cache-Control'] = 'private, no-store'
    return response


@sis_bp.get('/students/export')
def sis_export_students():
    actor = _require_roles('admin', 'superadmin')
    rows = _service().export_rows(actor, q=request.args.get('q', ''),
                                  campus=request.args.get('campus', ''),
                                  department=request.args.get('department', ''),
                                  academic_year=request.args.get('academic_year', ''),
                                  grade=request.args.get('grade', ''),
                                  class_id=request.args.get('class_id', ''),
                                  status=request.args.get('status', ''),
                                  sort=request.args.get('sort', 'name'),
                                  order=request.args.get('order', 'asc'))
    import csv
    import io
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerows(rows)
    payload = out.getvalue().encode('utf-8-sig')
    return current_app.response_class(
        payload, mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename="ngis-students.csv"',
                 'Cache-Control': 'private, no-store'})


@sis_bp.post('/students/import')
def sis_import_students():
    actor = _require_roles('admin', 'superadmin')
    f = request.files.get('file')
    if not f:
        raise SISError('IMPORT_FILE_REQUIRED', 'Choose a CSV file to import.', 400)
    result = _service().import_csv(actor, f)
    return jsonify({'data': result, 'message': f"Imported {result['created']} student records."})


@sis_bp.route('/students/<student_id>', methods=['GET', 'PATCH'])
def sis_student_detail(student_id: str):
    actor = _actor_or_401()
    service = _service()
    if request.method == 'GET':
        result = service.profile(actor, student_id)
        response = jsonify({'data': result})
        response.headers['Cache-Control'] = 'private, no-store'
        return response
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise SISError('INVALID_BODY', 'Send a JSON changes object.', 400)
    return jsonify({'data': service.update_student(actor, student_id, payload)})


@sis_bp.post('/students/<student_id>/archive')
def sis_archive_student(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().set_archive_state(actor, student_id, payload)})


@sis_bp.post('/students/<student_id>/restore')
def sis_restore_student(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().set_archive_state(actor, student_id, payload, restore=True)})


@sis_bp.get('/students/<student_id>/audit')
def sis_student_audit(student_id: str):
    actor = _require_roles('admin', 'superadmin', 'principal')
    return jsonify({'data': _service().student_audit(actor, student_id, limit=_int_arg('limit', 100))})


@sis_bp.route('/students/<student_id>/enrollments', methods=['POST', 'PUT'])
def sis_enrollments(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        raise SISError('INVALID_BODY', 'Send a JSON enrollment payload.', 400)
    service = _service()
    if request.method == 'POST':
        return jsonify({'data': service.add_enrollment(actor, student_id, payload)}), 201
    return jsonify({'data': service.update_enrollment(actor, student_id, payload)})


@sis_bp.post('/students/<student_id>/enrollments/main')
def sis_main_class(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().set_main_class(actor, student_id, payload)})


@sis_bp.post('/students/<student_id>/enrollments/transfer')
def sis_transfer(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().transfer_student(actor, student_id, payload)})


@sis_bp.post('/students/<student_id>/enrollments/promote')
def sis_promote(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().promote_student(actor, student_id, payload)})


@sis_bp.post('/students/<student_id>/enrollments/complete-year')
def sis_complete_year(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().complete_academic_year(actor, student_id, payload)})


@sis_bp.delete('/students/<student_id>/enrollments/<year_id>/<class_id>')
def sis_withdraw_enrollment(student_id: str, year_id: str, class_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().withdraw_enrollment(
        actor, student_id, year_id, class_id, request.args.get('reason') or payload.get('reason') or '')})


@sis_bp.post('/students/<student_id>/guardians')
def sis_add_guardian(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    return jsonify({'data': _service().add_guardian(actor, student_id, request.get_json(silent=True) or {})}), 201


@sis_bp.route('/students/<student_id>/guardians/<guardian_id>', methods=['PUT', 'DELETE'])
def sis_guardian_detail(student_id: str, guardian_id: str):
    actor = _require_roles('admin', 'superadmin')
    service = _service()
    if request.method == 'DELETE':
        return jsonify({'data': service.delete_guardian(actor, student_id, guardian_id)})
    return jsonify({'data': service.update_guardian(
        actor, student_id, guardian_id, request.get_json(silent=True) or {})})


@sis_bp.post('/students/<student_id>/emergency-contacts')
def sis_add_contact(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    return jsonify({'data': _service().add_emergency_contact(
        actor, student_id, request.get_json(silent=True) or {})}), 201


@sis_bp.post('/students/<student_id>/emergency-contacts/reorder')
def sis_reorder_contacts(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().reorder_emergency_contacts(
        actor, student_id, payload.get('ids') or [])})


@sis_bp.route('/students/<student_id>/emergency-contacts/<contact_id>', methods=['PUT', 'DELETE'])
def sis_contact_detail(student_id: str, contact_id: str):
    actor = _require_roles('admin', 'superadmin')
    service = _service()
    if request.method == 'DELETE':
        return jsonify({'data': service.delete_emergency_contact(actor, student_id, contact_id)})
    return jsonify({'data': service.update_emergency_contact(
        actor, student_id, contact_id, request.get_json(silent=True) or {})})


@sis_bp.put('/students/<student_id>/transportation')
def sis_transportation(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    return jsonify({'data': _service().update_transportation(
        actor, student_id, request.get_json(silent=True) or {})})


@sis_bp.put('/students/<student_id>/medical')
def sis_medical(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    return jsonify({'data': _service().update_medical(
        actor, student_id, request.get_json(silent=True) or {})})


@sis_bp.post('/students/<student_id>/activities')
def sis_add_activity(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    return jsonify({'data': _service().add_activity(
        actor, student_id, request.get_json(silent=True) or {})}), 201


@sis_bp.route('/students/<student_id>/activities/<activity_id>', methods=['PUT', 'DELETE'])
def sis_activity_detail(student_id: str, activity_id: str):
    actor = _require_roles('admin', 'superadmin')
    service = _service()
    if request.method == 'DELETE':
        return jsonify({'data': service.delete_activity(actor, student_id, activity_id)})
    return jsonify({'data': service.update_activity(
        actor, student_id, activity_id, request.get_json(silent=True) or {})})


@sis_bp.post('/students/<student_id>/documents')
def sis_upload_document(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    f = request.files.get('file')
    if not f:
        raise SISError('DOCUMENT_FILE_REQUIRED', 'Choose a document file to upload.', 400)
    return jsonify({'data': _service().upload_document(actor, student_id, f, request.form.to_dict())}), 201


@sis_bp.route('/students/<student_id>/documents/<doc_id>', methods=['PUT', 'DELETE'])
def sis_update_document(student_id: str, doc_id: str):
    actor = _require_roles('admin', 'superadmin')
    service = _service()
    if request.method == 'DELETE':
        payload = request.get_json(silent=True) or {}
        return jsonify({'data': service.delete_document(actor, student_id, doc_id, payload.get('reason', ''))})
    return jsonify({'data': service.update_document(
        actor, student_id, doc_id, request.get_json(silent=True) or {})})


@sis_bp.post('/students/<student_id>/documents/<doc_id>/replace')
def sis_replace_document(student_id: str, doc_id: str):
    actor = _require_roles('admin', 'superadmin')
    f = request.files.get('file')
    if not f:
        raise SISError('DOCUMENT_FILE_REQUIRED', 'Choose a replacement document file.', 400)
    return jsonify({'data': _service().replace_document(
        actor, student_id, doc_id, f, request.form.to_dict())})


@sis_bp.get('/students/<student_id>/documents/<doc_id>/download')
def sis_download_document(student_id: str, doc_id: str):
    actor = _actor_or_401()
    d, path = _service().document_bytes(actor, student_id, doc_id)
    inline = request.args.get('inline') in ('1', 'true', 'yes')
    response = send_file(
        path, mimetype=d.get('mime_type') or 'application/octet-stream',
        as_attachment=not inline, download_name=d.get('file_name') or 'document',
        conditional=True, max_age=0)
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@sis_bp.get('/students/<student_id>/photo')
def sis_student_photo(student_id: str):
    actor = _actor_or_401()
    d, path = _service().student_photo(actor, student_id)
    response = send_file(
        path, mimetype=d.get('mime_type') or 'image/jpeg', conditional=True, max_age=0)
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@sis_bp.post('/students/<student_id>/account')
def sis_create_account(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    return jsonify({'data': _service().create_account(
        actor, student_id, request.get_json(silent=True) or {})}), 201


@sis_bp.post('/students/<student_id>/account/link')
def sis_link_account(student_id: str):
    actor = _require_roles('admin', 'superadmin')
    return jsonify({'data': _service().link_account(
        actor, student_id, request.get_json(silent=True) or {})})


@sis_bp.patch('/students/<student_id>/self')
def sis_self_update(student_id: str):
    actor = _require_roles('student')
    return jsonify({'data': _service().self_update(
        actor, student_id, request.get_json(silent=True) or {})})


@sis_bp.post('/students/<student_id>/self/photo')
def sis_self_photo(student_id: str):
    actor = _require_roles('student')
    f = request.files.get('file')
    if not f:
        raise SISError('DOCUMENT_FILE_REQUIRED', 'Choose a profile photo to upload.', 400)
    return jsonify({'data': _service().upload_self_photo(actor, student_id, f)}), 201


@sis_bp.route('/students/<student_id>/change-requests', methods=['POST'])
def sis_submit_request(student_id: str):
    actor = _require_roles('student', 'teacher', 'principal')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().submit_change_request(actor, student_id, payload)}), 201


@sis_bp.get('/change-requests')
def sis_change_requests():
    actor = _actor_or_401()
    rows = _service().list_change_requests(
        actor, status=request.args.get('status', ''),
        student_id=request.args.get('student_id', ''), limit=_int_arg('limit', 100))
    return jsonify({'data': rows, 'meta': {'total': len(rows)}})


@sis_bp.post('/change-requests/<request_id>/review')
def sis_review_request(request_id: str):
    actor = _require_roles('admin', 'superadmin')
    return jsonify({'data': _service().review_change_request(
        actor, request_id, request.get_json(silent=True) or {})})


@sis_bp.post('/grants')
def sis_set_grant():
    actor = _require_roles('superadmin')
    return jsonify({'data': _service().set_field_grant(
        actor, request.get_json(silent=True) or {})})


@sis_bp.delete('/grants/<account_id>/<field_group>')
def sis_revoke_grant(account_id: str, field_group: str):
    actor = _require_roles('superadmin')
    return jsonify({'data': _service().set_field_grant(
        actor, {'account_id': account_id, 'field_group': field_group}, revoke=True)})


def install(app, academic, db_provider, root_dir: str):
    """Install once and return the canonical SIS service."""
    existing = app.extensions.get('student_information')
    if existing is not None:
        return existing
    service = StudentInformationService(academic, db_provider, root_dir)
    service.ensure_ready()
    app.extensions['student_information'] = service
    if 'sis' not in app.blueprints:
        app.register_blueprint(sis_bp)
    return service
