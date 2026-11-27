import re

for page in ['pages/admin/admin-assignments.html', 'pages/admin/admin-calendar.html', 'pages/teacher/teacher-gradebook.html']:
    with open(page, 'r', encoding='utf-8') as f:
        text = f.read()
    matches = re.findall(r'<button\b[^>]*class=["\']([^"\']+)["\'][^>]*>(.*?)</button>', text, re.DOTALL)
    print(f"\n=== {page} ===")
    for cls, inner in matches:
        clean = re.sub(r'<[^>]+>', '', inner).strip().replace('\n', ' ')[:30]
        if clean:
            print(f"  {clean} -> class={cls}")
