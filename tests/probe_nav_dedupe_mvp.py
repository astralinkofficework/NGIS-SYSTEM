#!/usr/bin/env python3
"""
MVP probe — Duplicate navigation dedupe.
Verifies: no same-purpose duplicate Back affordances per view, refresh icon on
Try Again, contextual labels preserved, unrelated footer actions kept.
Desktop 1440 + mobile 390.
"""
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8933"
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ("  | " + str(detail) if detail else ""))


DUP_JS = """() => {
  const els = [...document.querySelectorAll('a, button')].filter(e => {
    if (e.offsetParent === null && getComputedStyle(e).position !== 'fixed') return false;
    const label = (e.textContent || '').trim();
    const aria = e.getAttribute('aria-label') || e.title || '';
    const icon = e.querySelector('[data-ngis-icon="back"], [class*="bi-arrow-left"], .material-symbols-outlined');
    const iconIsBack = icon && (icon.getAttribute('data-ngis-icon') === 'back' || /arrow-left|arrow_back/.test(icon.className||'') || (icon.textContent||'').trim()==='arrow_back');
    return /(^|\\s)back|go back|return to/i.test(label) || /back to/i.test(aria) || (iconIsBack && label.length < 30);
  });
  const groups = {};
  for (const e of els) {
    const key = (e.getAttribute('href') || e.getAttribute('onclick') || '').replace(/\\s+/g,' ').slice(0,60) || 'history';
    (groups[key] = groups[key] || []).push(1);
  }
  return Object.entries(groups).filter(([k,v]) => v.length > 1 && k !== 'history');
}"""


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pages = [
            ("admin-campus", BASE + "/pages/admin/admin-campus.html"),
            ("admin-department-detail", BASE + "/pages/admin/admin-department-detail.html"),
            ("teacher-student-profile", BASE + "/pages/teacher/teacher-student-profile.html"),
            ("lesson-details", BASE + "/pages/shared/lesson-details.html"),
        ]

        for label, url in pages:
            for w, vp in (("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844, "is_mobile": True})):
                ctx = browser.new_context(viewport=vp, is_mobile=vp.get("is_mobile", False))
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(url, wait_until="networkidle")
                pg.wait_for_timeout(700)

                if label == "lesson-details":
                    # force error state visible to inspect actions
                    pg.evaluate("""() => {
                        document.getElementById('ldContent') && (document.getElementById('ldContent').style.display='none');
                        document.getElementById('ldError').style.display='block';
                    }""")
                    pg.wait_for_timeout(200)
                    dups = pg.evaluate(DUP_JS)
                    check(f"{label} {w}: no duplicate Back in error view", not dups, dups)
                    eye = pg.evaluate("""() => [...document.querySelectorAll('#ldError button, #ldError a')]
                        .filter(e => /try again|retry/i.test(e.textContent) &&
                            e.querySelector('[data-ngis-icon="view"], .bi-eye')).length""")
                    check(f"{label} {w}: no eye icon on Try Again", eye == 0, eye)
                    refresh = pg.evaluate("""() => !!document.querySelector('#ldErrorRetry [data-ngis-icon="refresh"]')""")
                    check(f"{label} {w}: refresh icon on Try Again", refresh)
                    back_label = pg.evaluate("document.getElementById('ldErrorBack').textContent.trim()")
                    check(f"{label} {w}: contextual 'Back to Library' kept", "Back to Library" in back_label, back_label)
                else:
                    dups = pg.evaluate(DUP_JS)
                    check(f"{label} {w}: no duplicate same-target Back", not dups, dups)
                    if label == "teacher-student-profile":
                        crumb = pg.evaluate("""() => {
                            const c = document.querySelector('.tp-breadcrumb a');
                            return c && c.offsetParent !== null ? c.textContent.trim() : null;
                        }""")
                        check(f"{label} {w}: breadcrumb Back preserved & visible", crumb is not None, crumb)
                    if label in ("admin-campus", "admin-department-detail"):
                        kept = pg.evaluate("""() => {
                            const t = document.body.textContent;
                            const strip = [];
                            if (/Campus Audit Logs/.test(t)) strip.push('audit');
                            if (/Assign Faculty/.test(t)) strip.push('assign');
                            if (/Export Dossier/.test(t)) strip.push('export');
                            return strip;
                        }""")
                        check(f"{label} {w}: unrelated footer actions kept", len(kept) > 0, kept)

                check(f"{label} {w}: no JS errors", not errs, errs[:2])
                ctx.close()

        browser.close()

    failed = [r for r in results if not r[1]]
    print(f"\n=== {len(results) - len(failed)}/{len(results)} passed ===")
    if failed:
        for n, _, d in failed:
            print("FAILED:", n, d)
        sys.exit(1)


if __name__ == "__main__":
    run()
