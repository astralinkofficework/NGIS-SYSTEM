"""
Teacher Portal Design Audit — discovers every Teacher Portal page and inventories
design inconsistencies BEFORE any changes. Output: JSON inventory + console summary.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEACHER_DIR = ROOT / "pages" / "teacher"
SHARED_DIR = ROOT / "pages" / "shared"
OUT = ROOT / "tests" / "teacher_portal_inventory.json"

# ── Discover teacher-accessible shared pages from all_pages_data.js ──
apd = (ROOT / "all_pages_data.js").read_text(encoding="utf-8")
shared_pages = []
for m in re.finditer(r'\{[^{}]*?url:\s*["\']([^"\']*shared/[^"\']+\.html)["\'][^{}]*?\}', apd):
    block = m.group(0)
    roles = re.findall(r'roles:\s*\[([^\]]*)\]', block)
    roles_str = roles[0] if roles else ""
    if "teacher" in roles_str or '"*"' in roles_str or "'*'" in roles_str:
        shared_pages.append(m.group(1))
shared_pages = sorted(set(shared_pages))

def page_kind(path):
    """Classify page content type."""
    html = path.read_text(encoding="utf-8")
    return html

def audit_file(path, portal):
    html = path.read_text(encoding="utf-8")
    name = f"{portal}/{path.name}"
    a = {"page": name, "bytes": len(html)}

    # ── Title section ──
    a["has_hero_config"] = "window.HERO_CONFIG" in html
    a["hero_config_title"] = (re.search(r"HERO_CONFIG\s*=\s*\{[^}]*?title:\s*['\"]([^'\"]+)", html) or [None]) and (
        (re.search(r"HERO_CONFIG\s*=\s*\{.{0,400}?title:\s*['\"]([^'\"]+)['\"]", html, re.S) or [None, None])[1]
    )
    a["has_hero_body_div"] = bool(re.search(r'class="[^"]*hero-body', html))
    a["has_pagetitle_block"] = "PageTitleAndActions" in html or bool(re.search(r"<h1[^>]*>.*?(bar-chart|icons-3d|data-ngis-icon)", html[:60000], re.S))
    a["has_h1"] = bool(re.search(r"<h1[\s>]", html))
    a["h1_count"] = len(re.findall(r"<h1[\s>]", html))
    # divider under title: border-b on a title wrapper
    a["title_divider"] = bool(re.search(r"(PageTitleAndActions|title-row|page-title)[^<]*", html)) and bool(
        re.search(r'border-b[^"]*["\'][^>]*>\s*(<div>\s*<h1|<h1)', html, re.S)
    ) or bool(re.search(r'border-b border-slate-200[^>]*>\s*<div>\s*<h1', html, re.S))
    a["has_compact_header"] = "ngis-compact-header" in html

    # ── KPI / stat cards ──
    a["kpi_sections"] = len(re.findall(r'data-purpose="summary-kpis"|summary-kpis|kpi-grid|stats-grid|stat-card', html))
    a["kpi_cards_2xl"] = len(re.findall(r'text-2xl font-medium text-slate-900[^"]*font-mono', html))
    a["kpi_other_big"] = len(re.findall(r'text-3xl|text-4xl', html))
    a["kpi_labels_upper"] = len(re.findall(r'uppercase tracking-wider', html))

    # ── Tables ──
    a["tables"] = len(re.findall(r"<table[\s>]", html))
    a["table_classes"] = sorted(set(re.findall(r'<table[^>]*class="([^"]+)"', html)))[:4]
    a["thead_classes"] = sorted(set(re.findall(r'<thead[^>]*class="([^"]+)"', html)))[:4]
    a["th_uppercase"] = len(re.findall(r"uppercase[^>]*>\s*<th|<th[^>]*class=\"[^\"]*uppercase", html))
    a["green_thead"] = len(re.findall(r'<thead[^>]*class="[^"]*(?:bg-brand-50|bg-\[#E|bg-emerald-50|bg-ngis-50)', html))

    # ── Filters / search ──
    a["search_inputs"] = len(re.findall(r'type="text"[^>]*placeholder="[^"]*[Ss]earch|searchInput', html))
    a["selects"] = len(re.findall(r"<select[\s>]", html))
    a["filter_tabs"] = len(re.findall(r'filter-tab|segmented|ngis-segmented', html))

    # ── Buttons ──
    a["primary_green_btns"] = len(re.findall(r'bg-\[#176B45\]|bg-brand-700|bg-ngis-900', html))
    a["nonstandard_btn_colors"] = sorted(set(re.findall(r'bg-\[(?!#176B45|#F7F9F7|#E1E9E3|#0F5132)[0-9A-Fa-f]{6}\]', html)))[:8]

    # ── Icons ──
    a["icons_3d"] = len(re.findall(r'icons-3d/', html))
    a["emoji_icons"] = len(re.findall(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', html))
    a["ph_icons"] = len(re.findall(r'ph-bold ph-|ph ph-', html))
    a["ngis_icons"] = len(re.findall(r'data-ngis-icon', html))
    a["inline_svg_icons"] = len(re.findall(r'<svg[^>]*stroke="currentColor"', html))

    # ── Spacing containers ──
    a["content_containers"] = sorted(set(re.findall(r'class="p-4 sm:p-6 lg:p-8[^"]*"', html)))[:3]
    a["other_containers"] = sorted(set(re.findall(r'class="(?!p-4 sm:p-6 lg:p-8)(?:px|py|p)-\d+ [^"]*max-w-\[\d+px\][^"]*"', html)))[:3]

    # ── Misc ──
    a["uses_layout_js"] = "layout.js" in html
    a["hero_config_isDashboard"] = bool(re.search(r"isDashboard:\s*true", html))
    return a


def main():
    inventory = {"teacher": [], "shared_teacher_accessible": shared_pages, "shared": []}
    for f in sorted(TEACHER_DIR.glob("*.html")):
        inventory["teacher"].append(audit_file(f, "teacher"))
    for rel in shared_pages:
        p = ROOT / "pages" / rel.replace("/", "\\") if "\\" in rel else ROOT / "pages" / rel
        p = ROOT / "pages" / rel
        if p.exists():
            inventory["shared"].append(audit_file(p, "shared"))

    OUT.write_text(json.dumps(inventory, indent=2), encoding="utf-8")

    # Console summary
    print(f"Teacher pages: {len(inventory['teacher'])}  |  teacher-accessible shared: {len(shared_pages)}")
    print("\n== TITLE SECTION ==")
    for a in inventory["teacher"]:
        print(f"  {a['page']:45} h1={a['has_h1']} title-block={a['has_pagetitle_block']} hero-body={a['has_hero_body_div']} 3d-icons={a['icons_3d']} compact={a['has_compact_header']}")
    print("\n== KPI CARDS ==")
    for a in inventory["teacher"]:
        if a["kpi_sections"] or a["kpi_cards_2xl"] or a["kpi_other_big"]:
            print(f"  {a['page']:45} sections={a['kpi_sections']} 2xl-cards={a['kpi_cards_2xl']} 3xl/4xl={a['kpi_other_big']}")
    print("\n== TABLES ==")
    for a in inventory["teacher"]:
        if a["tables"]:
            print(f"  {a['page']:45} tables={a['tables']} green-head={a['green_thead']} classes={a['table_classes'][:2]}")
    print("\n== ICON ANOMALIES (emoji / 3d) ==")
    for a in inventory["teacher"] + inventory["shared"]:
        if a["emoji_icons"] or a["icons_3d"]:
            print(f"  {a['page']:45} emoji={a['emoji_icons']} 3d={a['icons_3d']}")
    print("\n== NONSTANDARD BUTTON COLORS ==")
    for a in inventory["teacher"]:
        if a["nonstandard_btn_colors"]:
            print(f"  {a['page']:45} {a['nonstandard_btn_colors']}")
    print("\n== CONTENT CONTAINERS ==")
    seen = {}
    for a in inventory["teacher"]:
        for c in a["content_containers"]:
            seen[c] = seen.get(c, 0) + 1
        for c in a["other_containers"]:
            seen[c] = seen.get(c, 0) + 1
    for c, n in sorted(seen.items(), key=lambda kv: -kv[1]):
        print(f"  {n:2}x  {c[:110]}")

if __name__ == "__main__":
    main()
