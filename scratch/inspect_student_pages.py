student_pages = [
    'pages/student/student-profile.html',
    'pages/student/student-assignments.html',
    'pages/student/student-timetable.html',
    'pages/student/student-notifications.html',
]

for p in student_pages:
    print(f"\n==================== {p} ====================")
    with open(p, 'r', encoding='utf-8') as f:
        content = f.read()
    idx = content.find('<main')
    print(content[idx:idx+600])
