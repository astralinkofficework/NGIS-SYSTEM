import os
import re

updates = [
    {
        "file": "pages/teacher/teacher-calendar.html",
        "find": '<header id="heroBanner" role="banner"></header>\n<div class="page">\n',
        "find_crlf": '<header id="heroBanner" role="banner"></header>\r\n<div class="page">\r\n',
        "insert": """<!-- Standardized Page Header -->
  <div class="mb-4 ks-no-print">
    <h1 class="text-xl sm:text-2xl font-medium text-[#29352E] flex items-center gap-2.5">
      <span data-ngis-icon="calendar" class="text-[#176B45]"></span>
      <span>Calendar &amp; Timetable</span>
    </h1>
    <p class="text-xs sm:text-sm font-normal text-[#64746A] mt-0.5">Faculty weekly teaching schedule, subject periods, and monthly academic events.</p>
  </div>\n\n  """
    },
    {
        "file": "pages/teacher/teacher-timetable.html",
        "find": '<header id="heroBanner" role="banner"></header>\n<div class="page">\n',
        "find_crlf": '<header id="heroBanner" role="banner"></header>\r\n<div class="page">\r\n',
        "insert": """<!-- Standardized Page Header -->
  <div class="mb-4 ks-no-print">
    <h1 class="text-xl sm:text-2xl font-medium text-[#29352E] flex items-center gap-2.5">
      <span data-ngis-icon="calendar" class="text-[#176B45]"></span>
      <span>Calendar &amp; Timetable</span>
    </h1>
    <p class="text-xs sm:text-sm font-normal text-[#64746A] mt-0.5">Faculty weekly teaching schedule, subject periods, and monthly academic events.</p>
  </div>\n\n  """
    },
    {
        "file": "pages/teacher/teacher-notifications.html",
        "find": '<header id="heroBanner" role="banner"></header>\n<div class="page">\n',
        "find_crlf": '<header id="heroBanner" role="banner"></header>\r\n<div class="page">\r\n',
        "insert": """<!-- Standardized Page Header -->
  <div class="mb-4">
    <h1 class="text-xl sm:text-2xl font-medium text-[#29352E] flex items-center gap-2.5">
      <span data-ngis-icon="bell" class="text-[#176B45]"></span>
      <span>Notifications &amp; Communications</span>
    </h1>
    <p class="text-xs sm:text-sm font-normal text-[#64746A] mt-0.5">Student coursework submissions, administrative notices, and department communications.</p>
  </div>\n\n  """
    },
    {
        "file": "pages/student/student-profile.html",
        "find": '<div class="pf2-overlap">\n',
        "find_crlf": '<div class="pf2-overlap">\r\n',
        "insert": """<!-- Standardized Page Header -->
    <div class="mb-4">
      <h1 class="text-xl sm:text-2xl font-medium text-[#29352E] flex items-center gap-2.5">
        <span data-ngis-icon="user" class="text-[#176B45]"></span>
        <span>My Profile</span>
      </h1>
      <p class="text-xs sm:text-sm font-normal text-[#64746A] mt-0.5">Manage your personal information, academic credentials, and activity history.</p>
    </div>\n\n    """
    },
    {
        "file": "pages/student/student-assignments.html",
        "find": '<div class="page space-y-7 subpage-container">\n',
        "find_crlf": '<div class="page space-y-7 subpage-container">\r\n',
        "insert": """<!-- Standardized Page Header -->
    <div class="mb-5">
      <h1 class="text-xl sm:text-2xl font-medium text-[#29352E] flex items-center gap-2.5">
        <span data-ngis-icon="documents" class="text-[#176B45]"></span>
        <span>Assignments &amp; Tasks</span>
      </h1>
      <p class="text-xs sm:text-sm font-normal text-[#64746A] mt-0.5">Track active coursework tasks, project submissions, and graded assessments.</p>
    </div>\n\n    """
    },
    {
        "file": "pages/student/student-notifications.html",
        "find": '<div class="subpage-container">\n',
        "find_crlf": '<div class="subpage-container">\r\n',
        "insert": """<!-- Standardized Page Header -->
  <div class="mb-4">
    <h1 class="text-xl sm:text-2xl font-medium text-[#29352E] flex items-center gap-2.5">
      <span data-ngis-icon="bell" class="text-[#176B45]"></span>
      <span>Notifications &amp; Communications</span>
    </h1>
    <p class="text-xs sm:text-sm font-normal text-[#64746A] mt-0.5">Actionable updates, academic notices, and instructor communications.</p>
  </div>\n\n  """
    },
    {
        "file": "pages/principal/principal-student-profiles.html",
        "find": '<div id="profilesRoot"></div>',
        "find_crlf": '<div id="profilesRoot"></div>',
        "insert": """<!-- Standardized Page Header -->
    <div class="mb-4">
      <h1 class="text-xl sm:text-2xl font-medium text-slate-900 tracking-tight flex items-center gap-2.5">
        <span data-ngis-icon="students" class="text-[#176B45]"></span>
        <span>Student Profiles</span>
      </h1>
      <p class="text-xs sm:text-sm font-normal text-slate-500 mt-0.5">Comprehensive student enrollment records, academic standings, and directory.</p>
    </div>

    <div id="profilesRoot"></div>"""
    },
    {
        "file": "pages/principal/principal-profile.html",
        "find": '<div class="page">\n',
        "find_crlf": '<div class="page">\r\n',
        "insert": """<!-- Standardized Page Header -->
    <div class="mb-4">
      <h1 class="text-xl sm:text-2xl font-medium text-[#29352E] flex items-center gap-2.5">
        <span data-ngis-icon="user" class="text-[#176B45]"></span>
        <span>Principal Profile</span>
      </h1>
      <p class="text-xs sm:text-sm font-normal text-[#64746A] mt-0.5">Executive administration credentials, leadership records, and portal preferences.</p>
    </div>\n\n  """
    }
]

for up in updates:
    filepath = up["file"]
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check if already has h1
    if '<h1' in content:
        print(f"Skipping {filepath} (already has h1)")
        continue
        
    replaced = False
    for pat in [up.get("find_crlf"), up.get("find")]:
        if pat and pat in content:
            content = content.replace(pat, pat + up["insert"], 1)
            replaced = True
            break
            
    if not replaced and "find" in up:
        # Try substring match
        target = up["find"].strip()
        idx = content.find(target)
        if idx != -1:
            end_idx = idx + len(target)
            content = content[:end_idx] + "\n" + up["insert"] + content[end_idx:]
            replaced = True
            
    if replaced:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Updated: {filepath}")
    else:
        print(f"FAILED to find target in: {filepath}")

# Also update student-timetable.html: convert <h3 class="wktt-title"> to <h1 class="wktt-title">
tt_file = "pages/student/student-timetable.html"
with open(tt_file, 'r', encoding='utf-8') as f:
    tt_content = f.read()
if '<h3 class="wktt-title">' in tt_content:
    tt_content = tt_content.replace(
        '<h3 class="wktt-title">Weekly Class Timetable</h3>',
        '<h1 class="wktt-title text-xl sm:text-2xl font-medium text-[#29352E]">Weekly Class Timetable</h1>'
    )
    with open(tt_file, 'w', encoding='utf-8') as f:
        f.write(tt_content)
    print(f"Updated: {tt_file}")
