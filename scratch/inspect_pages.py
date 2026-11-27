import re

def search_file(filepath, pattern):
    print(f"\n--- {filepath} ---")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    matches = list(re.finditer(pattern, content, re.IGNORECASE))
    for m in matches[:5]:
        start = max(0, m.start() - 200)
        end = min(len(content), m.end() + 200)
        print(f"Match around index {m.start()}:\n{content[start:end]}\n{'-'*40}")

search_file('pages/student/student-grades.html', r'Current Academic Term|hero-subbar|hero-strip|academic-term')
search_file('pages/student/student-exams.html', r'Exam Calendar|hero')
search_file('pages/student/student-notebook.html', r'google|editor|canvas|document|untitled')
