with open('pages/student/student-timetable.html', 'r', encoding='utf-8') as f:
    text = f.read()

script_idx = text.find("var DAYS = ['ច័ន្ទ'")
lines = text[script_idx:].splitlines()
for i in range(100, min(250, len(lines))):
    print(f"{i+1}: {lines[i]}")
