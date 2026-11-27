import os, re

# 1. Check student-exams.html for Exam Calendar font weight
with open('pages/student/student-exams.html', 'r', encoding='utf-8') as f:
    exams_html = f.read()

m = re.search(r'<h1[^>]*>.*?Exam Calendar.*?</h1>', exams_html, re.DOTALL)
if m:
    print("Exam Calendar tag:", m.group(0))

# 2. Check 3d icons referenced in student-grades.html
icons = ['calendar.png', 'timetable.png', 'classroom.png', 'school.png', 'ok.png']
for ic in icons:
    path = os.path.join('assets/images/icons-3d', ic)
    print(f"Icon {ic}: exists={os.path.exists(path)}")

# 3. Check student-notebook.html for File/Edit/View menu bar
with open('pages/student/student-notebook.html', 'r', encoding='utf-8') as f:
    nb_html = f.read()

has_menus = any(m in nb_html for m in ['File', 'Edit', 'View', 'Insert', 'Format', 'Tools'])
print("Notebook has menu bar:", has_menus)
print("Notebook has nbCanvasRuler:", 'nbCanvasRuler' in nb_html)
print("Notebook has nbDocTabs:", 'nbDocTabs' in nb_html)
print("Notebook has nbOutlinePanel:", 'nbOutlinePanel' in nb_html)
