import os
import re
from pathlib import Path

def scan_all_pages():
    pages_dir = Path("pages")
    html_files = list(pages_dir.glob("**/*.html"))
    # Also check root html files
    for f in Path(".").glob("*.html"):
        html_files.append(f)
        
    print(f"Total HTML files found: {len(html_files)}")
    
    results = []
    
    for p in sorted(html_files):
        try:
            content = p.read_text(encoding="utf-8")
        except Exception as e:
            continue
            
        # 1. Browser title
        title_match = re.search(r'<title>(.*?)</title>', content, re.IGNORECASE | re.DOTALL)
        doc_title = title_match.group(1).strip() if title_match else None
        
        # 2. Hero banner element
        has_hero_banner = 'id="heroBanner"' in content or "id='heroBanner'" in content
        
        # 3. HERO_CONFIG in script
        has_hero_config = "HERO_CONFIG" in content
        hero_title_match = re.search(r'title:\s*["\']([^"\']+)["\']', content)
        hero_title = hero_title_match.group(1) if hero_title_match else None
        
        # 4. Shared compact header or main h1
        h1_matches = re.findall(r'<h1[^>]*>(.*?)</h1>', content, re.IGNORECASE | re.DOTALL)
        # clean h1 tags
        clean_h1 = [re.sub(r'<[^>]+>', '', h).strip() for h in h1_matches]
        
        # 5. Check if page has any header or compact header
        has_compact_header = "compact-header" in content or "page-header" in content or "detail-header" in content
        
        results.append({
            "path": str(p).replace("\\", "/"),
            "doc_title": doc_title,
            "has_hero_banner": has_hero_banner,
            "has_hero_config": has_hero_config,
            "hero_title": hero_title,
            "h1": clean_h1,
            "has_compact_header": has_compact_header
        })
        
    # Analyze by portal
    portals = {}
    for r in results:
        parts = r["path"].split("/")
        portal = parts[1] if parts[0] == "pages" and len(parts) > 1 else "root"
        portals.setdefault(portal, []).append(r)
        
    for portal, items in sorted(portals.items()):
        print(f"\n=== PORTAL: {portal} ({len(items)} pages) ===")
        missing_title = [i for i in items if not i["doc_title"] or i["doc_title"] == "NGIS" or "untitled" in i["doc_title"].lower()]
        missing_heading = [i for i in items if not i["h1"] and not i["hero_title"]]
        no_hero = [i for i in items if not i["has_hero_banner"]]
        print(f"  Missing or generic <title>: {len(missing_title)}")
        for m in missing_title:
            print(f"    - {m['path']} (title: '{m['doc_title']}')")
        print(f"  Missing both H1 and HERO_CONFIG title: {len(missing_heading)}")
        for m in missing_heading:
            print(f"    - {m['path']}")
            
    # Write full JSON to scratch for deeper analysis
    import json
    with open("scratch/page_title_audit_all.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("\nSaved full audit to scratch/page_title_audit_all.json")

if __name__ == "__main__":
    scan_all_pages()
