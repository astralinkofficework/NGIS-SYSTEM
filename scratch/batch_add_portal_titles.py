import glob, os, re

portal_files = glob.glob('pages/principal/*.html') + glob.glob('pages/admin/*.html')

icon_map = {
    'assignment': 'documents',
    'grade': 'grades',
    'lesson': 'book',
    'log': 'clock',
    'profile': 'user',
    'teacher': 'teachers',
    'student': 'students',
    'user': 'users',
    'setting': 'settings',
    'role': 'shield',
    'subject': 'book',
    'timetable': 'calendar',
    'activity': 'clock',
    'school': 'building',
    'dictionary': 'database',
    'data': 'database',
    'registration': 'checkCircle'
}

def pick_icon(title):
    t = title.lower()
    for k, v in icon_map.items():
        if k in t:
            return v
    return 'dashboard'

for filepath in sorted(portal_files):
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()

    # Skip stubs
    if 'window.location.replace' in content or (len(content) < 1500 and 'http-equiv="refresh"' in content):
        continue

    # Skip if already has an in-content h1
    # Check if there is an h1 inside <main
    main_idx = content.find('<main')
    if main_idx == -1:
        continue
    main_content = content[main_idx:]
    if '<h1' in main_content and not ('hero-title' in main_content and '<h1 class="hero-title"' in main_content and main_content.count('<h1') == 1):
        # Already has in-content H1
        continue

    # Extract title from HERO_CONFIG
    m_title = re.search(r"title\s*:\s*['\"]([^'\"]+)['\"]", content)
    if not m_title or not m_title.group(1).strip() or m_title.group(1).strip() == 'None':
        # Fallback from <title>
        m_page_title = re.search(r"<title>([^<]+)</title>", content)
        if m_page_title:
            raw_title = m_page_title.group(1).replace('NGIS —', '').replace('NGIS System —', '').replace('NGIS', '').strip()
            title = raw_title.lstrip('— -| ').strip()
        else:
            continue
    else:
        title = m_title.group(1).strip()

    # Extract subtitle / greeting if available
    m_greet = re.search(r"greeting\s*:\s*['\"]([^'\"]+)['\"]", content)
    greeting = m_greet.group(1).strip() if m_greet and m_greet.group(1).strip() and m_greet.group(1).strip() != 'None' else f"Academic administrative oversight, records, and operations for {title.lower()}."

    icon = pick_icon(title)

    header_html = f"""  <!-- Standardized Page Header -->
  <div class="mb-5">
    <h1 class="text-xl sm:text-2xl font-medium text-[#29352E] flex items-center gap-2.5">
      <span data-ngis-icon="{icon}" class="text-[#176B45]"></span>
      <span>{title}</span>
    </h1>
    <p class="text-xs sm:text-sm font-normal text-[#64746A] mt-0.5">{greeting}</p>
  </div>\n\n"""

    # Look for insertion target:
    # Option A: right after <div class="page">
    # Option B: right after data-purpose="workspace-content"> or inside main container
    inserted = False
    for pat in ['<div class="page">\r\n', '<div class="page">\n', '<div class="page">']:
        if pat in content:
            content = content.replace(pat, pat + "\n" + header_html, 1)
            inserted = True
            break
            
    if not inserted:
        # Check workspace-content
        pat2 = '<div class="flex-1 px-4 sm:px-6 lg:px-8 py-6 lg:py-8 space-y-6 max-w-[1600px] w-full mx-auto" data-purpose="workspace-content">\r\n'
        pat2_lf = '<div class="flex-1 px-4 sm:px-6 lg:px-8 py-6 lg:py-8 space-y-6 max-w-[1600px] w-full mx-auto" data-purpose="workspace-content">\n'
        if pat2 in content:
            content = content.replace(pat2, pat2 + "\n" + header_html, 1)
            inserted = True
        elif pat2_lf in content:
            content = content.replace(pat2_lf, pat2_lf + "\n" + header_html, 1)
            inserted = True

    if not inserted:
        # Try right after </header> for mobile hamburger or heroBanner
        # Find heroBanner
        m_hb = re.search(r'(<header id="heroBanner"[^>]*></header>)', content)
        if m_hb:
            # Check if there is mobile header after it
            m_mob = re.search(r'(</header>\s*<!-- Mandatory Mobile.*?-->\s*<header[^>]*>.*?</header>)', content, re.DOTALL)
            if m_mob:
                end_pos = m_mob.end()
                content = content[:end_pos] + "\n\n<div class=\"px-4 sm:px-6 py-4\">\n" + header_html + "</div>\n" + content[end_pos:]
                inserted = True
            else:
                end_pos = m_hb.end()
                content = content[:end_pos] + "\n\n<div class=\"px-4 sm:px-6 py-4\">\n" + header_html + "</div>\n" + content[end_pos:]
                inserted = True

    if inserted:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Added title to: {filepath} ('{title}')")
    else:
        print(f"Could not find insertion point in: {filepath}")
