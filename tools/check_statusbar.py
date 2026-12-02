#!/usr/bin/env python3
"""Source regression gate only; cannot certify native iOS status indicators."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
class Head(HTMLParser):
    def __init__(self):
        super().__init__(); self.metas = []
    def handle_starttag(self, tag, attrs):
        if tag == 'meta': self.metas.append(dict(attrs))

violations = []
pages = sorted(set(root.glob('*.html')) | set((root / 'pages').rglob('*.html')))
for path in pages:
    text = path.read_text(encoding='utf-8'); parser = Head(); parser.feed(text)
    for name, expected in [('theme-color', '#FFFFFF'), ('apple-mobile-web-app-status-bar-style', 'default')]:
        metas = [m for m in parser.metas if m.get('name', '').lower() == name]
        if len(metas) > 1: violations.append(f'{path.relative_to(root)}: duplicate {name}')
        for meta in metas:
            if meta.get('content', '').lower() != expected.lower() or 'media' in meta:
                violations.append(f'{path.relative_to(root)}: conflicting {name}')
        if not metas and 'js/layout.js' not in text:
            violations.append(f'{path.relative_to(root)}: missing {name} and shell bootstrap')
manifest = json.loads((root / 'manifest.webmanifest').read_text(encoding='utf-8'))
for field in ('theme_color', 'background_color'):
    if manifest.get(field, '').upper() != '#FFFFFF': violations.append(f'manifest: conflicting {field}')
layout = (root / 'assets/js/layout.js').read_text(encoding='utf-8')
for path in list((root / 'assets').rglob('*.js')) + list((root / 'pages').rglob('*.js')):
    text = path.read_text(encoding='utf-8')
    for match in re.finditer(r'''([\w$]+)\.name\s*=\s*["'](theme-color|apple-mobile-web-app-status-bar-style)["']''', text):
        assignment = re.search(re.escape(match[1]) + r'''\.content\s*=\s*["']([^"']+)["']''', text[match.end():match.end()+1500])
        expected = '#ffffff' if match[2] == 'theme-color' else 'default'
        if assignment and assignment[1].lower() != expected:
            violations.append(f'{path.relative_to(root)}: conflicting dynamic {match[2]}')
for contract in ('NGIS_VIEWPORT', 'MutationObserver(normalizeViewport)', 'NGIS_MODAL.reconcile()', 'updateViaCache: "none"'):
    if contract not in layout: violations.append('layout missing ' + contract)
motion = (root / 'assets/js/motion.js').read_text(encoding='utf-8')
if 'backdropFilter:' in motion: violations.append('motion animates backdrop filter on the whole overlay')
for name in ('ui-cleanup.css', 'mobile-ux.css', 'mobile-shell.css'):
    text = (root / 'assets/css' / name).read_text(encoding='utf-8')
    for match in re.finditer(r'([^{}]+)\{([^{}]+)\}', text):
        if re.search(r'(?:html|body)[^,{}]*[.]?(?:modal-open|sidebar-open|ngis-viewport-lock)', match[1]) and re.search(r'touch-action\s*:\s*none', match[2]):
            violations.append(name + ': ancestor scroll lock blocks internal touch scrolling')
shell = (root / 'assets/css/mobile-shell.css').read_text(encoding='utf-8')
if not re.search(r'html\s*\{[^}]*background:\s*#FFFFFF', shell): violations.append('shell root is not white')
if 'env(safe-area-inset-top' not in shell: violations.append('missing central safe-area token')
if violations:
    print('FAIL: ' + str(len(violations)) + ' violations')
    print('\n'.join(violations)); sys.exit(1)
print(f'PASS: {len(pages)} unique pages; metadata, manifest, viewport ownership, safe-area and overlay source contracts. Physical iOS NOT tested.')
