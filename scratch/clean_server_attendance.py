import re

with open("server.py", "r", encoding="utf-8") as f:
    src = f.read()

# 1. Remove 'attendance': XX and 'attendancePct': XX from seed student dicts
src = re.sub(r",\s*'attendance':\s*\d+(?:\.\d+)?", "", src)
src = re.sub(r",\s*'attendancePct':\s*\d+(?:\.\d+)?", "", src)

# 2. Replace the 7 retired routes with clean 410 Gone responses
retired_route_blocks = [
    (
        r"@app\.route\('/api/academic/attendance'[\s\S]*?(?=@app\.route\('/api/academic/report-cards')",
        """@app.route('/api/academic/attendance', methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
def academic_attendance_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


"""
    ),
    (
        r"@app\.route\('/api/academic/attendance-by-class'[\s\S]*?(?=@app\.route\('/api/academic/course-details')",
        """@app.route('/api/academic/attendance-by-class', methods=['GET'])
def academic_attendance_by_class_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


"""
    ),
    (
        r"@app\.route\('/api/academic/attendance-by-day'[\s\S]*?(?=@app\.route\('/api/academic/gradebook')",
        """@app.route('/api/academic/attendance-by-day', methods=['GET'])
def academic_attendance_by_day_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


"""
    ),
    (
        r"@app\.route\('/api/academic/admin/override-attendance'[\s\S]*?(?=@app\.route\('/api/academic/admin/oversight')",
        """@app.route('/api/academic/admin/override-attendance', methods=['POST'])
def academic_admin_override_attendance_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


"""
    ),
    (
        r"# ── ATTENDANCE API ──[\s\S]*?(?=# ── GRADES API ──)",
        """# ── RETIRED ATTENDANCE API ──
@app.route('/api/attendance', methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
def handle_attendance_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


"""
    ),
    (
        r"@app\.route\('/api/principal/attendance-by-day'[\s\S]*?(?=@app\.route\('/api/principal/override-grade')",
        """@app.route('/api/principal/attendance-by-day', methods=['GET'])
def principal_attendance_by_day_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


"""
    ),
    (
        r"@app\.route\('/api/principal/attendance/correct'[\s\S]*?(?=# ── Start ──)",
        """@app.route('/api/principal/attendance/correct', methods=['POST'])
def principal_correct_attendance_retired():
    return jsonify({'error': {'code': 'RESOURCE_RETIRED', 'message': 'The Attendance module has been permanently removed from NGIS.'}}), 410


"""
    ),
]

for pat, repl in retired_route_blocks:
    src, n = re.subn(pat, repl, src, count=1)
    assert n == 1, f"Pattern did not match: {pat[:60]}"

# 3. Remove _demo_attendance_for
src, n = re.subn(r"def _demo_attendance_for\([\s\S]*?(?=def _demo_avatar\()", "", src, count=1)
assert n == 1, "_demo_attendance_for not matched"

# 4. Remove redirect_student_attendance_to_notebook
src, n = re.subn(r"@app\.route\('/pages/student/student-attendance\.html'\)[\s\S]*?(?=@app\.route\('/', defaults=)", "", src, count=1)
assert n == 1, "redirect_student_attendance_to_notebook not matched"

# 5. Clean remaining attendance fields in principal/admin stats and profiles
src = src.replace("        data['attendance'] = _demo_attendance_for(sid, 10)\n", "")
src = re.sub(
    r"\s*arows = ACADEMIC\.query\(\s*\"SELECT \* FROM attendance WHERE student_id=\? ORDER BY attendance_date DESC LIMIT 12\", \(sid,\)\)\s*data\['attendance'\] = \{'studentId': sid, 'records': \[dict\(r\) for r in arows\],\s*'summary': ACADEMIC\.attendance_summary\(sid\)\}",
    "",
    src,
)
src = re.sub(r"\s*att_vals = \[s\['attendancePct'\][^\n]*\n\s*attendance_rate = [^\n]*\n", "\n", src)
src = re.sub(r"\s*'attendanceRate': attendance_rate,\n", "\n", src)
src = re.sub(r"\s*att = ACADEMIC\.one\(\"SELECT COUNT\(\*\) AS total[^\n]*\n\s*attendance_rate = [^\n]*\n", "\n", src)
src = re.sub(r"\s*'attendancePct': ACADEMIC\.attendance_summary\(s\['id'\]\)\.get\('percentage'\),\n", "\n", src)
src = re.sub(r"\s*# Real average student attendance rate from live student records\n\s*att_vals = [^\n]*\n\s*attendance_rate = [^\n]*\n", "\n", src)
src = re.sub(r"\s*'attendanceToday': attendance_rate,\n", "\n", src)
src = src.replace(",\n\n                                'attendancePct': s.get('attendancePct')", "")
src = src.replace(", 'attendancePct': s.get('attendancePct')", "")
src = src.replace("Grades & Attendance", "Grades & Academic Records")

with open("server.py", "w", encoding="utf-8") as f:
    f.write(src)

print("server.py updated successfully!")
