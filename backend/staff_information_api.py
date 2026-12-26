"""HTTP API for the canonical Staff Information Management System.

Route module stays thin; all business rules and authorization live in
staff_service.StaffInformationService.
"""
from __future__ import annotations

import csv
import io
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_file

from staff_service import StaffError, StaffInformationService


staff_bp = Blueprint('staff', __name__, url_prefix='/api/staff')


def _service() -> StaffInformationService:
    return current_app.extensions['staff_information']


@staff_bp.errorhandler(StaffError)
def _handle_staff_error(exc: StaffError):
    body = {'error': {'code': exc.code, 'message': exc.message}}
    if exc.details is not None:
        body['error']['details'] = exc.details
    return jsonify(body), exc.status


def _resolve_actor() -> dict | None:
    """Resolve an explicit bearer identity (same actor model as SIS)."""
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
        raise StaffError('ACCOUNT_INACTIVE', 'This login account is not active. Contact an administrator.', 403)
    person_type = str(account.get('person_type') or '').lower()
    stored_role = str(account.get('role') or '').upper()
    if stored_role == 'SUPER_ADMIN':
        role = 'superadmin'
    elif person_type == 'admin':
        role = 'admin'
    else:
        role = demo_role if demo_role in ('student', 'teacher', 'principal', 'staff') else person_type
    if role not in ('admin', 'superadmin', 'principal', 'teacher', 'staff'):
        return None
    sid = str(account.get('person_id') or account.get('id') or '')
    email = str(account.get('username') or account.get('email') or '')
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
        raise StaffError('UNAUTHORIZED', 'Sign in with a valid account to use Staff Information Management.', 401)
    return actor


def _require_roles(*roles: str) -> dict:
    actor = _actor_or_401()
    if actor['role'] not in roles:
        raise StaffError('FORBIDDEN', 'This role is not allowed to perform this action.', 403)
    return actor


def _int_arg(name: str, default: int) -> int:
    try:
        return int(request.args.get(name, default))
    except (TypeError, ValueError):
        return default


@staff_bp.get('/context')
def staff_context():
    actor = _actor_or_401()
    return jsonify({'data': _service().actor_context(actor)})


@staff_bp.route('/staff', methods=['GET', 'POST'])
def staff_directory():
    actor = _actor_or_401()
    service = _service()
    if request.method == 'POST':
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            raise StaffError('INVALID_BODY', 'Send a JSON staff registration payload.', 400)
        result = service.create_staff(actor, payload)
        return jsonify({'data': result}), 201
    filters = {
        'q': request.args.get('q', ''), 'campus': request.args.get('campus', ''),
        'department': request.args.get('department', ''),
        'position': request.args.get('position', ''),
        'employment_status': request.args.get('employment_status', ''),
        'sort': request.args.get('sort', 'full_name'),
        'order': request.args.get('order', 'asc'),
        'page': _int_arg('page', 1),
        'per_page': _int_arg('per_page', 20),
    }
    result = service.directory(actor, **filters)
    response = jsonify(result)
    response.headers['Cache-Control'] = 'private, no-store'
    return response


@staff_bp.get('/staff/export')
def staff_export():
    actor = _require_roles('admin', 'superadmin')
    rows = _service().export_rows(actor, q=request.args.get('q', ''),
                                  campus=request.args.get('campus', ''),
                                  department=request.args.get('department', ''),
                                  position=request.args.get('position', ''),
                                  employment_status=request.args.get('employment_status', ''),
                                  sort=request.args.get('sort', 'full_name'),
                                  order=request.args.get('order', 'asc'))
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerows(rows)
    payload = out.getvalue().encode('utf-8-sig')
    return current_app.response_class(
        payload, mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename="ngis-staff.csv"',
                 'Cache-Control': 'private, no-store'})


@staff_bp.route('/staff/<staff_id>', methods=['GET', 'PATCH'])
def staff_detail(staff_id: str):
    actor = _actor_or_401()
    service = _service()
    if request.method == 'GET':
        result = service.profile(actor, staff_id)
        response = jsonify({'data': result})
        response.headers['Cache-Control'] = 'private, no-store'
        return response
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise StaffError('INVALID_BODY', 'Send a JSON changes object.', 400)
    return jsonify({'data': service.update_staff(actor, staff_id, payload)})


@staff_bp.post('/staff/<staff_id>/archive')
def staff_archive(staff_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().set_archive_state(actor, staff_id, payload)})


@staff_bp.post('/staff/<staff_id>/restore')
def staff_restore(staff_id: str):
    actor = _require_roles('admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().set_archive_state(actor, staff_id, payload, restore=True)})


@staff_bp.get('/staff/<staff_id>/audit')
def staff_audit(staff_id: str):
    actor = _require_roles('admin', 'superadmin', 'principal')
    return jsonify({'data': _service().staff_audit(actor, staff_id, limit=_int_arg('limit', 100))})


@staff_bp.route('/staff/<staff_id>/employment-history', methods=['POST', 'DELETE'])
def staff_employment_history(staff_id: str):
    actor = _require_roles('admin', 'superadmin')
    service = _service()
    if request.method == 'POST':
        payload = request.get_json(silent=True) or {}
        if not isinstance(payload, dict):
            raise StaffError('INVALID_BODY', 'Send a JSON employment history payload.', 400)
        return jsonify({'data': service.add_employment_history(actor, staff_id, payload)}), 201
    history_id = request.args.get('history_id') or ''
    if not history_id:
        raise StaffError('MISSING_ID', 'history_id is required.', 400)
    return jsonify({'data': service.delete_employment_history(actor, staff_id, history_id)})


@staff_bp.route('/staff/<staff_id>/academic-qualifications', methods=['POST', 'DELETE'])
def staff_academic_qualifications(staff_id: str):
    actor = _require_roles('admin', 'superadmin')
    service = _service()
    if request.method == 'POST':
        payload = request.get_json(silent=True) or {}
        if not isinstance(payload, dict):
            raise StaffError('INVALID_BODY', 'Send a JSON qualification payload.', 400)
        return jsonify({'data': service.add_academic_qualification(actor, staff_id, payload)}), 201
    qualification_id = request.args.get('qualification_id') or ''
    if not qualification_id:
        raise StaffError('MISSING_ID', 'qualification_id is required.', 400)
    return jsonify({'data': service.delete_academic_qualification(actor, staff_id, qualification_id)})


@staff_bp.route('/staff/<staff_id>/teaching-assignments', methods=['POST', 'DELETE'])
def staff_teaching_assignments(staff_id: str):
    actor = _require_roles('admin', 'superadmin')
    service = _service()
    if request.method == 'POST':
        payload = request.get_json(silent=True) or {}
        if not isinstance(payload, dict):
            raise StaffError('INVALID_BODY', 'Send a JSON assignment payload.', 400)
        return jsonify({'data': service.add_teaching_assignment(actor, staff_id, payload)}), 201
    assignment_id = request.args.get('assignment_id') or ''
    if not assignment_id:
        raise StaffError('MISSING_ID', 'assignment_id is required.', 400)
    return jsonify({'data': service.delete_teaching_assignment(actor, staff_id, assignment_id)})


@staff_bp.route('/staff/<staff_id>/administrative-responsibilities', methods=['POST', 'DELETE'])
def staff_administrative_responsibilities(staff_id: str):
    actor = _require_roles('admin', 'superadmin')
    service = _service()
    if request.method == 'POST':
        payload = request.get_json(silent=True) or {}
        if not isinstance(payload, dict):
            raise StaffError('INVALID_BODY', 'Send a JSON responsibility payload.', 400)
        return jsonify({'data': service.add_administrative_responsibility(actor, staff_id, payload)}), 201
    responsibility_id = request.args.get('responsibility_id') or ''
    if not responsibility_id:
        raise StaffError('MISSING_ID', 'responsibility_id is required.', 400)
    return jsonify({'data': service.delete_administrative_responsibility(actor, staff_id, responsibility_id)})


@staff_bp.post('/staff/<staff_id>/documents')
def staff_upload_document(staff_id: str):
    actor = _require_roles('admin', 'superadmin')
    f = request.files.get('file')
    if not f:
        raise StaffError('DOCUMENT_FILE_REQUIRED', 'Choose a document file to upload.', 400)
    return jsonify({'data': _service().upload_document(actor, staff_id, f, request.form.to_dict())}), 201


@staff_bp.route('/staff/<staff_id>/documents/<document_id>', methods=['PUT', 'DELETE'])
def staff_update_document(staff_id: str, document_id: str):
    actor = _require_roles('admin', 'superadmin')
    service = _service()
    if request.method == 'DELETE':
        payload = request.get_json(silent=True) or {}
        return jsonify({'data': service.delete_document(actor, staff_id, document_id, payload.get('reason', ''))})
    return jsonify({'data': service.update_document(
        actor, staff_id, document_id, request.get_json(silent=True) or {})})


@staff_bp.post('/staff/<staff_id>/documents/<document_id>/replace')
def staff_replace_document(staff_id: str, document_id: str):
    actor = _require_roles('admin', 'superadmin')
    f = request.files.get('file')
    if not f:
        raise StaffError('DOCUMENT_FILE_REQUIRED', 'Choose a replacement document file.', 400)
    return jsonify({'data': _service().replace_document(
        actor, staff_id, document_id, f, request.form.to_dict())})


@staff_bp.get('/staff/<staff_id>/documents/<document_id>/download')
def staff_download_document(staff_id: str, document_id: str):
    actor = _actor_or_401()
    d, path = _service().document_bytes(actor, staff_id, document_id)
    inline = request.args.get('inline') in ('1', 'true', 'yes')
    response = send_file(
        path, mimetype=d.get('mime_type') or 'application/octet-stream',
        as_attachment=not inline, download_name=d.get('original_name') or 'document',
        conditional=True, max_age=0)
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@staff_bp.get('/staff/<staff_id>/photo')
def staff_photo(staff_id: str):
    actor = _actor_or_401()
    # Serve the staff profile photo document if one exists.
    conn = _service()._get_conn()
    profile = conn.execute(
        'SELECT photo_document_id FROM staff_profiles WHERE staff_id=?', (staff_id,)).fetchone()
    if not profile or not norm(profile['photo_document_id']):
        raise StaffError('NOT_FOUND', 'No profile photo on record.', 404)
    doc = conn.execute(
        'SELECT * FROM staff_documents WHERE document_id=? AND staff_id=?',
        (norm(profile['photo_document_id']), staff_id)).fetchone()
    if not doc:
        raise StaffError('NOT_FOUND', 'Profile photo document not found.', 404)
    response = send_file(
        doc['storage_path'], mimetype=doc['mime_type'] or 'image/jpeg',
        conditional=True, max_age=0)
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@staff_bp.post('/staff/<staff_id>/self')
def staff_self_update(staff_id: str):
    actor = _require_roles('staff', 'teacher', 'principal', 'admin', 'superadmin')
    return jsonify({'data': _service().self_update(actor, staff_id, request.get_json(silent=True) or {})})


@staff_bp.post('/staff/<staff_id>/self/photo')
def staff_self_photo(staff_id: str):
    actor = _require_roles('staff', 'teacher', 'principal', 'admin', 'superadmin')
    f = request.files.get('file')
    if not f:
        raise StaffError('DOCUMENT_FILE_REQUIRED', 'Choose a profile photo to upload.', 400)
    return jsonify({'data': _service().upload_self_photo(actor, staff_id, f)}), 201


@staff_bp.route('/staff/<staff_id>/change-requests', methods=['POST'])
def staff_submit_request(staff_id: str):
    actor = _require_roles('staff', 'teacher', 'principal', 'admin', 'superadmin')
    payload = request.get_json(silent=True) or {}
    return jsonify({'data': _service().submit_change_request(actor, staff_id, payload)}), 201


@staff_bp.get('/change-requests')
def staff_change_requests():
    actor = _actor_or_401()
    rows = _service().list_change_requests(
        actor, status=request.args.get('status', ''),
        staff_id=request.args.get('staff_id', ''), limit=_int_arg('limit', 100))
    return jsonify({'data': rows, 'meta': {'total': len(rows)}})


@staff_bp.post('/change-requests/<request_id>/review')
def staff_review_request(request_id: str):
    actor = _require_roles('admin', 'superadmin')
    return jsonify({'data': _service().review_change_request(
        actor, request_id, request.get_json(silent=True) or {})})


@staff_bp.post('/grants')
def staff_set_grant():
    actor = _require_roles('superadmin')
    return jsonify({'data': _service().set_field_grant(
        actor, request.get_json(silent=True) or {})})


@staff_bp.delete('/grants/<account_id>/<field_group>')
def staff_revoke_grant(account_id: str, field_group: str):
    actor = _require_roles('superadmin')
    return jsonify({'data': _service().set_field_grant(
        actor, {'account_id': account_id, 'field_group': field_group}, revoke=True)})


def norm(value):
    return str(value if value is not None else '').strip()


def install(app, academic, db_provider, root_dir: str):
    """Install once and return the canonical Staff Information service."""
    existing = app.extensions.get('staff_information')
    if existing is not None:
        return existing
    service = StaffInformationService(academic, db_provider, root_dir)
    service.ensure_ready()
    app.extensions['staff_information'] = service
    if 'staff' not in app.blueprints:
        app.register_blueprint(staff_bp)
    return service
