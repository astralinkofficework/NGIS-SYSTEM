import os
import glob
import re

files = sorted(glob.glob('pages/teacher/*.html'))

print(f"Analyzing {len(files)} teacher pages:\n")

for filepath in files:
    filename = os.path.basename(filepath)
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()

    # 1. HTML Title tag
    m_title = re.search(r'<title>(.*?)</title>', content, re.IGNORECASE | re.DOTALL)
    html_title = m_title.group(1).strip() if m_title else "NO <title> TAG"

    # 2. HERO_CONFIG
    m_hero = re.search(r'HERO_CONFIG\s*=\s*({.*?});', content, re.DOTALL)
    hero_title = "NO HERO_CONFIG"
    show_hero_body = "not specified"
    if m_hero:
        hero_cfg_str = m_hero.group(1)
        m_ht = re.search(r"title:\s*['\"]([^'\"]+)['\"]", hero_cfg_str)
        if m_ht:
            hero_title = m_ht.group(1)
        else:
            hero_title = "HERO_CONFIG has NO title"
        
        m_shb = re.search(r"showHeroBody:\s*(true|false)", hero_cfg_str)
        if m_shb:
            show_hero_body = m_shb.group(1)

    # 3. Visible H1 tags
    h1s = re.findall(r'<h1[^>]*>(.*?)</h1>', content, re.IGNORECASE | re.DOTALL)
    h1_texts = [re.sub(r'<[^>]+>', '', h).strip() for h in h1s]

    # 4. Check for header #heroBanner
    has_hero_banner = '<header id="heroBanner"' in content or 'id="heroBanner"' in content

    # 5. Check if it's a redirect / stub
    is_redirect = 'window.location.replace' in content or 'http-equiv="refresh"' in content or len(content) < 1500

    print(f"=== {filename} ===")
    print(f"  Is Redirect/Stub: {is_redirect}")
    print(f"  <title>: {html_title}")
    print(f"  HERO_CONFIG.title: {hero_title} (showHeroBody: {show_hero_body})")
    print(f"  Has #heroBanner: {has_hero_banner}")
    print(f"  H1 tags: {h1_texts}")
    print()
