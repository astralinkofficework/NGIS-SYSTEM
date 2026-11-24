with open('pages/student/js/profile-v2.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re
print('Matches for form-card in profile-v2.js:', re.findall(r'pf2-form-card[^\'"]*', text))
print('Matches for pane in profile-v2.js:', set(re.findall(r'pf2Pane[a-zA-Z0-9]+', text)))
print('Matches for tab in profile-v2.js:', set(re.findall(r'pf2Tab[a-zA-Z0-9]+', text)))
