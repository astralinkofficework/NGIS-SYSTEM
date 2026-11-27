import re

def main():
    with open('pages/student/js/notebook-editor.js', 'r', encoding='utf-8') as f:
        js = f.read()
    with open('pages/student/student-notebook.html', 'r', encoding='utf-8') as f:
        html = f.read()
        
    ids_in_js = set(re.findall(r'el\(["\']([^"\']+)["\']\)', js))
    missing = []
    present = []
    for id_name in sorted(ids_in_js):
        if f'id="{id_name}"' in html or f"id='{id_name}'" in html:
            present.append(id_name)
        else:
            missing.append(id_name)
            
    print(f"Total IDs in JS: {len(ids_in_js)}")
    print(f"Present in HTML: {len(present)}")
    print(f"Missing in HTML: {len(missing)}")
    for m in missing:
        # Check where it appears in JS
        matches = [line.strip() for line in js.splitlines() if f'el("{m}")' in line or f"el('{m}')" in line]
        print(f"  MISSING ID: {m} -> {matches[:2]}")

if __name__ == "__main__":
    main()
