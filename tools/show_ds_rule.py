with open('assets/css/design-system.css', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('sb-search-input')
start = text.rfind('\n', 0, pos)
end = text.find('}', pos) + 1
print(text[start:end])
