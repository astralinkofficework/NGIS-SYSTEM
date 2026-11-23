import re

def search_in_file(path, query):
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    matches = []
    for idx, line in enumerate(lines):
        if query.lower() in line.lower():
            matches.append((idx + 1, line))
    return matches

for query in ["Today's Classes", "todays_classes", "today_classes", "class-row", "schedule-item", "today"]:
    for f in ["pages/student/student.html", "pages/student/js/workspace.js", "pages/student/css/workspace.css"]:
        res = search_in_file(f, query)
        if res:
            print(f"=== {f} matching '{query}' ({len(res)} matches) ===")
            for line_no, line_content in res[:5]:
                print(f"  L{line_no}: {line_content.strip()}")
