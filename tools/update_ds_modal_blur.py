with open('assets/css/design-system.css', 'r', encoding='utf-8') as f:
    content = f.read()

target = """  background: rgba(15, 23, 20, 0.45) !important;
  backdrop-filter: blur(6px) !important;
  -webkit-backdrop-filter: blur(6px) !important;"""

replacement = """  background: rgba(15, 23, 42, 0.48) !important;
  backdrop-filter: blur(8px) !important;
  -webkit-backdrop-filter: blur(8px) !important;"""

if target in content:
    new_content = content.replace(target, replacement, 1)
    with open('assets/css/design-system.css', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Updated design-system.css modal backdrop blur to 8px!")
else:
    print("Trying normalized...")
    c_n = content.replace('\r\n', '\n')
    t_n = target.replace('\r\n', '\n')
    if t_n in c_n:
        new_content = c_n.replace(t_n, replacement.replace('\r\n', '\n'), 1)
        with open('assets/css/design-system.css', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("SUCCESS: Updated design-system.css with normalized newlines!")
    else:
        print("ERROR: Target not found!")
