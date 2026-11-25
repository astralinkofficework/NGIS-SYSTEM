with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's inspect Section 6b exactly
start_marker = '/* ── 6b. Hero Surface Contrast Adaptation'
end_marker = '/* ── 7. Elevate Global Search Wrap on Mobile'

start_pos = text.find(start_marker)
end_pos = text.find(end_marker)

print('Start pos:', start_pos)
print('End pos:', end_pos)
print('Length:', end_pos - start_pos)
