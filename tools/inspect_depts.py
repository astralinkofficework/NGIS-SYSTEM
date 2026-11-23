import json

data = json.load(open('data/teacher_assignments.json', encoding='utf-8'))
g10a = [x for x in data if x.get('className') == 'Grade 10A']
print(f'Total Grade 10A assignments: {len(g10a)}')
for x in g10a:
    dept = x.get('department')
    subj = x.get('subjectName')
    tch = x.get('teacherName')
    room = x.get('room')
    periods = x.get('periodsPerWeek')
    print(f"Dept: {dept:<16} - Subject: {subj:<22} - Teacher: {tch:<20} - Room: {room:<14} - Periods: {periods}")

all_depts = sorted(list(set(x.get('department') for x in data if x.get('department'))))
print("\nAll departments in system:", all_depts)
