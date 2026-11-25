with open('assets/css/design-system.css', 'r', encoding='utf-8') as f:
    content = f.read()

target = """[data-theme="dark"] .ks-backdrop {
  background: rgba(0, 0, 0, 0.65) !important;
}"""

replacement = """[data-theme="dark"] .ks-backdrop {
  background: rgba(0, 0, 0, 0.68) !important;
  backdrop-filter: blur(10px) !important;
  -webkit-backdrop-filter: blur(10px) !important;
}"""

if target in content:
    new_content = content.replace(target, replacement, 1)
    with open('assets/css/design-system.css', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Updated design-system.css dark modal backdrop blur!")
else:
    c_n = content.replace('\r\n', '\n')
    t_n = target.replace('\r\n', '\n')
    if t_n in c_n:
        new_content = c_n.replace(t_n, replacement.replace('\r\n', '\n'), 1)
        with open('assets/css/design-system.css', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("SUCCESS: Updated design-system.css dark with normalized newlines!")
    else:
        print("ERROR: Target not found!")
