with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re

keywords = ['sidebar', 'topbar', 'bottomNav', 'ngisProgress', 'navigate', 'spa', 'hero']
for kw in keywords:
    matches = [m.start() for m in re.finditer(kw, text, re.IGNORECASE)]
    print(f"Keyword '{kw}': {len(matches)} occurrences")

# Find where sidebar HTML is built
sidebar_build = re.findall(r'(?:function\s+buildSidebar|function\s+renderSidebar|function\s+initSidebar|function\s+mountSidebar|function\s+createSidebar)[^{]*\{', text)
print("Sidebar build functions:", sidebar_build)

# Find where topbar HTML is built
topbar_build = re.findall(r'(?:function\s+buildTopbar|function\s+renderTopbar|function\s+initTopbar|function\s+mountTopbar|function\s+createTopbar|function\s+renderNavbar)[^{]*\{', text)
print("Topbar build functions:", topbar_build)

# Find where bottom nav is built
bottom_build = re.findall(r'(?:function\s+buildBottomNav|function\s+renderBottomNav|function\s+initBottomNav|function\s+mountBottomNav|function\s+createBottomNav)[^{]*\{', text)
print("BottomNav build functions:", bottom_build)
