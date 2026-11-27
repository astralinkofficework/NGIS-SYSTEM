with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('<aside class="sidebar')
print(text[idx:idx+4000])
