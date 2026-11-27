import os
import re
from collections import defaultdict

portal_pages = defaultdict(list)
all_html_files = []

for root, dirs, files in os.walk('pages'):
    for f in files:
        if f.endswith('.html'):
            p = os.path.join(root, f)
            all_html_files.append(p)
            parts = root.replace('\\', '/').split('/')
            portal = parts[1] if len(parts) > 1 else 'shared'
            portal_pages[portal].append(p)

# Also check root or components for standalone pages
for f in os.listdir('.'):
    if f.endswith('.html'):
        all_html_files.append(f)
        portal_pages['root'].append(f)

print(f"Total HTML pages discovered: {len(all_html_files)}")
for portal, pages in sorted(portal_pages.items()):
    print(f"  Portal '{portal}': {len(pages)} pages")

# Inspect shell integration across all pages
results = {
    'has_layout_js': [],
    'missing_layout_js': [],
    'has_design_system_css': [],
    'missing_design_system_css': [],
    'has_app_css': [],
    'missing_app_css': [],
    'has_action_icons': [],
    'missing_action_icons': []
}

for p in all_html_files:
    try:
        with open(p, 'r', encoding='utf-8', errors='ignore') as f:
            html = f.read()
        
        if 'layout.js' in html:
            results['has_layout_js'].append(p)
        else:
            results['missing_layout_js'].append(p)
            
        if 'design-system.css' in html:
            results['has_design_system_css'].append(p)
        else:
            results['missing_design_system_css'].append(p)
            
        if 'app.css' in html:
            results['has_app_css'].append(p)
        else:
            results['missing_app_css'].append(p)
            
        if 'action-icons.js' in html or 'action-icons.css' in html:
            results['has_action_icons'].append(p)
        else:
            results['missing_action_icons'].append(p)
    except Exception as e:
        pass

print("\n--- SHELL INTEGRATION AUDIT ---")
print(f"Pages with layout.js: {len(results['has_layout_js'])} / {len(all_html_files)}")
print(f"Pages with design-system.css: {len(results['has_design_system_css'])} / {len(all_html_files)}")
print(f"Pages with app.css: {len(results['has_app_css'])} / {len(all_html_files)}")
print(f"Pages with action-icons: {len(results['has_action_icons'])} / {len(all_html_files)}")

if results['missing_layout_js']:
    print(f"\nSample pages missing layout.js ({len(results['missing_layout_js'])}):")
    for p in results['missing_layout_js'][:15]:
        print("  ", p)
