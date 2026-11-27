import re

pages = [
    'pages/teacher/teacher-profile.html',
    'pages/teacher/teacher-attendance.html',
    'pages/teacher/teacher-calendar.html',
    'pages/teacher/teacher-timetable.html',
    'pages/teacher/teacher-notifications.html',
    'pages/student/student-profile.html',
    'pages/student/student-assignments.html',
    'pages/student/student-timetable.html',
    'pages/student/student-notifications.html',
    'pages/principal/principal-student-profiles.html',
    'pages/principal/principal-profile.html'
]

for p in pages:
    print(f"\n==================== {p} ====================")
    with open(p, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find main / headerBanner / first container
    m = re.search(r'(<main[^>]*>.*?)(<section|<div class="page"|<div class="shell"|<div class="container"|<div class="pf|<div class="workspace|<div class="card|<div class="student)', content, re.DOTALL)
    if m:
        print(m.group(0)[:400])
    else:
        # Just print first 500 chars of body
        b = re.search(r'<body[^>]*>(.*)', content, re.DOTALL)
        if b:
            print(b.group(1)[:400])
