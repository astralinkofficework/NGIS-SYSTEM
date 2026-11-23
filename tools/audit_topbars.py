import glob, os

pages = glob.glob('pages/**/*.html', recursive=True)
print(f'Total HTML pages: {len(pages)}')

headers = {}
for p in pages:
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
        headers[p] = {
            'has_nav_js': 'navbar.js' in content,
            'has_layout_js': 'layout.js' in content,
            'has_workspace_topbar': 'workspace-topbar' in content,
            'has_header_tag': '<header' in content
        }

portals = {}
for p, info in headers.items():
    parts = p.replace('\\', '/').split('/')
    portal = parts[1] if len(parts) > 1 else 'root'
    portals.setdefault(portal, []).append((os.path.basename(p), info))

for portal, files in sorted(portals.items()):
    print(f'Portal: {portal} ({len(files)} pages)')
    for fname, info in files[:8]:
        print(f"  {fname}: layout={info['has_layout_js']}, nav_js={info['has_nav_js']}, ws_topbar={info['has_workspace_topbar']}, header={info['has_header_tag']}")
