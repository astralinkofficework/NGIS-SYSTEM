"""
Capture BEFORE/AFTER screenshots of all Teacher Portal pages.
Usage: python tests/shot_teacher_portal.py before|after
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PHASE = sys.argv[1] if len(sys.argv) > 1 else "before"
OUT = ROOT / "NGIS-audit-evidence" / "teacher-portal-2026-11-30" / PHASE
OUT.mkdir(parents=True, exist_ok=True)

BASE = "http://127.0.0.1:3000/pages/"

# Discovered dynamically from pages/teacher/*.html (stubs included for completeness)
PAGES = sorted(p.name for p in (ROOT / "pages" / "teacher").glob("*.html"))
SHARED = ["shared/announcements.html?portal=teacher", "shared/exams.html?portal=teacher",
          "shared/lessons.html?portal=teacher", "shared/news.html?portal=teacher"]

VIEWPORTS = {"desktop": {"width": 1440, "height": 900}, "mobile": {"width": 390, "height": 844}}

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for vp_name, vp in VIEWPORTS.items():
            page = browser.new_page(viewport=vp)
            for name in PAGES:
                url = BASE + "teacher/" + name
                tag = name.replace(".html", "")
                try:
                    try:
                        page.goto(url, wait_until="networkidle", timeout=20000)
                    except Exception:
                        page.goto(url, wait_until="load", timeout=20000)
                    page.wait_for_timeout(500)
                    page.screenshot(path=str(OUT / f"{tag}--{vp_name}.png"), full_page=False)
                    print(f"ok  {tag} {vp_name}")
                except Exception as e:
                    print(f"ERR {tag} {vp_name}: {str(e)[:80]}")
            for rel in SHARED:
                tag = rel.split("/")[-1].replace(".html", "").split("?")[0] + "-shared"
                try:
                    try:
                        page.goto(BASE + rel, wait_until="networkidle", timeout=20000)
                    except Exception:
                        page.goto(BASE + rel, wait_until="load", timeout=20000)
                    page.wait_for_timeout(500)
                    page.screenshot(path=str(OUT / f"{tag}--{vp_name}.png"), full_page=False)
                    print(f"ok  {tag} {vp_name}")
                except Exception as e:
                    print(f"ERR {tag} {vp_name}: {str(e)[:80]}")
            page.close()
        browser.close()
    print(f"Saved to {OUT}")

if __name__ == "__main__":
    main()
