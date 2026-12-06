"""Services Hub availability; Lost & Found is an independent module."""
from copy import deepcopy
from urllib.parse import unquote, urlsplit

from flask import jsonify, request, send_from_directory

RETIRED_TEACHER_PAGE = 'teacher-services.html'
SERVICE_PAGES = {RETIRED_TEACHER_PAGE, 'student-services.html',
                 'admin-services.html', 'principal-services.html'}


def is_teacher_service_link(item):
    file = unquote(urlsplit(item.get('href') or '').path).replace('\\', '/').rsplit('/', 1)[-1].lower()
    label = ' '.join(str(item.get('label') or '').lower().split())
    return file in SERVICE_PAGES or item.get('id') in ('services', 'services-hub') or label in ('services hub', 'teacher services hub', 'all services')


def teacher_navigation(config):
    """Filter the effective view, preserving stored history and other portals."""
    result = deepcopy(config)
    def links(items):
        kept = []
        for item in items or []:
            if is_teacher_service_link(item):
                continue
            if 'children' in item:
                item['children'] = links(item['children'])
                if not item['children'] and not item.get('href'):
                    continue
            kept.append(item)
        return kept
    groups = []
    for group in result.get('groups') or []:
        if is_teacher_service_link(group):
            continue
        group['links'] = links(group.get('links'))
        if group['links']:
            groups.append(group)
    result['groups'] = groups
    return result


def install(app, resolve_user):
    @app.before_request
    def enforce_services_availability():
        path = unquote(request.path).replace('\\', '/').lower().rstrip('/')
        file = path.rsplit('/', 1)[-1]
        service_api = path == '/api/service-requests' or path.startswith('/api/service-requests/')
        service_page = path.startswith('/pages/') and file in SERVICE_PAGES
        if not service_api and not service_page:
            return None
        # The retired Teacher shell is unavailable even in anonymous previews.
        if service_page and file == RETIRED_TEACHER_PAGE:
            return send_from_directory(app.root_path, 'pages/shared/access-denied.html'), 403
        user = resolve_user()
        role = str((user or {}).get('role', '')).lower().replace('_', '')
        if role == 'teacher':
            if service_api:
                return jsonify(error={'code': 'FORBIDDEN', 'message': 'Services Hub is unavailable in the Teacher Portal. Lost & Found is available separately.'}), 403
            return send_from_directory(app.root_path, 'pages/shared/access-denied.html'), 403
        if service_api and not user:
            return jsonify(error={'code': 'UNAUTHORIZED', 'message': 'Sign in to access Services Hub.'}), 401
        return None
