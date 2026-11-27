import os
import glob
import re

def analyze_portal(portal_name):
    files = sorted(glob.glob(f'pages/{portal_name}/*.html'))
    print(f"\n=======================================================")
    print(f"PORTAL: {portal_name.upper()} ({len(files)} pages)")
    print(f"=======================================================")
    
    missing_title = []
    
    for filepath in files:
        filename = os.path.basename(filepath)
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Skip stubs/redirects
        if 'window.location.replace' in content or (len(content) < 1500 and 'http-equiv="refresh"' in content):
            continue
            
        # Check HERO_CONFIG
        m_hero = re.search(r'HERO_CONFIG\s*=\s*({.*?});', content, re.DOTALL)
        hero_title = None
        show_hero_body = None
        if m_hero:
            m_t = re.search(r"title:\s*['\"]([^'\"]+)['\"]", m_hero.group(1))
            if m_t: hero_title = m_t.group(1)
            m_shb = re.search(r"showHeroBody:\s*(true|false)", m_hero.group(1))
            if m_shb: show_hero_body = m_shb.group(1)
            
        # Check H1 tags
        h1s = re.findall(r'<h1[^>]*>(.*?)</h1>', content, re.IGNORECASE | re.DOTALL)
        h1_clean = [re.sub(r'<[^>]+>', '', h).strip() for h in h1s if re.sub(r'<[^>]+>', '', h).strip()]
        
        # Check H2 tags
        h2s = re.findall(r'<h2[^>]*>(.*?)</h2>', content, re.IGNORECASE | re.DOTALL)
        h2_clean = [re.sub(r'<[^>]+>', '', h).strip() for h in h2s if re.sub(r'<[^>]+>', '', h).strip()]

        has_banner = 'id="heroBanner"' in content or 'workspaceHero' in content
        
        # Determine if page has a clearly visible title
        has_visible_title = False
        title_source = ""
        
        # In student portal, hero-body is shown by default unless showHeroBody: false
        if portal_name == 'student':
            if show_hero_body != 'false' and (hero_title or has_banner):
                has_visible_title = True
                title_source = f"Hero banner: '{hero_title}'"
            elif h1_clean:
                has_visible_title = True
                title_source = f"Page H1: '{h1_clean[0]}'"
        else:
            # Teacher / Principal / Admin:
            # hero-body is ONLY shown if showHeroBody: true or filename == portal.html
            if (show_hero_body == 'true' or filename == f'{portal_name}.html') and hero_title:
                has_visible_title = True
                title_source = f"Hero banner: '{hero_title}'"
            elif h1_clean:
                has_visible_title = True
                title_source = f"Page H1: '{h1_clean[0]}'"
                
        if not has_visible_title:
            missing_title.append({
                'file': filename,
                'hero_title': hero_title,
                'show_hero_body': show_hero_body,
                'h1': h1_clean,
                'h2': h2_clean[:2]
            })
            print(f"❌ MISSING VISIBLE TITLE: {filename}")
            print(f"   HERO_CONFIG.title: {hero_title}, showHeroBody: {show_hero_body}")
            print(f"   h1: {h1_clean}, h2: {h2_clean[:2]}")
        else:
            print(f"✔ {filename} -> {title_source}")

    return missing_title

all_missing = {}
for p in ['teacher', 'student', 'principal', 'admin']:
    all_missing[p] = analyze_portal(p)

print("\n\nSUMMARY OF PAGES MISSING VISIBLE TITLE:")
for p, lst in all_missing.items():
    print(f"\n{p.upper()} ({len(lst)} pages):")
    for item in lst:
        print(f"  - {item['file']} (HERO_CONFIG.title: '{item['hero_title']}', H1: {item['h1']})")
