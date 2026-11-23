with open('pages/student/student-timetable.html', 'r', encoding='utf-8') as f:
    text = f.read()

script_idx = text.find("var DAYS = ['ច័ន្ទ'")
lines = text[script_idx:].splitlines()
print(f"Total lines in script: {len(lines)}")
for i in range(0, min(100, len(lines))):
    print(f"{i+1}: {lines[i]}")
