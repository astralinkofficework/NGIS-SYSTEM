with open('assets/css/ui-cleanup.css', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('GLOBAL TOPBAR & HERO SEARCH BAR TRANSPARENCY')
print(text[pos-100:pos+1500])
