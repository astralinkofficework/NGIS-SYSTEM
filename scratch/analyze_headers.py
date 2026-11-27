import os
import re
from pathlib import Path
import json

def analyze_all_headers():
    pages = list(Path("pages").glob("**/*.html")) + list(Path(".").glob("*.html"))
    
    report = []
    
    for p in sorted(pages):
        path_str = str(p).replace("\\", "/")
        try:
            content = p.read_text(encoding="utf-8")
        except:
            continue
            
        doc_title_match = re.search(r'<title>(.*?)</title>', content, re.IGNORECASE | re.DOTALL)
        doc_title = doc_title_match.group(1).strip() if doc_title_match else ""
        
        has_hero_banner = 'id="heroBanner"' in content or "id='heroBanner'" in content
        has_hero_js = "hero.js" in content
        has_hero_config = "HERO_CONFIG" in content
        
        has_layout_js = "layout.js" in content
        
        # Check for H1
        h1_matches = re.findall(r'<h1[^>]*>(.*?)</h1>', content, re.IGNORECASE | re.DOTALL)
        clean_h1 = [re.sub(r'<[^>]+>', '', h).strip() for h in h1_matches]
        
        # Check hero config title
        hero_title_match = re.search(r'title:\s*["\']([^"\']+)["\']', content)
        hero_title = hero_title_match.group(1).strip() if hero_title_match else None
        
        # Check for compact header / detail header
        has_compact = any(k in content for k in [
            "compact-detail-header", "compact-header", "page-header", "page-title", "ngis-page-header"
        ])
        
        # Potential issues:
        issues = []
        if not doc_title or doc_title == "NGIS":
            issues.append("missing_or_generic_browser_title")
            
        if has_hero_banner and not has_hero_js and not has_compact:
            issues.append("heroBanner_present_but_hero_js_missing")
            
        if has_hero_banner and not has_hero_config and not has_compact:
            issues.append("heroBanner_present_but_HERO_CONFIG_missing")
            
        if not clean_h1 and not hero_title and not has_compact:
            issues.append("no_visible_heading_or_title")
            
        if not has_layout_js and "login" not in path_str and "index" not in path_str and "access-denied" not in path_str and "404" not in path_str:
            issues.append("missing_layout_js")
            
        report.append({
            "path": path_str,
            "doc_title": doc_title,
            "has_hero_banner": has_hero_banner,
            "has_hero_js": has_hero_js,
            "has_hero_config": has_hero_config,
            "hero_title": hero_title,
            "h1": clean_h1,
            "has_layout_js": has_layout_js,
            "issues": issues
        })
        
    print(f"Total analyzed: {len(report)}")
    issue_pages = [r for r in report if r["issues"]]
    print(f"Pages with issues: {len(issue_pages)}")
    
    # Group issues
    for r in issue_pages:
        print(f"\n{r['path']}:")
        print(f"  Title: '{r['doc_title']}'")
        print(f"  H1: {r['h1']}")
        print(f"  Hero Title: {r['hero_title']}")
        print(f"  Issues: {r['issues']}")
        
    with open("scratch/header_issues.json", "w", encoding="utf-8") as f:
        json.dump(issue_pages, f, indent=2)

if __name__ == "__main__":
    analyze_all_headers()
