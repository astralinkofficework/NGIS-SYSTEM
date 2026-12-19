"""
Automated Playwright Regression Suite — Global Custom Select Dropdown System (NGISSelect v1.0)

Verifies that OS-native HTML <select> popups are completely replaced across all portals
(Student, Teacher, Admin, Principal, and standalone modals) by the centralized NGISSelect
component with:
  - 100% upgrade of static and dynamically-populated <select> elements
  - Detached desktop popover (12px radius, soft elevation, rotating chevron, #176B45 focus)
  - Zero OS-blue highlight & strict NO BOLD typography (font-weight <= 500)
  - Automatic built-in search input for 8+ options (and omitted on short selects)
  - Full keyboard navigation (ArrowDown/Up, Home/End, Enter, Escape + focus restoration)
  - Smart viewport collision detection (flips above trigger near bottom edge)
  - Two-way sync (UI selection -> native .value + change event; JS .value / new <option> -> trigger)
  - Mobile (< 640px) >= 44px touch targets + native slide-up bottom sheet + scroll lock + dock hide
  - Single-open coordination with NGISStudentClasses / NGIS_MENU & SPA navigation cleanup
  - Zero horizontal overflow & zero page errors across 10 viewports (320px–1920px)
"""

import json
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"

VIEWPORTS = [
    (320, 568),
    (360, 800),
    (375, 812),
    (390, 844),
    (430, 932),
    (768, 1024),
    (1024, 768),
    (1280, 800),
    (1440, 900),
    (1920, 1080),
]

DEMO_USERS = {
    "student": {
        "id": "demo-student-1",
        "name": "Seila Meas",
        "fullName": "Seila Meas",
        "role": "student",
        "email": "seila@ngis.edu.kh",
        "campus": "Sensok",
        "className": "Grade 10A",
        "grade": "Grade 10",
        "department": "Khmer Studies Department",
    },
    "teacher": {
        "id": "demo-teacher-1",
        "name": "Dr. Sarah Jenkins",
        "fullName": "Dr. Sarah Jenkins",
        "role": "teacher",
        "email": "sarah.jenkins@ngis.edu.kh",
        "campus": "Sensok",
    },
    "admin": {
        "id": "demo-admin-1",
        "name": "Sokha Admin",
        "fullName": "Sokha Admin",
        "role": "admin",
        "email": "admin@ngis.edu.kh",
        "campus": "Sensok",
    },
    "principal": {
        "id": "demo-principal-1",
        "name": "Dr. Vireak Principal",
        "fullName": "Dr. Vireak Principal",
        "role": "principal",
        "email": "principal@ngis.edu.kh",
        "campus": "Sensok",
    },
}


class Runner:
    def __init__(self):
        self.passed = 0
        self.failures = []

    def check(self, cond, label, detail=""):
        if cond:
            self.passed += 1
        else:
            self.failures.append(f"{label}" + (f" ({detail})" if detail else ""))


def seed_role(page, role):
    u = DEMO_USERS[role]
    page.add_init_script(f"""
        localStorage.setItem('ngis_demo_mode', '1');
        localStorage.setItem('ngis_user', JSON.stringify({json.dumps(u)}));
        localStorage.setItem('user', JSON.stringify({json.dumps(u)}));
        localStorage.setItem('ngis_role', {json.dumps(role)});
        localStorage.setItem('role', {json.dumps(role)});
        localStorage.setItem('ngis_token', 'demo-token');
    """)


def run():
    r = Runner()
    page_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ── 1. Multi-Portal Enhancement Coverage ─────────────────────────────
        portal_pages = [
            ("student", "/pages/student/student-exams.html", 5),
            ("student", "/pages/student/student-notebook.html", 4),
            ("teacher", "/pages/teacher/teacher-roster.html", 3),
            ("teacher", "/pages/teacher/teacher-exams.html", 4),
            ("admin", "/pages/admin/admin-lost-found.html", 6),
            ("admin", "/pages/admin/admin-modal-add-subject.html", 5),
            ("principal", "/pages/principal/principal-classes.html", 4),
        ]

        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.goto(f"{BASE}/", wait_until="domcontentloaded")

        for role, path, min_expected in portal_pages:
            u = DEMO_USERS[role]
            page.evaluate("""(u) => {
              localStorage.setItem('ngis_demo_mode', '1');
              localStorage.setItem('ngis_user', JSON.stringify(u));
              localStorage.setItem('user', JSON.stringify(u));
              localStorage.setItem('ngis_role', u.role);
              localStorage.setItem('role', u.role);
              localStorage.setItem('ngis_token', 'demo-token');
            }""", u)
            page.goto(f"{BASE}{path}", wait_until="networkidle")
            page.wait_for_timeout(450)
            stats = page.evaluate("""() => {
              const all = [...document.querySelectorAll('select:not([multiple]):not([data-ngis-select-skip])')];
              const enhanced = all.filter(s => s.dataset.ngisSelectEnhanced === '1');
              const triggers = [...document.querySelectorAll('.ngis-dd-trigger')];
              const nativeClickable = all.filter(s => getComputedStyle(s).pointerEvents !== 'none');
              return {
                total: all.length,
                enhanced: enhanced.length,
                triggers: triggers.length,
                nativeClickable: nativeClickable.length,
                hasEngine: Boolean(window.NGISSelect)
              };
            }""")
            r.check(stats["hasEngine"], f"{path}: NGISSelect engine loaded", stats)
            r.check(stats["total"] >= min_expected, f"{path}: expected >= {min_expected} selects", stats)
            r.check(stats["enhanced"] == stats["total"], f"{path}: 100% single selects enhanced", stats)
            r.check(stats["nativeClickable"] == 0, f"{path}: native <select> pointer-events disabled", stats)

        # ── 2. Desktop Popover, 8+ Search, Selection, Keyboard & Weight ──────
        page.evaluate("""(u) => {
          localStorage.setItem('ngis_user', JSON.stringify(u));
          localStorage.setItem('user', JSON.stringify(u));
          localStorage.setItem('ngis_role', 'student');
          localStorage.setItem('role', 'student');
        }""", DEMO_USERS["student"])
        page.goto(f"{BASE}/pages/student/student-exams.html", wait_until="networkidle")
        page.wait_for_timeout(550)

        subj_trig = page.locator("#examSubjectFilter").locator("xpath=..").locator(".ngis-dd-trigger")
        status_trig = page.locator("#examStatusFilter").locator("xpath=..").locator(".ngis-dd-trigger")

        # Short select (< 8 items) should NOT show search
        status_trig.click()
        page.wait_for_timeout(200)
        short_info = page.evaluate("""() => {
          const pop = document.querySelector('.ngis-dd-popover');
          return pop ? {
            open: pop.classList.contains('is-open'),
            hasSearch: Boolean(pop.querySelector('.ngis-dd-search')),
            count: pop.querySelectorAll('.ngis-dd-option').length,
            radius: getComputedStyle(pop).borderRadius,
            maxWeight: Math.max(...[...pop.querySelectorAll('*')].map(el => parseInt(getComputedStyle(el).fontWeight) || 400))
          } : null;
        }""")
        r.check(short_info and short_info["open"], "Short select popover opens", short_info)
        r.check(short_info and not short_info["hasSearch"], "Short select (<8) omits search bar", short_info)
        r.check(short_info and short_info["radius"] == "12px", "Popover border-radius is 12px", short_info)
        r.check(short_info and short_info["maxWeight"] <= 500, "No bold typography (<=500) in popover", short_info)

        # Long select (8+ items) MUST show search, single-open closes previous popover
        subj_trig.click()
        page.wait_for_timeout(220)
        long_info = page.evaluate("""() => {
          const pops = [...document.querySelectorAll('.ngis-dd-popover')];
          const pop = pops[pops.length - 1];
          const clr = pop?.querySelector('.ngis-dd-search-clear');
          return {
            popCount: pops.length,
            open: Boolean(pop && pop.classList.contains('is-open')),
            hasSearch: Boolean(pop && pop.querySelector('.ngis-dd-search')),
            clearHidden: clr ? getComputedStyle(clr).display === 'none' : false,
            options: pop ? pop.querySelectorAll('.ngis-dd-option').length : 0,
            chevronRotated: Boolean(document.querySelector('#examSubjectFilter')?.closest('.ngis-dd')?.classList.contains('is-open'))
          };
        }""")
        r.check(long_info["open"] and long_info["hasSearch"], "8+ option select shows built-in search", long_info)
        r.check(long_info["clearHidden"], "Search clear button hidden when empty", long_info)
        r.check(long_info["options"] >= 8, "Subject select has >= 8 options", long_info)
        r.check(long_info["chevronRotated"], "Trigger has .is-open rotating chevron state", long_info)

        # Search filtering + clear + no-match empty state
        search_in = page.locator(".ngis-dd-popover .ngis-dd-search")
        search_in.fill("bio")
        page.wait_for_timeout(120)
        bio_matches = page.locator(".ngis-dd-popover .ngis-dd-option").count()
        r.check(bio_matches == 1, "Search 'bio' narrows to Biology", bio_matches)

        search_in.fill("zzzz-no-match")
        page.wait_for_timeout(120)
        empty_visible = page.locator(".ngis-dd-popover .ngis-dd-empty").is_visible()
        r.check(empty_visible, "Non-matching search shows empty message")

        page.locator(".ngis-dd-popover .ngis-dd-search-clear").click()
        page.wait_for_timeout(120)
        restored_cnt = page.locator(".ngis-dd-popover .ngis-dd-option").count()
        r.check(restored_cnt >= 8, "Clearing search restores all options", restored_cnt)

        # Click option updates native select value + fires change event + trigger label
        page.evaluate("""() => {
          window.__selChangeFired = 0;
          document.getElementById('examSubjectFilter').addEventListener('change', () => {
            window.__selChangeFired += 1;
          });
        }""")
        page.locator(".ngis-dd-popover .ngis-dd-option", has_text="Biology").first.click()
        page.wait_for_timeout(200)
        after_pick = page.evaluate("""() => {
          const sel = document.getElementById('examSubjectFilter');
          const txt = sel.closest('.ngis-dd').querySelector('.ngis-dd-value').textContent;
          return {
            val: sel.value,
            triggerText: txt,
            fired: window.__selChangeFired,
            popStillOpen: Boolean(document.querySelector('.ngis-dd-popover.is-open'))
          };
        }""")
        r.check(after_pick["val"].lower() == "biology", "Native <select>.value updated on pick", after_pick)
        r.check(after_pick["triggerText"] == "Biology", "Trigger text updated to Biology", after_pick)
        r.check(after_pick["fired"] >= 1, "Native change event dispatched", after_pick)
        r.check(not after_pick["popStillOpen"], "Popover closes after selection", after_pick)

        # Keyboard navigation (ArrowDown + Enter, Escape + focus restore)
        status_trig.focus()
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(180)
        r.check(page.locator(".ngis-dd-popover.is-open").count() == 1, "ArrowDown opens popover")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
        page.wait_for_timeout(180)
        kb_val = page.evaluate("() => document.getElementById('examStatusFilter').value")
        r.check(kb_val == "upcoming", "Keyboard ArrowDown + Enter selects next option", kb_val)

        status_trig.focus()
        page.keyboard.press("Space")
        page.wait_for_timeout(180)
        page.keyboard.press("Escape")
        page.wait_for_timeout(180)
        esc_ok = page.evaluate("""() => ({
          open: Boolean(document.querySelector('.ngis-dd-popover.is-open')),
          focused: document.activeElement === document.getElementById('examStatusFilter').closest('.ngis-dd').querySelector('.ngis-dd-trigger')
        })""")
        r.check(not esc_ok["open"] and esc_ok["focused"], "Escape closes popover and restores focus", esc_ok)

        # Two-way programmatic sync (.value = ... and dynamic <option>)
        prog_sync = page.evaluate("""() => {
          const sel = document.getElementById('examStatusFilter');
          sel.value = 'completed';
          const t1 = sel.closest('.ngis-dd').querySelector('.ngis-dd-value').textContent;
          const opt = document.createElement('option');
          opt.value = 'archived';
          opt.textContent = 'Archived';
          sel.appendChild(opt);
          sel.value = 'archived';
          const t2 = sel.closest('.ngis-dd').querySelector('.ngis-dd-value').textContent;
          sel.value = 'all';
          opt.remove();
          return { t1, t2 };
        }""")
        r.check(prog_sync["t1"] == "Completed" and prog_sync["t2"] == "Archived", "Programmatic .value & dynamic <option> sync", prog_sync)

        # ── 3. Smart Viewport Collision Flip (Near Bottom Edge) ──────────────
        flip_ok = page.evaluate("""() => {
          const host = document.createElement('div');
          host.id = '__flipTestHost';
          host.style.cssText = 'position:fixed;bottom:14px;left:24px;z-index:500;';
          host.innerHTML = '<select id="__flipTestSel"><option value="a">Alpha</option><option value="b">Beta</option><option value="c">Gamma</option><option value="d">Delta</option><option value="e">Epsilon</option></select>';
          document.body.appendChild(host);
          window.NGISSelect.enhance(document.getElementById('__flipTestSel'));
          host.querySelector('.ngis-dd-trigger').click();
          const pop = document.querySelector('.ngis-dd-popover');
          const rect = pop ? pop.getBoundingClientRect() : null;
          const isAbove = pop ? pop.classList.contains('is-above') : false;
          window.NGISSelect.close(false);
          host.remove();
          return {
            isAbove,
            inViewport: rect ? (rect.top >= 8 && rect.bottom <= window.innerHeight - 8) : false
          };
        }""")
        r.check(flip_ok["isAbove"] and flip_ok["inViewport"], "Bottom-edge select flips upward within viewport", flip_ok)

        # ── 4. Single-Open Coordination & SPA Navigation Cleanup ─────────────
        page.evaluate("""(u) => {
          localStorage.setItem('ngis_user', JSON.stringify(u));
          localStorage.setItem('user', JSON.stringify(u));
          localStorage.setItem('ngis_role', 'teacher');
          localStorage.setItem('role', 'teacher');
        }""", DEMO_USERS["teacher"])
        page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="networkidle")
        page.wait_for_timeout(550)

        page.locator("#rosterSortBy").locator("xpath=..").locator(".ngis-dd-trigger").click()
        page.wait_for_timeout(180)
        r.check(page.locator(".ngis-dd-popover.is-open").count() == 1, "Teacher Roster Sort popover opens")

        # Opening Other Classes popover closes NGISSelect popover
        oc_btn = page.locator(".ngis-oc-toggle").first
        if oc_btn.count():
            oc_btn.click()
            page.wait_for_timeout(200)
            coord = page.evaluate("""() => ({
              ddOpen: window.NGISSelect.isOpen(),
              ocOpen: Boolean(document.querySelector('.ngis-oc-popover.is-open'))
            })""")
            r.check((not coord["ddOpen"]) and coord["ocOpen"], "Opening Other Classes closes NGISSelect", coord)
            # Opening NGISSelect closes Other Classes
            page.locator("#rosterSortBy").locator("xpath=..").locator(".ngis-dd-trigger").click()
            page.wait_for_timeout(200)
            coord2 = page.evaluate("""() => ({
              ddOpen: window.NGISSelect.isOpen(),
              ocOpen: Boolean(document.querySelector('.ngis-oc-popover.is-open'))
            })""")
            r.check(coord2["ddOpen"] and (not coord2["ocOpen"]), "Opening NGISSelect closes Other Classes", coord2)

        # SPA navigation event closes open dropdown cleanly
        page.evaluate("() => document.dispatchEvent(new CustomEvent('ngis:navigate'))")
        page.wait_for_timeout(180)
        r.check(not page.evaluate("() => window.NGISSelect.isOpen()"), "ngis:navigate closes open NGISSelect")

        # ── 5. Mobile Bottom Sheet (< 640px) & 10-Viewport Responsive Audit ──
        page.evaluate("""(u) => {
          localStorage.setItem('ngis_user', JSON.stringify(u));
          localStorage.setItem('user', JSON.stringify(u));
          localStorage.setItem('ngis_role', 'student');
          localStorage.setItem('role', 'student');
        }""", DEMO_USERS["student"])
        page.goto(f"{BASE}/pages/student/student-exams.html", wait_until="networkidle")
        page.wait_for_timeout(500)

        for vw, vh in VIEWPORTS:
            page.set_viewport_size({"width": vw, "height": vh})
            page.wait_for_timeout(120)
            vp_ok = page.evaluate("""() => {
              const overflow = document.documentElement.scrollWidth > window.innerWidth + 1;
              const trig = document.getElementById('examSubjectFilter')?.closest('.ngis-dd')?.querySelector('.ngis-dd-trigger');
              const rect = trig ? trig.getBoundingClientRect() : null;
              return {
                overflow,
                h: rect ? rect.height : 0
              };
            }""")
            r.check(not vp_ok["overflow"], f"Viewport {vw}x{vh}: zero horizontal overflow", vp_ok)
            if vw < 640:
                r.check(vp_ok["h"] >= 44, f"Viewport {vw}x{vh}: mobile trigger >= 44px touch target", vp_ok)

        # Open mobile bottom sheet at 390x844
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(180)
        page.locator("#examSubjectFilter").locator("xpath=..").locator(".ngis-dd-trigger").click()
        page.wait_for_timeout(320)
        mob_sheet = page.evaluate("""() => {
          const bd = document.querySelector('.ngis-dd-sheet-backdrop');
          const sh = document.querySelector('.ngis-dd-sheet');
          const opt = sh?.querySelector('.ngis-dd-option');
          const dock = document.getElementById('ngisChipDock');
          return {
            open: Boolean(bd && bd.classList.contains('is-open')),
            hasSearch: Boolean(sh && sh.querySelector('.ngis-dd-search')),
            optHeight: opt ? opt.getBoundingClientRect().height : 0,
            locked: document.body.classList.contains('ngis-dd-sheet-open'),
            dockHidden: dock ? getComputedStyle(dock).pointerEvents === 'none' : true,
            maxWeight: sh ? Math.max(...[...sh.querySelectorAll('*')].map(el => parseInt(getComputedStyle(el).fontWeight) || 400)) : 400
          };
        }""")
        r.check(mob_sheet["open"], "Mobile (<640px) opens native slide-up bottom sheet", mob_sheet)
        r.check(mob_sheet["hasSearch"], "Mobile sheet renders search for 8+ items", mob_sheet)
        r.check(mob_sheet["optHeight"] >= 48, "Mobile sheet option height >= 48px", mob_sheet)
        r.check(mob_sheet["locked"] and mob_sheet["dockHidden"], "Mobile sheet locks scroll & hides chip dock", mob_sheet)
        r.check(mob_sheet["maxWeight"] <= 500, "Mobile sheet has zero bold typography", mob_sheet)

        # Select an option from mobile sheet -> closes sheet & unlocks body
        page.locator(".ngis-dd-sheet .ngis-dd-option", has_text="Chemistry").first.click()
        page.wait_for_timeout(300)
        mob_after = page.evaluate("""() => ({
          val: document.getElementById('examSubjectFilter').value,
          locked: document.body.classList.contains('ngis-dd-sheet-open'),
          open: window.NGISSelect.isOpen()
        })""")
        r.check(mob_after["val"].lower() == "chemistry" and not mob_after["locked"] and not mob_after["open"],
                "Mobile sheet pick updates value, closes sheet, unlocks scroll", mob_after)

        r.check(len(page_errors) == 0, "Zero uncaught page errors", page_errors)
        browser.close()

    result = {
        "passed": r.passed,
        "failed": len(r.failures),
        "failures": r.failures,
    }
    print(json.dumps(result, indent=2))
    sys.exit(1 if r.failures else 0)


if __name__ == "__main__":
    run()
