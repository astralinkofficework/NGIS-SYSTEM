teacher_pages = [
    'pages/teacher/teacher-profile.html',
    'pages/teacher/teacher-attendance.html',
    'pages/teacher/teacher-calendar.html',
    'pages/teacher/teacher-timetable.html',
    'pages/teacher/teacher-notifications.html',
]

for p in teacher_pages:
    print(f"\n==================== {p} ====================")
    with open(p, 'r', encoding='utf-8') as f:
        content = f.read()
    idx = content.find('<main')
    print(content[idx:idx+600])
