with open('assets/js/navbar.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('header.className = "ngis-navbar"')
print(text[pos:pos+2500])
