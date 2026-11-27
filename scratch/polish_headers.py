import glob, re

pages_to_polish = [
    'pages/teacher/teacher-profile.html',
    'pages/teacher/teacher-calendar.html',
    'pages/teacher/teacher-timetable.html',
    'pages/teacher/teacher-notifications.html',
    'pages/student/student-profile.html',
    'pages/student/student-assignments.html',
    'pages/student/student-notifications.html',
    'pages/principal/principal-profile.html',
    'pages/principal/principal-student-profiles.html',
]

for p in pages_to_polish:
    with open(p, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Replace flex items-center gap-2.5 with inline styles
    content = re.sub(
        r'<h1 class="text-xl sm:text-2xl font-medium text-\[#29352E\] flex items-center gap-2\.5">',
        r'<h1 class="text-xl sm:text-2xl font-medium text-[#29352E]" style="display:flex;align-items:center;gap:10px;font-weight:500;margin:0 0 4px 0;">',
        content
    )
    content = re.sub(
        r'<p class="text-xs sm:text-sm font-normal text-\[#64746A\] mt-0\.5">',
        r'<p class="text-xs sm:text-sm font-normal text-[#64746A]" style="color:#64746A;font-size:13.5px;font-weight:400;margin:0 0 16px 0;">',
        content
    )
    
    with open(p, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Polished: {p}")
