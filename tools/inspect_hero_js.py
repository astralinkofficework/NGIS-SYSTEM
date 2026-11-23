for path in ['assets/js/hero.js', 'pages/student/js/hero.js']:
    try:
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        print(f"=== {path} (length {len(text)}) ===")
        print(text[:1200])
    except Exception as e:
        print(f"Error {path}: {e}")
