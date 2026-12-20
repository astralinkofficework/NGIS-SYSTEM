"""Replace the exam-API actor resolver: identity must come from a verified bearer token."""
import ast

p = "exam_management_api.py"
lines = open(p, encoding="utf-8", newline="").read().split("\n")
s = next(i for i, l in enumerate(lines) if l.rstrip("\r") == "def _get_current_actor(req):")
e = next(i for i in range(s, s + 90) if lines[i].startswith("def _log_audit("))
assert all(l.endswith("\r") or l == "" for l in lines[s:e])

BLOCK = r'''DEMO_ROLE_EMAILS = {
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

'''
new = lines[:s] + [l + "\r" for l in BLOCK.rstrip("\n").split("\n")] + lines[e:]
src = "\n".join(new)
ast.parse(src)
open(p, "w", encoding="utf-8", newline="").write(src)
print("resolver replaced: lines %d-%d" % (s + 1, e))
