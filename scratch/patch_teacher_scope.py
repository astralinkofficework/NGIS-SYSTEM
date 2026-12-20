"""One-off anchored rewrite of /api/teacher/me and /api/teacher/classes in server.py."""
import ast

p = "server.py"
lines = open(p, encoding="utf-8", newline="").read().split("\n")
me_start = next(i for i, l in enumerate(lines) if l.startswith("@app.route('/api/teacher/me'"))
classes_start = next(i for i, l in enumerate(lines) if l.startswith("@app.route('/api/teacher/classes'"))
end = next(i for i in range(classes_start, classes_start + 120)
           if lines[i].startswith("    return jsonify({'data': enriched"))
nxt = next(i for i in range(end + 1, end + 12) if lines[i].strip())
assert lines[nxt].startswith("@app.route('/api/teacher/classes/<class_id>/workspace'"), repr(lines[nxt])
me_cr = "\r" if lines[me_start].endswith("\r") else ""
cls_cr = "\r" if lines[classes_start].endswith("\r") else ""


def spaced(block, cr):
    out = []
    for ln in block.strip("\n").split("\n"):
        out.append(ln + cr)
        out.append("")
    return out[:-1]


ME = spaced('''
def _teacher_scope(user):

    """Resolve (teacher, classes, teacher_name) for an authenticated teacher.

    Single source of truth for the classes a teacher is authorized to see. It
    is shared by /api/teacher/me and /api/teacher/classes so the two endpoints
    can never disagree, and it never falls back to school-wide class lists.
    """

    teacher = next((t for t in DB['teachers']

                    if t.get('id') == user['id'] or t.get('email') == user.get('email')), None)

    if not teacher:

        return None, [], ''

    teacher_name = teacher.get('name', '')

    assigned_names = set(c.replace('Grade ', '').strip() for c in teacher.get('classes', []))

    for a in teacher.get('assignments', []):

        if a.get('class'): assigned_names.add(a.get('class').replace('Grade ', '').strip())

        if a.get('class_id'): assigned_names.add(a.get('class_id').strip())

    # SQLite assignments

    try:

        sq_asgns = ACADEMIC.query("SELECT class_id, department_id, grade FROM teacher_assignments WHERE teacher_id=?", [teacher['id']])

        for r in sq_asgns:

            assigned_names.add(r['class_id'])

    except Exception:

        pass

    matched_classes = [c for c in DB['classes'] if c.get('name', '').replace('Grade ', '') in assigned_names or c.get('id') in assigned_names]

    # Synthesize any assigned classes that are not in DB['classes']

    matched_ids = {c.get('id') for c in matched_classes} | {c.get('name', '').replace('Grade ', '') for c in matched_classes}

    for a in teacher.get('assignments', []):

        ac_code = (a.get('class') or '').replace('Grade ', '').strip()

        ac_id = a.get('class_id') or f"cls-{ac_code.lower()}"

        if ac_code and ac_code not in matched_ids and ac_id not in matched_ids:

            matched_classes.append({

                'id': ac_id,

                'name': f"Grade {ac_code}",

                'grade': a.get('grade', '').replace('Grade ', '') or '12',

                'room': 'Room ' + ac_code,

                'capacity': 30,

                'department': a.get('department', teacher.get('department', 'General Studies'))

            })

            matched_ids.add(ac_code)

            matched_ids.add(ac_id)

    return teacher, matched_classes, teacher_name



@app.route('/api/teacher/me', methods=['GET'])

def get_teacher_me():

    # Only an authenticated teacher may read a teacher identity. There is no

    # anonymous or cross-role fallback: an unauthenticated caller, a student or

    # a parent must never receive any teacher's record.

    user, error = _academic_require(('teacher',))

    if error:

        return error

    teacher, classes_list, _teacher_name = _teacher_scope(user)

    if not teacher:

        return _academic_error('NOT_FOUND', 'No teacher record is linked to this account.', 404)

    return jsonify({

        'data': {

            'teacher': teacher,

            'user': user,

            'classes': classes_list,

            'subjects': teacher.get('subjects') or []

        }

    })
''', me_cr)

CLASSES = spaced('''
@app.route('/api/teacher/classes', methods=['GET'])

def get_teacher_classes():

    # Class lists are staff-only. Students and parents must never receive the
    # school-wide class catalogue from a teacher endpoint.

    user, error = _academic_require(('teacher', 'admin', 'principal'))

    if error: return error

    classes_list = DB['classes']

    teacher_name = ''

    if user['role'] == 'teacher':

        _teacher, classes_list, teacher_name = _teacher_scope(user)

        if not _teacher:

            return jsonify({'data': [], 'meta': {'total': 0}})
''', cls_cr)

new = lines[:me_start] + ME + ["\r", "\r", ""] + CLASSES + lines[end + 1:]
src = "\n".join(new)
ast.parse(src)
open(p, "w", encoding="utf-8", newline="").write(src)
print("written: lines %d-%d replaced" % (me_start + 1, end + 1))
