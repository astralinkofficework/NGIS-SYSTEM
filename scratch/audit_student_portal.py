import os
import re

student_pages = [
    'pages/student/student-dashboard.html',
    'pages/student/student-notebook.html',
    'pages/student/student-exams.html',
    'pages/student/student-grades.html',
    'pages/student/student-timetable.html',
    'pages/student/student-service-hub.html',
    'pages/student/student-lost-found.html'
]

print("=== STUDENT PORTAL ARCHITECTURE AUDIT ===")

for p in student_pages:
    if not os.path.exists(p):
        continue
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        html = f.read()

    css_links = re.findall(r'<link[^>]*rel=["\']stylesheet["\'][^>]*href=["\']([^"\']+)["\']', html)
    js_scripts = re.findall(r'<script[^>]*src=["\']([^"\']+)["\']', html)
    has_sidebar = '#sidebar' in html or 'id="sidebar"' in html or 'class="sidebar"' in html
    has_topbar = 'topbar' in html or 'navbar' in html
    has_bottom_nav = 'bottom-nav' in html or 'bottomNav' in html or 'bn-bar' in html or 'mobileBottomNav' in html
    has_hero = 'hero' in html or 'hero-main' in html
    has_spa_progress = 'ngisProgress' in html or 'ngis-spa-progress' in html
    main_container = re.findall(r'<(?:main|div)[^>]*(?:id=["\'](?:mainContent|appLayout|contentWrapper|mainLayout)["\']|class=["\'][^"\']*(?:main-content|workspace)[^"\']*)', html)

    print(f"\n--- {p} ---")
    print(f"  Sidebar: {has_sidebar} | Topbar: {has_topbar} | BottomNav: {has_bottom_nav} | Hero: {has_hero}")
    print(f"  Main Container match: {main_container[:1]}")
    print(f"  CSS Links ({len(css_links)}): {css_links[:6]}")
    print(f"  JS Scripts ({len(js_scripts)}): {js_scripts[:6]}")
