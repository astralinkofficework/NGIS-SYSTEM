file_path = 'pages/shared/departments.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

import re

# 1. Remove all instances of the Enrolled badge
enrolled_badge = '<span class="text-[10.5px] px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300 font-medium">Enrolled</span>'
count_enrolled = content.count(enrolled_badge)
print(f'Found {count_enrolled} instances of Enrolled badge')
content = content.replace(enrolled_badge, '')

# Clean up empty space or leftover in the line
content = re.sub(r'[ \t]*\n[ \t]*\n[ \t]*</div>\n[ \t]*<div class="truncate', '\n            </div>\n            <div class="truncate', content)

# 2. Remove all instances of the Card Footer Strip containing "Enter Hub"
footer_pattern = re.compile(
    r'\s*<!-- Card Footer Strip with Subtle Arrow -->\s*'
    r'<div class="pt-3\.5 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-end text-xs">\s*'
    r'<a href="department\.html\?id=[^"]*" class="text-xs font-medium text-\[#176B45\] dark:text-emerald-400 group-hover:underline flex items-center gap-1 shrink-0" onclick="event\.stopPropagation\(\);">\s*'
    r'<span>Enter Hub</span>\s*'
    r'<span data-ngis-icon="chevronRight" class="text-\[13px\]\s*"></span>\s*'
    r'</a>\s*'
    r'</div>',
    re.MULTILINE
)

matches_footer = footer_pattern.findall(content)
print(f'Found {len(matches_footer)} instances of Enter Hub footer strip')

content = footer_pattern.sub('', content)

# Also update the context box mb-4 inside dept-card so it does not have dangling bottom margin
# Replace 'border-slate-800 text-xs mb-4">' with 'border-slate-800 text-xs">' in dept cards
content = content.replace('border-slate-800 text-xs mb-4">', 'border-slate-800 text-xs">')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print('Updated pages/shared/departments.html successfully!')
