import re

with open(r'pages/shared/departments.html', 'r', encoding='utf-8') as f:
    html = f.read()

# 1. Update <style> block to eliminate moving box animation
old_style_block = '''  /* Department Card Interactivity */
  .dept-card {
    transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.2s ease, box-shadow 0.2s ease;
  }
  @media (hover: hover) and (pointer: fine) {
    .dept-card:hover {
      transform: translateY(-2px);
    }
  }'''

new_style_block = '''  /* Department Cards: Completely Static (NO moving box animation) */
  .dept-card,
  html body .dept-card,
  html body .dept-card:hover,
  html body .dept-card:active,
  html body .dept-card:focus {
    transform: none !important;
    translate: none !important;
    scale: 1 !important;
    box-shadow: none !important;
    transition: border-color 0.15s ease !important;
  }'''

if old_style_block in html:
    html = html.replace(old_style_block, new_style_block, 1)
    print("SUCCESS: Replaced .dept-card hover animation in <style>")
else:
    print("WARNING: old_style_block not found in departments.html")

# 2. Update .dept-card article tags to remove transition-all, hover:shadow-sm
html = html.replace(
    'class="dept-card group bg-white dark:bg-black border border-[#E1E9E3] dark:border-[#29352E] rounded-2xl p-5 sm:p-6 shadow-xs hover:border-[#176B45]/40 hover:shadow-sm transition-all duration-200 flex flex-col justify-between cursor-pointer"',
    'class="dept-card group bg-white dark:bg-black border border-[#E1E9E3] dark:border-[#29352E] rounded-2xl p-5 sm:p-6 shadow-xs hover:border-[#176B45]/50 transition-colors flex flex-col justify-between cursor-pointer"'
)

# 3. Remove chevron translation animation
html = html.replace(
    'transition-transform group-hover:translate-x-0.5',
    ''
)

# 4. Remove "<span class="text-[11px] text-[#64746A] dark:text-[#8FA095] shrink-0 font-normal">... hrs/wk</span>"
# Also simplify the wrapping flex div
hours_pattern = re.compile(
    r'<div class="flex items-center justify-between gap-2 text-slate-700 dark:text-slate-300">\s*<div class="truncate">\s*(<span class="font-medium text-\[#29352E\] dark:text-slate-200 block truncate">[^<]+</span>\s*<span class="text-\[#64746A\] dark:text-\[#8FA095\] block text-\[11px\] truncate">[^<]+</span>)\s*</div>\s*<span class="text-\[11px\] text-\[#64746A\] dark:text-\[#8FA095\] shrink-0 font-normal">\d+ hrs/wk</span>\s*</div>',
    re.MULTILINE
)

def replace_hours(m):
    inner = m.group(1)
    return f'<div class="truncate text-slate-700 dark:text-slate-300">\n              {inner}\n            </div>'

html, count_hrs = hours_pattern.subn(replace_hours, html)
print(f"Replaced {count_hrs} hours/wk blocks")

# 5. Remove curriculum labels and change footer flex to justify-end
curriculum_pattern = re.compile(
    r'<div class="pt-3\.5 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between text-xs">\s*<span class="text-\[#64746A\] dark:text-\[#8FA095\] text-\[11\.5px\] truncate mr-2">[^<]+</span>\s*(<a href="department\.html\?id=[^"]+"[^>]*>[\s\S]*?</a>)\s*</div>',
    re.MULTILINE
)

def replace_curriculum(m):
    link = m.group(1)
    return f'<div class="pt-3.5 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-end text-xs">\n          {link}\n        </div>'

html, count_curr = curriculum_pattern.subn(replace_curriculum, html)
print(f"Replaced {count_curr} curriculum footer blocks")

with open(r'pages/shared/departments.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("SUCCESS: Updated pages/shared/departments.html")
