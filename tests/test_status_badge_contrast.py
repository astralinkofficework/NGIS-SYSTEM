"""
NGIS-SYSTEM — Status Badge Contrast Regression Suite
====================================================
Guards against white-on-pastel (illegible) status badges caused by the
collision between status-badges.css (solid pills, white descendant text) and
stitch-design.css (light-tinted semantic containers).

Run (dev server on http://127.0.0.1:3000):
    py -3.14 tests/test_status_badge_contrast.py
"""
import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
PAGES = [
    "pages/teacher/teacher-reports.html",
    "pages/teacher/teacher-submissions.html",
    "pages/teacher/teacher-roster.html",
    "pages/teacher/teacher-exams.html",
]

PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(f"{name}: {detail}")
        print(f"  FAIL [{name}] {detail}")


def main():
    global PASSED, FAILED
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-proxy-server"])
        pg = browser.new_page(viewport={"width": 1440, "height": 900})
        for rel in PAGES:
            for _ in range(3):
                resp = pg.goto(BASE + "/" + rel, wait_until="domcontentloaded", timeout=15000)
                pg.wait_for_timeout(500)
                if resp and resp.status == 429:
                    pg.wait_for_timeout(4000)
                    continue
                break
            badges = pg.evaluate(r"""()=>{
                const out=[];
                for(const b of document.querySelectorAll('.status-badge,.ngis-status-badge,.st-pill,.roster-status-pill,.badge')){
                    const bc=getComputedStyle(b);
                    if(!(b.offsetWidth||b.offsetHeight)) continue;
                    const lbl=b.querySelector('.ngis-status-label')||b.firstElementChild;
                    const lc=lbl?getComputedStyle(lbl):bc;
                    out.push({text:b.textContent.trim().slice(0,30),bg:bc.backgroundColor,fg:lc.color});
                }
                return out;
            }""")
            name = os.path.basename(rel)
            check(f"{name}.has_badges", len(badges) > 0, "no visible badges")
            for b in badges:
                m = b["bg"].replace("rgba", "rgb").removeprefix("rgb(").removesuffix(")").split(",")
                lum = (int(m[0]) * 0.299 + int(m[1]) * 0.587 + int(m[2]) * 0.114) if len(m) >= 3 else 0
                fm = b["fg"].replace("rgba", "rgb").removeprefix("rgb(").removesuffix(")").split(",")
                white = len(fm) >= 3 and int(fm[0]) > 240 and int(fm[1]) > 240 and int(fm[2]) > 240
                check(f"{name}.no_white_on_pastel[{b['text']}]", not (lum > 195 and white), str(b))
        browser.close()

    print(f"\nStatus badge contrast checks: {PASSED} passed, {len(FAILED)} failed")
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
