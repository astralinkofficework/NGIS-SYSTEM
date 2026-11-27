import os
import re
from glob import glob

def scan():
    html_files = glob('pages/**/*.html', recursive=True) + glob('*.html')
    
    glyph_pattern = re.compile(r'class=["\'][^"\']*\bmaterial-symbols(?:-outlined)?\b[^"\']*["\'][^>]*>([^<]+)<', re.IGNORECASE)
    ngis_icon_pattern = re.compile(r'data-ngis-icon=["\']([^"\']+)["\']', re.IGNORECASE)
    
    glyphs_found = {}
    pages_with_material = {}
    pages_without_material_font = []
    
    for path in html_files:
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception:
            continue
            
        has_font = 'fonts.googleapis.com' in content and 'Material+Symbols' in content
        
        matches = glyph_pattern.findall(content)
        if matches:
            pages_with_material[path] = [m.strip() for m in matches if m.strip()]
            for m in matches:
                name = m.strip()
                if name:
                    glyphs_found[name] = glyphs_found.get(name, 0) + 1
            if not has_font:
                pages_without_material_font.append(path)
                
    print(f"Total HTML files scanned: {len(html_files)}")
    print(f"Pages with material-symbols: {len(pages_with_material)}")
    print(f"Pages with material-symbols but NO font link: {len(pages_without_material_font)}")
    print("\nDistinct Material Symbols Glyphs found:")
    for g, count in sorted(glyphs_found.items(), key=lambda x: -x[1])[:30]:
        print(f"  {g}: {count} occurrences")
        
    print("\nSample pages without Material font link:")
    for p in pages_without_material_font[:15]:
        print(f"  {p}: {pages_with_material[p][:5]}")

if __name__ == '__main__':
    scan()
