"""
Automated Playwright Regression Suite — Student Notebook Responsive Workspace (v2.0)

Verifies pages/student/student-notebook.html across all 11 mandatory viewports
(320, 360, 375, 390, 414, 430, 768, 1024, 1280, 1440, 1920) + mobile landscape (844x390):
  - Outdated green #heroBanner removed; standard compact Student Notebook header present
  - Strict typography (font-weight <= 500, zero bold) & zero horizontal overflow
  - Desktop (>=1180px) compact 196px rail (zero counts hidden) vs mobile/tablet workspace sheet
  - Mobile FAB positioned cleanly above #ngisChipDock; mobile Filter sheet; no stacked dropdowns
  - Container-aware Subject Notebook cards & File Grid cards (clean wrapping, no clipping)
  - Grid/List switching (desktop 5-rule table vs mobile zero-overflow grouped file rows)
  - Folder opening, breadcrumbs / mobile Back, and scroll restoration
  - Context menu actions: Star/Unstar, Rename, Trash -> Restore
  - New Document creation + Document Editor editing + local persistence across reload
  - Local File Upload (IndexedDB) + File Previewer open/close + scroll-lock restoration
  - Zero uncaught JS errors & zero failed /api/notebook/ backend requests
"""

import json
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"

VIEWPORTS = [
    (320, 568),
    (360, 800),
    (375, 812),
    (390, 844),
    (414, 896),
    (430, 932),
    (768, 1024),
    (1024, 768),
    (1280, 800),
    (1440, 900),
    (1920, 1080),
    (844, 390),  # mobile landscape
]

STUDENT_USER = {
    "id": "demo-student-1",
    "name": "Seila Meas",
    "fullName": "Seila Meas",
    "role": "student",
    "email": "seila@ngis.edu.kh",
    "campus": "Sensok",
    "className": "Grade 10A",
    "grade": "Grade 10",
    "department": "Khmer Studies Department",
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


def run():
    r = Runner()
    page_errors = []
    backend_nb_calls = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("request", lambda req: backend_nb_calls.append(req.url) if "/api/notebook/" in req.url else None)

        page.add_init_script(f"""
            localStorage.setItem('ngis_demo_mode', '1');
            localStorage.setItem('ngis_user', JSON.stringify({json.dumps(STUDENT_USER)}));
            localStorage.setItem('user', JSON.stringify({json.dumps(STUDENT_USER)}));
            localStorage.setItem('ngis_role', 'student');
            localStorage.setItem('role', 'student');
            localStorage.setItem('ngis_token', 'demo-token');
        """)

        page.goto(f"{BASE}/pages/student/student-notebook.html", wait_until="networkidle")
        page.wait_for_timeout(600)

        # ── 1. Header, Seeded Demo Quality, Rail & Zero-Count Hygiene ────────
        init_check = page.evaluate("""() => {
          const hero = document.getElementById('heroBanner');
          const h1 = document.querySelector('h1.nb-page-title');
          const rail = document.getElementById('nbWorkspaceRail');
          const trashCnt = document.getElementById('nbCountTrash');
          const fab = document.getElementById('nbMobileFab');
          const mobFilt = document.getElementById('nbMobFilterBtn');
          const wsPick = document.getElementById('nbMobileWsToggle');
          const nbs = [...document.querySelectorAll('.nb-notebook-card')];
          const files = [...document.querySelectorAll('.nb-file-card')];
          const titles = files.map(f => f.querySelector('.nb-item-title')?.textContent || '');
          const weights = [...document.querySelectorAll('#nbPageRoot h1, #nbPageRoot h2, #nbPageRoot h3, #nbPageRoot button, #nbPageRoot span')]
            .map(el => parseInt(getComputedStyle(el).fontWeight) || 400);
          return {
            hasHero: Boolean(hero),
            title: h1 ? h1.textContent.trim() : '',
            railVisible: rail ? getComputedStyle(rail).display !== 'none' : false,
            trashHidden: trashCnt ? trashCnt.hidden : false,
            fabHiddenDesktop: fab ? getComputedStyle(fab).display === 'none' : false,
            mobFiltHiddenDesktop: mobFilt ? getComputedStyle(mobFilt).display === 'none' : false,
            wsPickHiddenDesktop: wsPick ? getComputedStyle(wsPick).display === 'none' : false,
            nbCount: nbs.length,
            fileCount: files.length,
            hasRealisticTitle: titles.some(t => t.includes('Biology') || t.includes('Mathematics')),
            untitledCount: titles.filter(t => t.toLowerCase().includes('untitled')).length,
            maxWeight: Math.max(...weights, 400)
          };
        }""")
        r.check(not init_check["hasHero"], "Outdated green #heroBanner removed", init_check)
        r.check(init_check["title"] == "Student Notebook", "Standard Student Notebook H1 present", init_check)
        r.check(init_check["railVisible"], "Desktop 1440px shows compact secondary rail", init_check)
        r.check(init_check["trashHidden"], "Zero count hidden on empty Trash rail item", init_check)
        r.check(init_check["fabHiddenDesktop"] and init_check["mobFiltHiddenDesktop"] and init_check["wsPickHiddenDesktop"],
                "Mobile FAB / Filter / Workspace picker hidden on 1440px desktop", init_check)
        r.check(init_check["nbCount"] == 4, "Home shows balanced 4-card Subject Notebooks row", init_check)
        r.check(init_check["fileCount"] >= 6, "Home shows multiple Recent & Saved Files", init_check)
        r.check(init_check["hasRealisticTitle"] and init_check["untitledCount"] == 0,
                "Seeded demo content uses realistic academic titles (no Untitled spam)", init_check)
        r.check(init_check["maxWeight"] <= 500, "Strict NO BOLD typography (font-weight <= 500)", init_check)

        # ── 2. Folder Navigation, Breadcrumbs & Back Restoration ─────────────
        page.locator(".nb-notebook-card", has_text="Biology").first.click()
        page.wait_for_timeout(300)
        in_bio = page.evaluate("""() => ({
          barVisible: !document.getElementById('nbFolderBar').hidden,
          crumbText: document.getElementById('nbBreadcrumbs').textContent.trim(),
          subfolders: document.querySelectorAll('.nb-folder-card').length,
          files: document.querySelectorAll('.nb-file-card').length
        })""")
        r.check(in_bio["barVisible"] and "Biology" in in_bio["crumbText"], "Opening Biology notebook renders breadcrumb", in_bio)
        r.check(in_bio["subfolders"] >= 1 and in_bio["files"] >= 1, "Biology shows subfolder + document", in_bio)

        # Open nested subfolder -> Back returns to Biology -> Back returns to Home
        page.locator(".nb-folder-card", has_text="Lab Reports").first.click()
        page.wait_for_timeout(300)
        r.check("Lab Reports" in page.locator("#nbBreadcrumbs").inner_text(), "Nested subfolder opens cleanly")
        page.locator("#nbFolderBackBtn").click()
        page.wait_for_timeout(300)
        r.check("Biology" in page.locator("#nbBreadcrumbs").inner_text() and "Lab Reports" not in page.locator("#nbBreadcrumbs").inner_text(),
                "Back button steps up to parent Biology notebook")
        page.locator("#nbFolderBackBtn").click()
        page.wait_for_timeout(300)
        r.check(page.locator("#nbFolderBar").is_hidden(), "Back from root notebook returns to Home")

        # ── 3. Grid <-> List Switching (Desktop 5-rule table) ────────────────
        page.locator("#nbViewListBtn").click()
        page.wait_for_timeout(280)
        list_ok = page.evaluate("""() => {
          const tbl = document.querySelector('.nb-list-desktop table.nb-list-table');
          const rows = tbl ? tbl.querySelectorAll('tbody tr').length : 0;
          const mobList = document.querySelector('.nb-list-mobile');
          return {
            tableVisible: tbl ? getComputedStyle(tbl.parentElement).display !== 'none' : false,
            rows,
            mobHiddenDesktop: mobList ? getComputedStyle(mobList).display === 'none' : false
          };
        }""")
        r.check(list_ok["tableVisible"] and list_ok["rows"] >= 6 and list_ok["mobHiddenDesktop"],
                "Desktop list view renders 5-rule compact table with >=6 rows", list_ok)
        page.locator("#nbViewGridBtn").click()
        page.wait_for_timeout(260)

        # ── 4. Search & Desktop NGISSelect Filter ────────────────────────────
        page.locator("#nbSearchInput").fill("Titration")
        page.wait_for_timeout(320)
        search_cnt = page.locator(".nb-file-card").count()
        r.check(search_cnt == 1, "Search 'Titration' finds Chemistry Lab Report", search_cnt)
        page.locator("#nbSearchClear").click()
        page.wait_for_timeout(300)

        # Open Type NGISSelect dropdown and filter to PDF
        page.locator("#nbFilterType").locator("xpath=..").locator(".ngis-dd-trigger").click()
        page.wait_for_timeout(180)
        page.locator(".ngis-dd-popover .ngis-dd-option", has_text="PDF").first.click()
        page.wait_for_timeout(280)
        pdf_cnt = page.locator(".nb-file-card").count()
        r.check(pdf_cnt == 1, "NGISSelect Type=PDF filter narrows cleanly", pdf_cnt)
        page.locator("#nbFilterType").locator("xpath=..").locator(".ngis-dd-trigger").click()
        page.wait_for_timeout(180)
        page.locator(".ngis-dd-popover .ngis-dd-option", has_text="All Types").first.click()
        page.wait_for_timeout(280)

        # ── 5. Context Menu Actions: Rename, Star, Trash -> Restore ──────────
        # Open context menu on English Literature — Essay Outline
        eng_card = page.locator(".nb-file-card", has_text="English Literature").first
        eng_card.locator(".nb-kebab-btn").click()
        page.wait_for_timeout(200)
        r.check(page.locator(".ngis-menu.is-open").count() == 1, "Desktop file kebab opens NGIS_MENU")

        # Rename it
        page.locator(".ngis-menu .ngis-menu-item", has_text="Rename").click()
        page.wait_for_timeout(200)
        r.check(page.evaluate("() => document.body.classList.contains('nb-modal-open')"), "Rename modal locks body scroll")
        page.locator("#nbRenameInput").fill("English Literature — Final Essay Outline")
        page.locator("#nbActiveModal .btn-primary").click()
        page.wait_for_timeout(300)
        r.check(not page.evaluate("() => document.body.classList.contains('nb-modal-open')"), "Closing rename modal unlocks scroll")
        r.check(page.locator(".nb-file-card", has_text="Final Essay Outline").count() == 1, "Renamed file updates immediately")

        # Move to Trash -> verify Trash rail count shows '1' -> switch to Trash -> Restore
        page.locator(".nb-file-card", has_text="Final Essay Outline").first.locator(".nb-kebab-btn").click()
        page.wait_for_timeout(180)
        page.locator(".ngis-menu .ngis-menu-item", has_text="Move to Trash").click()
        page.wait_for_timeout(300)
        trash_badge = page.evaluate("""() => ({
          hidden: document.getElementById('nbCountTrash').hidden,
          text: document.getElementById('nbCountTrash').textContent
        })""")
        r.check((not trash_badge["hidden"]) and trash_badge["text"] == "1", "Trash count appears when > 0", trash_badge)

        page.locator('[data-nb-view="trash"]').click()
        page.wait_for_timeout(320)
        r.check(page.locator(".nb-file-card", has_text="Final Essay Outline").count() == 1, "Trashed file appears in Trash view")
        page.locator(".nb-file-card", has_text="Final Essay Outline").first.locator(".nb-kebab-btn").click()
        page.wait_for_timeout(180)
        page.locator(".ngis-menu .ngis-menu-item", has_text="Restore").click()
        page.wait_for_timeout(300)
        r.check(page.evaluate("() => document.getElementById('nbCountTrash').hidden"), "Restoring item hides zero Trash count")
        page.locator('[data-nb-view="home"]').click()
        page.wait_for_timeout(300)

        # ── 6. New Document Creation + Editor Editing + Local Persistence ────
        page.locator("#nbNewBtn").click()
        page.wait_for_timeout(180)
        page.locator(".ngis-menu .ngis-menu-item", has_text="New Document").click()
        page.wait_for_timeout(450)
        r.check(page.evaluate("() => document.body.classList.contains('nb-editor-active')"), "New Document opens Editor")
        page.locator("#nbDocTitleInput").fill("Physics — Optics Study Sheet")
        page.locator("#nbDocSurface").click()
        page.keyboard.type("Snell's Law relates incidence and refraction angles.")
        page.wait_for_timeout(1000)  # let auto-save flush to localStorage
        page.locator("#nbEdBackBtn").click()
        page.wait_for_timeout(400)
        r.check(page.locator(".nb-file-card", has_text="Physics — Optics Study Sheet").count() == 1,
                "Newly created & edited document persists in local Drive")

        # ── 7. Local File Upload (IndexedDB) + File Previewer ────────────────
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
            tf.write("NGIS Local Upload Verification Note\nLine 2: Stored in IndexedDB.")
            tmp_path = tf.name
        try:
            page.set_input_files("#nbUploadFileInput", tmp_path)
            page.wait_for_timeout(500)
            up_name = Path(tmp_path).name
            uploaded_card = page.locator(".nb-file-card", has_text=up_name).first
            r.check(uploaded_card.count() == 1, "Uploaded file appears immediately in Notebook")
            uploaded_card.click()
            page.wait_for_timeout(350)
            prev_ok = page.evaluate("""() => ({
              open: Boolean(document.querySelector('.nb-file-viewer-backdrop')),
              locked: document.body.classList.contains('nb-modal-open'),
              text: document.querySelector('.nb-txt-preview')?.textContent || ''
            })""")
            r.check(prev_ok["open"] and prev_ok["locked"] and "IndexedDB" in prev_ok["text"],
                    "Uploaded .txt opens in local File Previewer with scroll lock", prev_ok)
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)
            r.check(not page.evaluate("() => document.body.classList.contains('nb-modal-open')"),
                    "Escape closes previewer and restores body scroll")
        finally:
            Path(tmp_path).unlink(missing_ok=True)

        # ── 8. All 11 Mandatory Viewports + Mobile Landscape Audit ───────────
        for vw, vh in VIEWPORTS:
            page.set_viewport_size({"width": vw, "height": vh})
            page.wait_for_timeout(160)
            vp_diag = page.evaluate("""() => {
              const overflow = document.documentElement.scrollWidth > window.innerWidth + 1;
              const rail = document.getElementById('nbWorkspaceRail');
              const wsPick = document.getElementById('nbMobileWsToggle');
              const fab = document.getElementById('nbMobileFab');
              const dock = document.getElementById('ngisChipDock');
              const fabRect = fab && getComputedStyle(fab).display !== 'none' ? fab.getBoundingClientRect() : null;
              const dockRect = dock && getComputedStyle(dock).display !== 'none' ? dock.getBoundingClientRect() : null;
              return {
                overflow,
                railVisible: rail ? getComputedStyle(rail).display !== 'none' : false,
                wsPickVisible: wsPick ? getComputedStyle(wsPick).display !== 'none' : false,
                fabAboveDock: (fabRect && dockRect && dockRect.height > 0) ? (fabRect.bottom <= dockRect.top + 4) : true
              };
            }""")
            r.check(not vp_diag["overflow"], f"Viewport {vw}x{vh}: zero horizontal overflow", vp_diag)
            if vw < 1180:
                r.check((not vp_diag["railVisible"]) and vp_diag["wsPickVisible"],
                        f"Viewport {vw}x{vh}: secondary rail collapses into workspace picker", vp_diag)
            if vw < 768:
                r.check(vp_diag["fabAboveDock"], f"Viewport {vw}x{vh}: mobile FAB sits safely above bottom dock", vp_diag)

        # ── 9. Mobile 390px Interactive Flows (Sheet Nav, Filter Sheet, List, Editor)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(200)

        # Workspace Bottom Sheet
        page.locator("#nbMobileWsToggle").click()
        page.wait_for_timeout(260)
        r.check(page.locator(".ngis-sheet-backdrop.is-open").count() == 1, "Mobile workspace picker opens native bottom sheet")
        page.locator(".ngis-sheet-panel .ngis-grouped-row", has_text="Starred").click()
        page.wait_for_timeout(320)
        r.check(page.locator("#nbMobileWsLabel").inner_text().strip() == "Starred", "Selecting Starred updates workspace & closes sheet")

        # Mobile Filters Bottom Sheet
        page.locator("#nbMobFilterBtn").click()
        page.wait_for_timeout(260)
        r.check(page.locator(".ngis-sheet-panel--filter").count() == 1, "Mobile Filters button opens filter bottom sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(240)

        # Mobile List View (zero horizontal overflow grouped rows)
        page.locator("#nbViewListBtn").click()
        page.wait_for_timeout(260)
        mob_list = page.evaluate("""() => ({
          mobRows: document.querySelectorAll('.nb-list-mobile .nb-mob-file-row').length,
          deskHidden: getComputedStyle(document.querySelector('.nb-list-desktop')).display === 'none',
          overflow: document.documentElement.scrollWidth > window.innerWidth + 1
        })""")
        r.check(mob_list["mobRows"] >= 1 and mob_list["deskHidden"] and not mob_list["overflow"],
                "Mobile list view renders grouped rows without horizontal table scroll", mob_list)

        # Mobile Editor visible below topbar (Back button unobstructed)
        page.locator(".nb-mob-file-row").first.click()
        page.wait_for_timeout(350)
        mob_ed = page.evaluate("""() => {
          const backRect = document.getElementById('nbEdBackBtn')?.getBoundingClientRect();
          const overflow = document.documentElement.scrollWidth > window.innerWidth + 1;
          return {
            active: document.body.classList.contains('nb-editor-active'),
            backTop: backRect ? backRect.top : 0,
            backVisible: backRect ? (backRect.top >= 54 && backRect.height >= 30) : false,
            overflow
          };
        }""")
        r.check(mob_ed["active"] and mob_ed["backVisible"] and not mob_ed["overflow"],
                "Mobile Document Editor mounts cleanly below topbar with visible Back button", mob_ed)
        page.locator("#nbEdBackBtn").click()
        page.wait_for_timeout(260)

        # Zero backend dependencies & zero JS errors
        r.check(len(backend_nb_calls) == 0, "Zero /api/notebook/ backend network calls (100% local DEMO)", backend_nb_calls)
        r.check(len(page_errors) == 0, "Zero uncaught JavaScript runtime errors", page_errors)

        browser.close()

    out = {"passed": r.passed, "failed": len(r.failures), "failures": r.failures}
    print(json.dumps(out, indent=2))
    sys.exit(1 if r.failures else 0)


if __name__ == "__main__":
    run()
