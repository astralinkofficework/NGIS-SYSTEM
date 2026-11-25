with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('/* ── 6b. Hero Surface Contrast Adaptation')
end_idx = text.find('/* ── 7.', idx)
print('Length of 6b block:', end_idx - idx)
print(text[idx:idx+800])
print('...')
print(text[end_idx-400:end_idx])
