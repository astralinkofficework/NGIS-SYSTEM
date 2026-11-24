with open(r'pages/student/student-services.html', 'r', encoding='utf-8') as f:
    c = f.read()

idx = c.find('id="mobileNewRequestModal"')
print(c[idx:idx+450])

print("="*50)
idx2 = c.find('id="reportCardModal"')
if idx2 == -1:
    with open(r'pages/student/student-grades.html', 'r', encoding='utf-8') as f2:
        c2 = f2.read()
    idx2 = c2.find('id="reportCardModal"')
    print(c2[idx2:idx2+450])
