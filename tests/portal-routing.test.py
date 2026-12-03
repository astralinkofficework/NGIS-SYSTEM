#!/usr/bin/env python3
"""Current portal navigation contracts; no browser rendering assertions.

The old probe inspected an unused layout copy and required retired Digital ID
and superseded dashboard markup. Validate the actual shared navigation objects,
role boundaries and live route targets instead, while retaining removal checks.
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
canonical = ROOT / 'assets/js/layout.js'
run = subprocess.run(['node', str(ROOT / 'tests/test_portal_navigation.cjs')],
                     capture_output=True, text=True, cwd=ROOT, timeout=30)
if run.returncode:
    print(run.stdout)
    print(run.stderr, file=sys.stderr)
    raise SystemExit(run.returncode)

layout = canonical.read_text(encoding='utf-8')
assert 'function resolvePortalRole' in layout
assert 'ngis_user' in layout
assert 'window.location.replace' not in layout

# All mounted pages must execute the same engine, rather than an old root copy.
pages = sorted(set(ROOT.glob('*.html')) | set((ROOT / 'pages').rglob('*.html')))
for page in pages:
    html = page.read_text(encoding='utf-8')
    for source in re.findall(r'<script[^>]+src=["\']([^"\']+)', html, re.I):
        path = source.split('?')[0]
        if path == 'layout.js' or path.endswith('/layout.js'):
            destination = ((ROOT / path.lstrip('/')) if path.startswith('/') else page.parent / path).resolve()
            assert destination == canonical, (page, source)

REMOVED_CHAT_FILES = ('pages/shared/chat.html', 'pages/shared/group-chat.html', 'pages/student/student-chat.html', 'assets/css/chat.css', 'assets/css/group-chat.css', 'assets/css/messaging.css', 'assets/css/department-channels.css', 'assets/js/chat.js', 'assets/js/group-chat.js', 'assets/js/messaging-data.js', 'pages/messaging/messaging-dashboard.html', 'pages/messaging/saved.html', 'pages/messaging/attachments.html', 'pages/messaging/notification-preferences.html', 'pages/messaging/search.html', 'pages/messaging/class-chats.html', 'pages/messaging/department-channels.html', 'pages/messaging/message-requests.html', 'pages/messaging/messaging-admin.html', 'pages/messaging/pinned.html', 'pages/messaging/archived.html', 'pages/messaging/audit-logs.html', 'pages/messaging/campus-announcements.html', 'pages/messaging/telegram-config.html')
for removed in REMOVED_CHAT_FILES:
    assert not (ROOT / removed).exists(), removed + ' must remain retired'

for role in ['student', 'teacher', 'admin', 'principal']:
    page = ROOT / 'pages' / role / (role + '.html')
    html = page.read_text(encoding='utf-8')
    assert 'data-role="' + role + '"' in html, str(page)
    assert re.search(r'<title>[^<]+</title>', html, re.I), str(page)

for name in ['teacher-roster.html', 'teacher-lessons.html']:
    html = (ROOT / 'pages/teacher' / name).read_text(encoding='utf-8')
    assert 'data-role="teacher"' in html, name

# The consolidated department entry remains a same-portal compatibility redirect.
legacy = (ROOT / 'pages/teacher/teacher-departments.html').read_text(encoding='utf-8')
assert "window.location.replace('teacher.html')" in legacy

print('portal-routing.test.py: PASS (canonical routes, role scopes, shared engine, retired files)')
