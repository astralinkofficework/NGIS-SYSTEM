with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    text = f.read()

start_pos = text.find('/* ── 6b. Hero Surface Contrast Adaptation')
end_pos = text.find('/* ── 7. Floating Dropdown Panels with Upward Caret Pointer')

print(text[start_pos:end_pos])
