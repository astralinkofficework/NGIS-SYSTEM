with open('pages/student/student-timetable.html', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's inspect the HTML before the big script
script_idx = text.find("var DAYS = ['ច័ន្ទ'")
print("HTML markup before script:")
print(text[:script_idx])
