#!/usr/bin/env python3
"""
NGIS status-bar regression check (PERMANENT prevention gate).

Verifies across the whole repo:
  1. No black-translucent / black apple status-bar-style anywhere (the root
     cause of the recurring grey-green bar + white status icons).
  2. Every page that carries an apple-mobile-web-app-status-bar-style meta
     uses content="default" (iOS renders the bar itself: white + dark icons,
     outside the web viewport).
  3. Every theme-color meta is #FFFFFF with no prefers-color-scheme media
     attribute.
  4. Every page has theme-color (static, or covered by layout.js injection).
  5. manifest.webmanifest theme_color and background_color are #FFFFFF.
  6. No JS assigns a status-bar-style value other than "default".

Exit code 0 = pass, 1 = violations found (use in CI / pre-merge).
Usage: python3 tools/check_statusbar.py [repo_root]
"""
import glob
import json
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..')
os.chdir(root)

violations = []
pages = sorted(glob.glob('pages/**/*.html', recursive=True) + glob.glob('index.html') + glob.glob('*.html'))
pages = [p for p in pages if 'node_modules' not in p]

for f in pages:
    s = open(f, encoding='utf-8').read()

    # 1. black-translucent is forbidden everywhere
    if 'black-translucent' in s:
        violations.append(f"{f}: contains forbidden 'black-translucent'")

    # 2. status-bar-style must be default when present
    for m in re.finditer(r'apple-mobile-web-app-status-bar-style"\s+content="([^"]*)"', s):
        if m.group(1) != 'default':
            violations.append(f"{f}: status-bar-style='{m.group(1)}' (must be 'default')")

    # 3. theme-color must be #FFFFFF, no media attr
    for m in re.finditer(r'name="theme-color"\s+content="([^"]*)"', s):
        if m.group(1).upper() != '#FFFFFF':
            violations.append(f"{f}: theme-color='{m.group(1)}' (must be #FFFFFF)")
    for m in re.finditer(r'<meta[^>]*name="theme-color"[^>]*>', s):
        if 'media=' in m.group(0):
            violations.append(f"{f}: theme-color has a media attribute (scheme split forbidden)")

# 4. pages that load layout.js are covered by its injection; others need the meta
for f in pages:
    s = open(f, encoding='utf-8').read()
    if 'js/layout.js' not in s and 'name="theme-color"' not in s:
        violations.append(f"{f}: no theme-color meta and does not load layout.js")

# 5. manifest colors
try:
    manifest = json.load(open('manifest.webmanifest', encoding='utf-8'))
    for key in ('theme_color', 'background_color'):
        if manifest.get(key, '').upper() != '#FFFFFF':
            violations.append(f"manifest.webmanifest: {key}='{manifest.get(key)}' (must be #FFFFFF)")
except Exception as e:
    violations.append(f"manifest.webmanifest: unreadable ({e})")

# 6. JS must not set a different status-bar-style
for f in glob.glob('assets/js/*.js') + glob.glob('pages/**/js/*.js', recursive=True):
    s = open(f, encoding='utf-8').read()
    for m in re.finditer(r'status-bar-style";?\s*\)?.*?content\s*=\s*"([^"]*)"', s, re.S):
        if m.group(1) != 'default':
            violations.append(f"{f}: JS injects status-bar-style='{m.group(1)}' (must be 'default')")

if violations:
    print(f"FAIL — {len(violations)} status-bar violations:")
    for v in violations:
        print("  " + v)
    sys.exit(1)

print(f"PASS — {len(pages)} pages checked: status-bar-style=default, theme-color=#FFFFFF, manifest white, no scheme splits.")
