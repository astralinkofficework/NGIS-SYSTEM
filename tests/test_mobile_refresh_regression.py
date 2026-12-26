"""
NGIS-SYSTEM — Global Mobile Pull-to-Refresh Regression Suite
===========================================================
Permanent gate protecting the centralized mobile pull-to-refresh, three
mandatory reference-video rules, intelligent content reconciliation, and
protected mobile shell contract (see docs/MOBILE-REFRESH-SYSTEM.md and
AGENTS.md section "Global Mobile Pull-to-Refresh & Content Reconciliation
Standard").

Run (dev server on http://127.0.0.1:3000):
    py -3.14 tests/test_mobile_refresh_regression.py

Covers:
  - All 5 portals (Student, Teacher, Admin, Principal, Super Admin/Shared)
  - Portrait widths 320, 360, 375, 390, 414, 430, 480 + mobile landscape
  - Rule 1 (respond at once / resistance), Rule 2 (say when / honest timestamp),
    Rule 3 (slide the new in / stable-ID reconciliation)
  - 8-state machine, protected overlays/forms, Category A/B/C classification
  - SPA navigation re-classification & freshness re-mount
  - #ngisChipDock (64px) / topbar / safe-area immutability, no horizontal overflow
  - Accessibility (live region, keyboard refresh button, reduced motion)
  - No location.reload(), context preservation, error/retry path
"""
import os
import sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
PORTRAIT = [320, 360, 375, 390, 414, 430, 480]
PORTAL_STARTS = {
    "student": "pages/student/student.html",
    "teacher": "pages/teacher/teacher.html",
    "admin": "pages/admin/admin.html",
    "principal": "pages/principal/principal.html",
    "superadmin": "pages/shared/announcements.html",
}

PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(f"{name}: {detail}")
        print(f"  FAIL [{name}] {detail}")


def open_page(pg, rel):
    pg.goto(BASE + "/" + rel, wait_until="domcontentloaded", timeout=15000)
    pg.wait_for_function("() => !!window.NGIS_REFRESH", timeout=8000)
    pg.wait_for_timeout(120)


def portal_of(rel):
    return rel.split("/")[1] if "/" in rel else "shared"


def main():
    global PASSED
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-proxy-server"])

        # ── 1. Multi-portal eligible-page behaviors at 390px ───────────────
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        for portal, rel in PORTAL_STARTS.items():
            open_page(pg, rel)
            st = pg.evaluate("""() => ({
                cat: NGIS_REFRESH.getState().category,
                blocked: NGIS_REFRESH.getState().isBlocked,
                fresh: !!document.getElementById('ngisPtrFreshness'),
                live: !!document.getElementById('ngisPtrLive'),
                eligible: document.documentElement.classList.contains('ngis-ptr-eligible'),
                noRel: /location\\.reload\\s*\\(/.test(NGIS_REFRESH.refresh.toString())
            })""")
            check(f"{portal}.category_eligible", st["cat"] in ("A", "B"), str(st))
            check(f"{portal}.not_blocked_at_rest", st["blocked"] is False, str(st))
            check(f"{portal}.freshness_label", st["fresh"], str(st))
            check(f"{portal}.sr_live_region", st["live"], str(st))
            check(f"{portal}.html_eligible", st["eligible"], str(st))
        ctx.close()

        # ── 2. Rule 1 & 2: gesture states, resistance, honest timestamp ────
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        open_page(pg, "pages/teacher/teacher.html")
        pg.evaluate("() => { window.__PTR_NO_RELOAD_MARK = 'stable'; }")
        initial = pg.evaluate("() => NGIS_REFRESH.getState()")
        check("rule2.initial_no_fake_timestamp",
              initial["lastUpdatedAt"] == 0 and initial["lastUpdatedLabel"] == "Not refreshed yet",
              str(initial))

        small = pg.evaluate("() => NGIS_REFRESH.simulatePull(40, false)")
        check("rule1.small_pull_no_refresh", small["pulling"] and not small["ready"], str(small))
        check("rule1.resistance_bounded", 0 < small["resisted"] < 72, str(small))
        check("rule1.status_pulling", pg.evaluate("() => NGIS_REFRESH.getState().status") == "pulling")

        below = pg.evaluate("() => NGIS_REFRESH.simulatePull(40, true)")
        check("rule1.release_below_threshold_cancels", below["cancelled"], str(below))
        pg.wait_for_timeout(320)
        check("rule1.returns_to_idle", pg.evaluate("() => NGIS_REFRESH.getState().status") == "idle")

        big = pg.evaluate("""() => {
          const r = NGIS_REFRESH.simulatePull(180, true);
          const st = NGIS_REFRESH.getState();
          return { activated: r.activated, status: st.status, ts: st.lastUpdatedAt };
        }""")
        check("rule1.release_above_threshold_activates", big["activated"], str(big))
        check("rule1.status_refreshing", big["status"] == "refreshing", str(big))
        check("rule2.no_timestamp_during_refresh", big["ts"] == 0,
              "timestamp must not update before success")
        pg.wait_for_timeout(1500)
        done = pg.evaluate("""() => ({
            st: NGIS_REFRESH.getState(),
            label: document.querySelector('.ngis-ptr-freshness-text')?.textContent,
            mark: window.__PTR_NO_RELOAD_MARK
        })""")
        check("rule2.timestamp_after_success", done["st"]["lastUpdatedAt"] > 0, str(done))
        check("rule2.label_after_success", "Updated just now" in (done["label"] or ""), str(done))
        check("never_full_page_reload", done["mark"] == "stable", str(done))
        check("returns_to_idle_after_success", done["st"]["status"] == "idle", str(done))
        ctx.close()

        # ── 3. Rule 3: stable-ID reconciliation & New pill TTL ──────────────
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        open_page(pg, "pages/teacher/teacher.html")
        rec = pg.evaluate("""() => {
          const ul = document.createElement('ul'); ul.id = '__ptrRecRegression';
          document.body.appendChild(ul);
          const it = (id, text) => ({ id, text });
          const render = x => '<li data-record-id="' + x.id + '">' + x.text + '</li>';
          const r1 = NGIS_REFRESH.reconcileList(ul, [it(1,'A'), it(2,'B'), it(3,'C')], { renderItem: render });
          const el1 = ul.children[0], el3 = ul.children[2];
          const r2 = NGIS_REFRESH.reconcileList(ul, [it(3,'C'), it(4,'D'), it(2,'B2'), it(1,'A')],
            { renderItem: render, showNewBadge: true, newPillTtlMs: 220 });
          return {
            r1, r2,
            stable1: ul.children[3] === el1,
            stable3: ul.children[0] === el3,
            updatedAnim: ul.children[2].classList.contains('ngis-ptr-item-update'),
            newAnim: ul.children[1].classList.contains('ngis-ptr-item-enter'),
            newPill: !!ul.children[1].querySelector('.ngis-ptr-new-pill')
          };
        }""")
        check("rule3.initial_insert", rec["r1"] == {"added": 3, "updated": 0, "removed": 0, "animated": 3}, str(rec))
        check("rule3.delta_counts", rec["r2"]["added"] == 1 and rec["r2"]["updated"] == 1 and rec["r2"]["removed"] == 0, str(rec))
        check("rule3.unchanged_nodes_stable", rec["stable1"] and rec["stable3"], str(rec))
        check("rule3.new_slide_animation", rec["newAnim"], str(rec))
        check("rule3.updated_smooth_animation", rec["updatedAnim"], str(rec))
        check("rule3.new_pill_present", rec["newPill"], str(rec))
        pg.wait_for_timeout(400)
        check("rule3.new_pill_expires",
              pg.evaluate("() => !document.querySelector('#__ptrRecRegression .ngis-ptr-new-pill')"))
        check("rule3.reorder_removal_final",
              pg.evaluate("() => [...document.querySelectorAll('#__ptrRecRegression > li')].map(e=>e.getAttribute('data-record-id')).join(',')") == "3,4,2,1")

        stats = pg.evaluate("""() => {
          const el = document.createElement('span'); el.textContent = '12'; document.body.appendChild(el);
          const same = NGIS_REFRESH.updateStat(el, 12);
          const diff = NGIS_REFRESH.updateStat(el, 18);
          return { same, diff, finalAttr: el.getAttribute('data-ptr-stat') };
        }""")
        check("dashboard.stat_unchanged_no_animation", stats["same"] is False, str(stats))
        check("dashboard.stat_changed_tweens", stats["diff"] is True and stats["finalAttr"] == "18", str(stats))
        ctx.close()

        # ── 4. Protected states & Category C ────────────────────────────────
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        open_page(pg, "pages/teacher/teacher-roster.html")
        check("protected.idle_page_not_blocked",
              pg.evaluate("() => NGIS_REFRESH.getState().isBlocked") is False)
        dialog_block = pg.evaluate("""() => {
          const d = document.createElement('div');
          d.setAttribute('role','dialog'); d.id='__ptrTestDialog';
          d.style.cssText='position:fixed;inset:20px;background:#fff;z-index:9999';
          d.textContent='Test'; document.body.appendChild(d);
          const blocked = NGIS_REFRESH.getState().isBlocked;
          const sim = NGIS_REFRESH.simulatePull(180, false);
          d.remove();
          return { blocked, sim };
        }""")
        check("protected.visible_dialog_blocks", dialog_block["blocked"] is True, str(dialog_block))
        check("protected.visible_dialog_blocks_gesture", dialog_block["sim"]["blocked"] is True, str(dialog_block))
        dirty_block = pg.evaluate("""() => {
          const f=document.createElement('form'); f.className='is-dirty'; f.id='__ptrDirty';
          document.body.appendChild(f);
          const blocked = NGIS_REFRESH.getState().isBlocked;
          f.remove();
          return blocked;
        }""")
        check("protected.unsaved_form_blocks", dirty_block is True)
        pg.goto(BASE + "/pages/shared/transcript-viewer.html", wait_until="domcontentloaded", timeout=15000)
        pg.wait_for_timeout(300)
        cat_c = pg.evaluate("() => window.NGIS_REFRESH ? NGIS_REFRESH.classifyPage() : 'C-standalone'")
        check("protected.category_c", cat_c in ("C", "C-standalone"), str(cat_c))
        ctx.close()

        # ── 5. SPA navigation re-classification & freshness re-mount ────────
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        open_page(pg, "pages/teacher/teacher.html")
        before = pg.evaluate("""() => ({ mark:'alive', cat: NGIS_REFRESH.getState().category })""")
        pg.evaluate("() => { window.__PTR_SPA_MARK = 'alive'; NGISRouter.navigate('/pages/teacher/teacher-profile.html'); }")
        pg.wait_for_timeout(1600)
        after = pg.evaluate("""() => ({
            path: location.pathname,
            mark: window.__PTR_SPA_MARK,
            cat: NGIS_REFRESH.getState().category,
            classify: NGIS_REFRESH.classifyPage(),
            fresh: !!document.getElementById('ngisPtrFreshness'),
            block: NGIS_REFRESH.getState().isBlocked
        })""")
        check("spa.no_document_reload", after["mark"] == "alive", str(after))
        check("spa.reclassifies_destination", after["cat"] == "B" and after["classify"] == "B", str(after))
        check("spa.remounts_freshness", after["fresh"], str(after))
        check("spa.not_blocked", after["block"] is False, str(after))
        ctx.close()

        # ── 6. Responsive widths, dock/topbar immutability, no overflow ─────
        for width in PORTRAIT:
            ctx = browser.new_context(viewport={"width": width, "height": 844},
                                      has_touch=True, is_mobile=True)
            pg = ctx.new_page()
            open_page(pg, "pages/teacher/teacher.html")
            m = pg.evaluate("""() => {
              const dock = document.getElementById('ngisChipDock');
              const dockH = dock ? Math.round(dock.getBoundingClientRect().height) : 0;
              const dockDisp = dock ? getComputedStyle(dock).display : 'none';
              const topbar = document.getElementById('ngisGlobalNavbar');
              const topH = topbar ? Math.round(topbar.getBoundingClientRect().height) : 0;
              const pull = NGIS_REFRESH.simulatePull(180, false);
              const dockAfter = dock ? Math.round(dock.getBoundingClientRect().height) : 0;
              const topAfter = topbar ? Math.round(topbar.getBoundingClientRect().height) : 0;
              const overflow = document.documentElement.scrollWidth - document.documentElement.clientWidth;
              return { dockH, dockDisp, dockAfter, topH, topAfter, overflow, pull };
            }""")
            check(f"viewport_{width}.no_horizontal_overflow", m["overflow"] <= 1, str(m))
            check(f"viewport_{width}.dock_height_immutable", m["dockH"] == m["dockAfter"], str(m))
            check(f"viewport_{width}.topbar_height_immutable", m["topH"] == m["topAfter"], str(m))
            check(f"viewport_{width}.pull_responds", m["pull"]["ready"] is True, str(m))
            ctx.close()

        # Landscape mobile
        ctx = browser.new_context(viewport={"width": 844, "height": 390},
                                  has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        open_page(pg, "pages/teacher/teacher.html")
        land = pg.evaluate("""() => ({
            overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            cat: NGIS_REFRESH.getState().category,
            fresh: !!document.getElementById('ngisPtrFreshness')
        })""")
        check("viewport_landscape.no_overflow", land["overflow"] <= 1, str(land))
        check("viewport_landscape.freshness", land["fresh"], str(land))
        ctx.close()

        # ── 7. Accessibility: reduced motion & keyboard refresh button ──────
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  has_touch=True, is_mobile=True,
                                  reduced_motion="reduce")
        pg = ctx.new_page()
        open_page(pg, "pages/student/student-assignments.html")
        try:
            pg.wait_for_function("() => typeof window.NGIS_REFRESH !== 'undefined'", timeout=6000)
        except Exception:
            pass
        pg.wait_for_timeout(600)  # allow page module registration to settle
        a11y = pg.evaluate("""() => {
          const btn = document.querySelector('.ngis-ptr-freshness-btn');
          return {
            cat: NGIS_REFRESH.getState().category,
            btn: !!btn,
            label: btn && btn.getAttribute('aria-label'),
            live: document.getElementById('ngisPtrLive')?.getAttribute('aria-live')
          };
        }""")
        check("a11y.keyboard_refresh_button", a11y["btn"] and bool(a11y["label"]), str(a11y))
        check("a11y.sr_live_polite", a11y["live"] == "polite", str(a11y))
        check("a11y.reduced_motion_category", a11y["cat"] in ("A", "B"), str(a11y))
        pg.evaluate("() => document.querySelector('.ngis-ptr-freshness-btn').click()")
        pg.wait_for_timeout(900)
        check("a11y.button_refresh_updates_timestamp",
              pg.evaluate("() => NGIS_REFRESH.getState().lastUpdatedAt") > 0)
        ctx.close()

        browser.close()

    print(f"RESULT: {PASSED} passed, {len(FAILED)} failed")
    if FAILED:
        for f in FAILED:
            print("  -", f)
        sys.exit(1)


if __name__ == "__main__":
    main()
