for p in ['pages/student/student-exams.html', 'pages/student/student-grades.html']:
    with open(p, 'r', encoding='utf-8') as f:
        content = f.read()
    print(f"=== {p} ===")
    import re
    # check HERO_CONFIG
    m = re.search(r'HERO_CONFIG\s*=\s*({[^}]+})', content)
    if m:
        print("HERO_CONFIG:", m.group(1))
    # check first container
    m2 = re.search(r'(<div class="[^"]*(?:container|workspace|content)[^"]*"[^>]*>.*?</div>)', content, re.DOTALL)
    if m2:
        print("First container:", m2.group(1)[:200])
