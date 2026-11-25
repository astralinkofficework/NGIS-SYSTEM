with open('assets/css/design-system.css', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('sb-search-input')
print('pos:', pos)
if pos != -1:
    print(text[pos-100:pos+300])
