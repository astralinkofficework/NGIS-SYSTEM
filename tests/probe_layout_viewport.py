"""
Probe: Global Full-Viewport Layout Standard (AGENTS.md "Global Full-Viewport
Layout Standard (No Bottom Gaps)").

For every page under pages/ (plus root app pages), loads the page at desktop
(1440x900) and mobile (390x844) viewports and asserts:
  1. No horizontal overflow (scrollWidth <= clientWidth + tolerance).
  2. No excess bottom whitespace: gap between the last visible in-flow content
     bottom edge and the document scrollHeight must stay within the page's
     legitimate clearance (mobile body dock clearance 88px + workspace padding;
     desktop workspace padding only).

Exit code 0 = clean, 1 = violations found.
"""
import sys
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGES_DIR = ROOT / "pages"
BASE = "http://127.0.0.1:3000/"

# Splash / error pages where centered full-viewport layout is by design.
SPLASH_PAGES = {
    "index.html", "pages-directory.html", "sitemap.html", "404.html",
    "pages/shared/404.html", "pages/shared/error.html",
    "pages/shared/access-denied.html", "pages/shared/onboarding.html",
    "pages/shared/login.html", "pages/admin/admin-timetable-management.html",
    "pages/teacher/teacher-announcements.html", "pages/student/student-announcements.html",
}

DESKTOP = {"width": 1440, "height": 900}
MOBILE = {"width": 390, "height": 844}

# Bottom gap thresholds (px). Mobile includes the 88px body dock clearance.
GAP_DESKTOP = 64
GAP_MOBILE = 168
H_OVERFLOW_TOL = 2

JS_PROBE = """
() => {
  const doc = document.documentElement;
  const out = { scrollW: doc.scrollWidth, clientW: doc.clientWidth,
                scrollH: doc.scrollHeight, innerH: window.innerHeight,
                lastBottom: 0, fixedBottoms: [] };
  let last = 0;
  const all = doc.querySelectorAll('*');
  for (const el of all) {
    if (el.offsetParent === null && el !== doc.body) continue; // fixed/hidden subtree roots
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.position === 'sticky') { out.fixedBottoms.push(el); continue; }
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.height <= 0 || r.width <= 0) continue;
    if (r.bottom > doc.scrollHeight + 4) continue;
    // Only leaf-ish content counts: element with no element children
    if (el.children.length === 0 && !['SCRIPT','STYLE','LINK','META','NOSCRIPT','BR'].includes(el.tagName)) {
      if (r.bottom > last) last = r.bottom;
    }
  }
  out.lastBottom = last;
  out.gap = Math.round(doc.scrollHeight - last);
  out.hOverflow = Math.round(doc.scrollWidth - doc.clientWidth);
  return out;
}
"""


def iter_pages():
    rels = []
    for p in sorted(PAGES_DIR.rglob("*.html")):
        rels.append(str(p.relative_to(ROOT)).replace("\\", "/"))
    for name in ["index.html"]:
        if (ROOT / name).exists():
            rels.append(name)
    return [r for r in rels if not r.endswith(".bak") and "NGIS-audit-evidence" not in r]


def main():
    pages = iter_pages()
    violations = []
    results = {}
    with sync_playwright() as p:
        exe = Path(r"C:\Users\oudom\AppData\Local\ms-playwright\chromium-1228\chrome-win64\chrome.exe")
        browser = p.chromium.launch(executable_path=str(exe) if exe.exists() else None)
        for label, viewport, gap_limit in (("desktop", DESKTOP, GAP_DESKTOP),
                                           ("mobile", MOBILE, GAP_MOBILE)):
            ctx = browser.new_context(viewport=viewport)
            page = ctx.new_page()
            for rel in pages:
                url = BASE + rel
                try:
                    page.goto(url, wait_until="networkidle", timeout=20000)
                except Exception:
                    try:
                        page.goto(url, wait_until="load", timeout=20000)
                    except Exception as exc:
                        violations.append({"page": rel, "viewport": label, "issue": f"load failed: {exc}"})
                        continue
                try:
                    d = page.evaluate(JS_PROBE)
                except Exception as exc:
                    violations.append({"page": rel, "viewport": label, "issue": f"probe failed: {exc}"})
                    continue
                issues = []
                if d["hOverflow"] > H_OVERFLOW_TOL:
                    issues.append(f"horizontal overflow {d['hOverflow']}px")
                is_splash = rel in SPLASH_PAGES
                if not is_splash and d["gap"] > gap_limit and d["scrollH"] > d["innerH"] * 0.4:
                    issues.append(f"bottom gap {d['gap']}px (limit {gap_limit})")
                results[f"{label}:{rel}"] = d
                if issues:
                    violations.append({"page": rel, "viewport": label, "issue": "; ".join(issues)})
            ctx.close()
        browser.close()

    out = {"summary": {"pages": len(pages), "violations": len(violations)},
           "violations": violations}
    (ROOT / "tests" / "layout_viewport_audit.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")

    print(f"Pages checked: {len(pages)} x 2 viewports")
    if violations:
        print(f"VIOLATIONS: {len(violations)}")
        for v in violations[:40]:
            print(f"  [{v['viewport']}] {v['page']}: {v['issue']}")
        sys.exit(1)
    print("CLEAN: no horizontal overflow, no excess bottom gaps.")


if __name__ == "__main__":
    main()
