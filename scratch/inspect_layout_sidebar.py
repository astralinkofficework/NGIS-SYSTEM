with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('buildSidebar(cfg, active, user, portalRole)')
print(text[idx:idx+2500])
