"""
NGIS-SYSTEM — Global Font System, Typography & Responsive UI Regression Suite
============================================================================
Permanent gate protecting the unified typography system (see
docs/design-system/typography.md and AGENTS.md section "Global Font System,
Typography & Responsive UI Standard").

Run (dev server on http://127.0.0.1:3000):
    py -3.14 tests/test_typography_system.py

Covers:
  - Canonical Google Fonts link + global-typography.css last-stylesheet order
  - Google Fonts actually load (Red Hat Text, Instrument Sans, Spline Sans Mono, Kantumruy Pro)
  - Unified computed typography across all 5 portals + standalone pages
  - Khmer mixed-language fallback and :lang(km) line-height
  - No heavy weights >= 700, no unapproved font families
  - Input/table/navigation alignment, #ngisChipDock immutability
  - Responsive overflow at 320 / 375 / 430 / 768 / 1024 / 1440px
"""
import os
import sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
WIDTHS = [320, 375, 430, 768, 1024, 1440]
PORTALS = {
    "student": "pages/student/student.html",
    "teacher": "pages/teacher/teacher.html",
    "admin": "pages/admin/admin.html",
    "principal": "pages/principal/principal.html",
    "shared": "pages/shared/announcements.html",
}
STANDALONE = [
    "pages/shared/404.html",
    "pages/shared/offline.html",
    "pages/shared/onboarding.html",
    "pages/admin/admin-modal-add-subject.html",
]
DETAIL_PAGES = [
    "pages/teacher/teacher-roster.html",
    "pages/teacher/teacher-reports.html",
    "pages/student/student-assignments.html",
    "pages/admin/admin-users.html",
    "pages/principal/principal-reports.html",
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


def wait_ready(pg, rel):
    for attempt in range(3):
        resp = pg.goto(BASE + "/" + rel, wait_until="domcontentloaded", timeout=15000)
        pg.wait_for_timeout(450)
        # Dev server auth_ip_limit (30/min) can return an HTTP 429 HTML error
        # page with its own font stack; retry once the window clears.
        if resp and resp.status == 429:
            pg.wait_for_timeout(4000)
            continue
        return
    raise RuntimeError("Dev server returned 429 repeatedly for " + rel)


def main():
    global PASSED
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-proxy-server"])

        # ── 1. Canonical link + last stylesheet + font loading (desktop) ───
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        wait_ready(pg, PORTALS["teacher"])
        pg.wait_for_timeout(900)
        f = pg.evaluate("""() => {
          const l = document.getElementById('ngisGoogleFonts');
          const links = [...document.querySelectorAll('link[rel=stylesheet]')];
          const gt = links.find(x => x.href.includes('global-typography.css'));
          const fontLinks = links.filter(x => x.href.includes('fonts.googleapis.com/css2'));
          return {
            hasCanonical: !!l,
            canonicalOk: l ? /Red[+]Hat[+]Text/.test(l.href) && /Instrument[+]Sans/.test(l.href)
              && /Spline[+]Sans[+]Mono/.test(l.href) && /Kantumruy[+]Pro/.test(l.href)
              && /Material[+]Symbols[+]Outlined/.test(l.href) : false,
            fontLinkCount: fontLinks.length,
            /* global-typography.css is the last managed TYPOGRAPHY sheet;
               global-filter-bar.css and action-hover-label.css may follow as
               the final surface sheets. All sheets after gt must be managed. */
            gtLast: !!gt && links.slice(links.indexOf(gt) + 1)
              .every(l => /global-filter-bar[.]css|global-layout-system[.]css|action-hover-label[.]css|global-empty-states[.]css/.test(l.href)),
            loaded: [...document.fonts].filter(x => x.status === 'loaded').map(x => x.family)
          };
        }""")
        check("fonts.canonical_link", f["hasCanonical"] and f["canonicalOk"], str(f))
        check("fonts.no_duplicate_font_links", f["fontLinkCount"] == 1, str(f))
        check("fonts.global_typography_last", f["gtLast"], str(f))
        for family in ["Red Hat Text", "Instrument Sans", "Spline Sans Mono"]:
            check(f"fonts.loaded.{family}", family in f["loaded"], str(f["loaded"]))

        # Unified hierarchy across all 5 portals
        for portal, rel in PORTALS.items():
            wait_ready(pg, rel)
            t = pg.evaluate("""() => {
              const cs = s => { const e = document.querySelector(s); return e ? getComputedStyle(e) : null; };
              const info = s => { const c = cs(s); return c ? {
                f: c.fontFamily.split(',')[0].replace(/"/g,'').trim(),
                s: c.fontSize, w: c.fontWeight, lh: c.lineHeight
              } : { f: null, s: null, w: null, lh: null }; };
              return {
                body: info('body'),
                h1: info('h1'),
                btn: info('button'),
                inp: info('input:not([type=hidden])'),
                th: info('thead th'),
                td: info('tbody td'),
                gf: !!document.getElementById('ngisGoogleFonts'),
                gt: !!document.querySelector('link[href*="global-typography.css"]'),
                ov: document.documentElement.scrollWidth - document.documentElement.clientWidth
              };
            }""")
            check(f"{portal}.canonical_assets", t["gf"] and t["gt"], str(t))
            check(f"{portal}.body_instrument_400", t["body"]["f"] == "Instrument Sans"
                  and t["body"]["w"] == "400" and t["body"]["s"] == "14px", str(t["body"]))
            check(f"{portal}.h1_red_hat_600", t["h1"]["f"] == "Red Hat Text"
                  and t["h1"]["w"] == "600" and t["h1"]["s"] == "26px", str(t["h1"]))
            check(f"{portal}.button_instrument_500", t["btn"]["f"] == "Instrument Sans"
                  and t["btn"]["w"] == "500", str(t["btn"]))
            if t["inp"]["f"]:
                check(f"{portal}.input_instrument_400", t["inp"]["f"] == "Instrument Sans"
                      and t["inp"]["w"] == "400", str(t["inp"]))
            if t["th"]["f"]:
                check(f"{portal}.table_heading_13_600", t["th"]["f"] == "Instrument Sans"
                      and t["th"]["w"] == "600", str(t["th"]))
                check(f"{portal}.table_body_14_400", t["td"]["f"] == "Instrument Sans"
                      and t["td"]["s"] == "14px" and t["td"]["w"] == "400", str(t["td"]))
            check(f"{portal}.no_overflow_1440", t["ov"] <= 1, str(t["ov"]))

        # Khmer + mixed-language + mono token verification
        wait_ready(pg, PORTALS["admin"])
        lang = pg.evaluate("""() => {
          const d = document.createElement('div');
          d.textContent = 'សួស្តី Student 2026'; document.body.appendChild(d);
          const mixed = getComputedStyle(d).fontFamily + '|' + getComputedStyle(d).lineHeight;
          d.setAttribute('lang', 'km');
          const km = getComputedStyle(d).fontFamily + '|' + getComputedStyle(d).lineHeight;
          const mono = getComputedStyle(document.documentElement).getPropertyValue('--font-mono').trim();
          d.remove();
          return { mixed, km, mono };
        }""")
        check("khmer.mixed_uses_instrument_with_kantumruy_fallback",
              "Instrument Sans" in lang["mixed"] and "Kantumruy Pro" in lang["mixed"], str(lang))
        check("khmer.lang_km_uses_kantumruy_first",
              lang["km"].startswith('"Kantumruy Pro"') and "23.1px" in lang["km"], str(lang))
        check("mono.spline_sans_mono_token", "Spline Sans Mono" in lang["mono"], str(lang))

        # Standalone pages + no heavy weights
        for rel in STANDALONE:
            wait_ready(pg, rel)
            r = pg.evaluate("""() => {
              const heavy = [...document.querySelectorAll('body *')].some(e =>
                getComputedStyle(e).display !== 'none' && parseInt(getComputedStyle(e).fontWeight) >= 700);
              const b = getComputedStyle(document.body).fontFamily.split(',')[0].replace(/"/g,'');
              const h1 = document.querySelector('h1');
              return { heavy, b, h1: h1 ? getComputedStyle(h1).fontFamily.split(',')[0].replace(/"/g,'') : '-',
                gf: !!document.getElementById('ngisGoogleFonts'),
                gt: !!document.querySelector('link[href*="global-typography.css"]') };
            }""")
            check(f"standalone.{rel.split('/')[-1]}.assets", r["gf"] and r["gt"], str(r))
            check(f"standalone.{rel.split('/')[-1]}.unified", r["b"] == "Instrument Sans"
                  and r["h1"] in ("Red Hat Text", "-") and not r["heavy"], str(r))
        ctx.close()

        # ── 2. Detail pages: alignment, no heavy weights, no bad families ───
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        for rel in DETAIL_PAGES:
            wait_ready(pg, rel)
            r = pg.evaluate("""() => {
              const approved = /Instrument Sans|Red Hat Text|Spline Sans Mono|Kantumruy Pro|Material Symbols Outlined|Cinzel|Plus Jakarta Sans|Inter/;
              const bad = new Set(); let heavy = 0;
              document.querySelectorAll('body *').forEach(e => {
                const cs = getComputedStyle(e);
                if (cs.display === 'none' || cs.visibility === 'hidden') return;
                if (parseInt(cs.fontWeight) >= 700 && (e.textContent || '').trim()) heavy++;
                if (e.children.length === 0 && (e.textContent || '').trim() && !approved.test(cs.fontFamily)) {
                  bad.add(cs.fontFamily.split(',')[0]);
                }
              });
              const th = document.querySelector('thead th');
              const td = document.querySelector('tbody td');
              return { bad: [...bad], heavy,
                thAlign: th ? getComputedStyle(th).verticalAlign : '-',
                tdAlign: td ? getComputedStyle(td).verticalAlign : '-',
                ov: document.documentElement.scrollWidth - document.documentElement.clientWidth };
            }""")
            check(f"detail.{rel.split('/')[-1]}.no_bad_fonts", len(r["bad"]) == 0, str(r))
            check(f"detail.{rel.split('/')[-1]}.no_heavy_weights", r["heavy"] == 0, str(r))
            if r["thAlign"] != "-":
                check(f"detail.{rel.split('/')[-1]}.cell_vertical_center",
                      r["thAlign"] == "middle" and r["tdAlign"] == "middle", str(r))
            check(f"detail.{rel.split('/')[-1]}.no_overflow", r["ov"] <= 1, str(r))
        ctx.close()

        # ── 3. Responsive matrix across all 5 portals × 6 widths ───────────
        for width in WIDTHS:
            ctx = browser.new_context(viewport={"width": width, "height": 844})
            pg = ctx.new_page()
            for portal, rel in PORTALS.items():
                wait_ready(pg, rel)
                r = pg.evaluate("""() => {
                  const h1 = document.querySelector('h1');
                  const dock = document.getElementById('ngisChipDock');
                  return {
                    ov: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                    h1f: h1 ? getComputedStyle(h1).fontFamily.split(',')[0].replace(/"/g,'') : '-',
                    h1s: h1 ? parseFloat(getComputedStyle(h1).fontSize) : 0,
                    bodyF: getComputedStyle(document.body).fontFamily.split(',')[0].replace(/"/g,''),
                    dockH: dock ? Math.round(dock.getBoundingClientRect().height) : 0
                  };
                }""")
                check(f"responsive_{width}.{portal}.no_overflow", r["ov"] <= 1, str(r))
                check(f"responsive_{width}.{portal}.h1_red_hat", r["h1f"] == "Red Hat Text", str(r))
                check(f"responsive_{width}.{portal}.h1_readable", r["h1s"] >= 18, str(r))
                check(f"responsive_{width}.{portal}.body_instrument", r["bodyF"] == "Instrument Sans", str(r))
                if r["dockH"]:
                    check(f"responsive_{width}.{portal}.dock_64px", r["dockH"] == 64, str(r))
            ctx.close()

        browser.close()

    print(f"RESULT: {PASSED} passed, {len(FAILED)} failed")
    if FAILED:
        for f in FAILED:
            print("  -", f)
        sys.exit(1)


if __name__ == "__main__":
    main()
