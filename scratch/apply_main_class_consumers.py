"""Replace legacy display consumers, preserving stored academic relationships."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def write(path,s): (ROOT/path).write_text(s,encoding='utf-8')
p=ROOT/'server.py';s=p.read_text(encoding='utf-8-sig')
start=s.index('def _student_enrollments_for(student_id):');end=s.index('\ndef _validate_report_magic_bytes',start)
s=s[:start]+'''def _student_enrollments_for(student_id):
    """Actual current-year departmental enrollments; never derive from Main Class."""
    student = _student(student_id) or {}
    year_id = STUDENT_CLASSES.year()
    year = ACADEMIC.one('SELECT name FROM academic_years WHERE id=?', (year_id,)) if year_id else None
    result = []
    for enrollment in STUDENT_CLASSES.enrollments(student_id):
        placement = STUDENT_CLASSES.assignment(enrollment)
        cls = next((c for c in DB['classes'] if c.get('id') == enrollment['class_id']), {})
        result.append({
            'key': _normalize_department(placement['department']),
            'department': placement['department'],
            'department_id': placement['departmentId'],
            'class_id': placement['classId'],
            'currentTerm': cls.get('currentTerm') or 'Not recorded',
            'academicYear': year['name'] if year else 'Not recorded',
            'grade': placement['grade'],
            'class': placement['className'],
            'gradeClass': placement['label'],
            'campus': student.get('campus') or 'Not recorded',
            'status': 'Active Enrolled',
        })
    return result


''' +s[end:]
old="""            st_obj = _student(student_id) or {}
            active_enrollment = {
                'key': meta['key'],
                'department': meta['label'],
                'currentTerm': meta['term'],
                'academicYear': meta['academicYear'],
                'grade': st_obj.get('grade') or 'Grade 10',
                'class': st_obj.get('class') or '10A',
                'gradeClass': f"{st_obj.get('grade') or 'Grade 10'} - {st_obj.get('class') or '10A'}",
                'campus': st_obj.get('campus') or 'Sen Sok',
                'status': 'Active Enrolled',
            }"""
block_start=s.index('            st_obj = _student(student_id) or {}',s.index('def get_student_academic_reports'))
old=s[block_start:s.index('    else:',block_start)].rstrip()
assert old in s
s=s.replace(old,"""            active_enrollment = {
                'key': meta['key'], 'department': meta['label'],
                'currentTerm': 'Not recorded', 'academicYear': 'Not recorded',
                'grade': '', 'class': '', 'gradeClass': 'Class enrollment unavailable',
                'campus': (_student(student_id) or {}).get('campus') or 'Not recorded',
                'status': 'Enrollment unavailable',
            }""",1)
old="""    else:
        active_enrollment = {
            'key': 'all',
            'department': 'All Enrolled Programs',
            'currentTerm': 'Semester 2',
            'academicYear': '2025-2026',
            'grade': enrollments[0]['grade'],
            'class': enrollments[0]['class'],
            'gradeClass': enrollments[0]['gradeClass'],
            'campus': enrollments[0]['campus'],
            'status': enrollments[0]['status'],
        }"""
block_start=s.index('    else:\n        active_enrollment = {',s.index('def get_student_academic_reports'))
old=s[block_start:s.index('    all_student_records =',block_start)].rstrip()
assert old in s
s=s.replace(old,"""    else:
        summary = STUDENT_CLASSES.resolve(student_id)
        main = summary['mainClass'] or {}
        year_id = STUDENT_CLASSES.year()
        year = ACADEMIC.one('SELECT name FROM academic_years WHERE id=?', (year_id,)) if year_id else None
        active_enrollment = {
            'key': 'all', 'department': 'All Enrolled Programs',
            'currentTerm': 'Not recorded', 'academicYear': year['name'] if year else 'Not recorded',
            'grade': main.get('grade', ''), 'class': main.get('className', ''),
            'gradeClass': summary['mainClassLabel'],
            'campus': (_student(student_id) or {}).get('campus') or 'Not recorded',
            'status': 'Active Enrolled' if enrollments else 'Enrollment unavailable',
        }""",1)
old="'enrollments': student.get('enrollments') or _student_enrollments_for(student.get('id'))"
assert old in s;s=s.replace(old,"'enrollments': _student_enrollments_for(student.get('id'))",1)
write('server.py',s)
p='notebook_api.py';s=(ROOT/p).read_text(encoding='utf-8-sig')
s=s.replace('enrollments = student_rec.get("enrollments") or srv._student_enrollments_for(student_id) or []','enrollments = srv._student_enrollments_for(student_id) or []',1)
start=s.index('    grade = student_rec.get("grade")',s.index('def _get_student_academic_context'))
end=s.index('\n    subjects_by_key:',start)
s=s[:start]+'''    summary = srv.STUDENT_CLASSES.resolve(student_id)
    main = summary['mainClass'] or {}
    grade = main.get('grade', '')
    cls_name = main.get('className', '')
    campus = student_rec.get('campus') or 'Not recorded'
''' +s[end:]
old='''        "student_id": student_id,
        "name": full_name,'''
assert old in s;s=s.replace(old,'''        "student_id": student_id,
        "id": student_id,
        **summary,
        "name": full_name,''',1)
write(p,s)
print('General report and notebook identity now use Main Class; department placements come from enrollment records.')
