import re

pages = [
    'pages/student/student.html',
    'pages/student/student-grades.html',
    'pages/student/student-exams.html',
    'pages/student/student-notebook.html',
    'pages/teacher/teacher.html',
    'pages/principal/principal.html',
    'pages/admin/admin.html'
]

for p in pages:
    print(f"=== {p} ===")
    with open(p, 'r', encoding='utf-8') as f:
        content = f.read()
    # find any negative margin or overlap class
    overlaps = re.findall(r'(-mt-\d+|margin-top:\s*-\d+px|hero-overlap|content-overlap|workspace-container|workspace-hero)', content)
    print("Overlap cues:", set(overlaps))
    # find linked CSS
    css_links = re.findall(r'<link[^>]+href="([^"]+\.css[^"]*)"', content)
    print("CSS links:", [c.split('/')[-1] for c in css_links])
