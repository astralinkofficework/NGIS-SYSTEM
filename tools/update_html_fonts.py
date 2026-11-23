import os, re

STANDARD_FONT_BLOCK = """<link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Cinzel:wght@600;700;800&family=Inter:wght@300;400;500;600;700;800&family=Kantumruy+Pro:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet">
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,400,0,0" rel="stylesheet">"""

def update_html_fonts():
    updated_links = 0
    updated_tailwind = 0

    for root, dirs, files in os.walk('.'):
        if any(s in root for s in ['.git', 'node_modules', '.agents', '.system_generated', 'NGIS-audit-evidence']):
            continue
        for f in files:
            if not f.endswith('.html'):
                continue
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8', errors='ignore') as fp:
                content = fp.read()

            new_content = content

            # 1. Update existing Google Fonts links in <head>
            if 'fonts.googleapis.com' in content:
                # Find all consecutive font link tags
                # Replace with the standard 4-tag block
                font_regex = re.compile(
                    r'(<!--\s*Fonts[^\n]*-->\s*)?'
                    r'(<link[^>]*href=[\'"][^\'"]*fonts\.(?:googleapis|gstatic)\.com[^\'"]*[\'"][^>]*>\s*)+',
                    re.IGNORECASE
                )
                if font_regex.search(new_content):
                    new_content = font_regex.sub(STANDARD_FONT_BLOCK + '\n  ', new_content, count=1)
                    # Remove any remaining stray google font links in the file
                    stray_regex = re.compile(r'<link[^>]*href=[\'"][^\'"]*fonts\.(?:googleapis|gstatic)\.com[^\'"]*[\'"][^>]*>\s*', re.IGNORECASE)
                    # Only remove if beyond the first block
                    # Let's check if there are remaining strays
                    first_pos = new_content.find('Plus+Jakarta+Sans')
                    after_first = new_content[first_pos + 100:]
                    if 'fonts.googleapis.com' in after_first:
                        # Clean stray old google font links
                        cleaned_after = stray_regex.sub('', after_first)
                        new_content = new_content[:first_pos + 100] + cleaned_after
                    
                    if new_content != content:
                        updated_links += 1

            # 2. Update Tailwind configs
            if 'tailwind.config' in new_content and 'sans:' in new_content:
                # Replace sans: ['"Inter"', ...] with Plus Jakarta Sans first
                new_content = re.sub(
                    r"sans:\s*\[\s*['\"]Inter['\"]\s*,\s*['\"]Plus Jakarta Sans['\"]\s*,\s*['\"]sans-serif['\"]\s*\]",
                    "sans: ['\"Plus Jakarta Sans\"', '\"Inter\"', '\"Kantumruy Pro\"', 'sans-serif'], primary: ['\"Plus Jakarta Sans\"', '\"Kantumruy Pro\"', 'sans-serif'], data: ['\"Inter\"', '\"Kantumruy Pro\"', 'sans-serif'], khmer: ['\"Kantumruy Pro\"', 'sans-serif'], institutional: ['\"Cinzel\"', 'serif']",
                    new_content
                )
                new_content = re.sub(
                    r"sans:\s*\[\s*['\"]Inter['\"]\s*,\s*['\"]sans-serif['\"]\s*\]",
                    "sans: ['\"Plus Jakarta Sans\"', '\"Inter\"', '\"Kantumruy Pro\"', 'sans-serif'], primary: ['\"Plus Jakarta Sans\"', '\"Kantumruy Pro\"', 'sans-serif'], data: ['\"Inter\"', '\"Kantumruy Pro\"', 'sans-serif'], khmer: ['\"Kantumruy Pro\"', 'sans-serif'], institutional: ['\"Cinzel\"', 'serif']",
                    new_content
                )
                new_content = re.sub(
                    r"sans:\s*\[\s*['\"]Inter['\"]\s*,\s*['\"]Noto Sans Khmer['\"]\s*,\s*['\"]sans-serif['\"]\s*\]",
                    "sans: ['\"Plus Jakarta Sans\"', '\"Inter\"', '\"Kantumruy Pro\"', 'sans-serif'], primary: ['\"Plus Jakarta Sans\"', '\"Kantumruy Pro\"', 'sans-serif'], data: ['\"Inter\"', '\"Kantumruy Pro\"', 'sans-serif'], khmer: ['\"Kantumruy Pro\"', 'sans-serif'], institutional: ['\"Cinzel\"', 'serif']",
                    new_content
                )
                if new_content != content:
                    updated_tailwind += 1

            if new_content != content:
                with open(path, 'w', encoding='utf-8') as fp:
                    fp.write(new_content)

    print(f"Updated HTML font links in {updated_links} files.")
    print(f"Updated Tailwind configs in {updated_tailwind} files.")

if __name__ == '__main__':
    update_html_fonts()
