import json, time
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
OUT = "scratch/principal-z4"
USER = {"id":"PRN-2024-001","firstName":"Dr. Ly","lastName":"Bunheng","email":"principal@ngis.edu.kh","role":"principal","portal":"principal","title":"Campus Principal"}

failures = []
def check(name, cond, detail=""):
    if cond: print("  OK ", name, detail if detail and not cond else "")
    else:
        failures.append(f"{name}: {detail}")
        print("  FAIL", name, detail)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
    ctx.add_init_script("localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:200]))
    pg.on("console", lambda m: errs.append("console: " + m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)

    for kind, rel, title in [
        ("student", "pages/principal/principal-student-profiles.html", "Student Profiles"),
        ("teacher", "pages/principal/principal-teacher-profiles.html", "Teacher Profiles"),
    ]:
        print("=====", title, "=====")
        resp = pg.goto(BASE + "/" + rel, wait_until="domcontentloaded")
        pg.wait_for_selector(".pe-table tbody tr[data-id]", timeout=15000)
        pg.wait_for_timeout(1200)
        for name, w in [("desktop", 1440), ("tablet", 768), ("mobile", 390), ("small", 320)]:
            pg.set_viewport_size({"width": w, "height": 1000})
            pg.wait_for_timeout(450)
            m = pg.evaluate("""() => {
              const q = s => document.querySelector(s);
              const cs = e => e ? getComputedStyle(e) : null;
              const r = e => e ? e.getBoundingClientRect().toJSON() : null;
              return {
                ov: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                h1: q('.pe-h1') ? {t: q('.pe-h1').textContent, f: cs(q('.pe-h1')).fontFamily.split(',')[0], s: cs(q('.pe-h1')).fontSize, w: cs(q('.pe-h1')).fontWeight} : null,
                rows: document.querySelectorAll('#dirBody tr[data-id]').length,
                cards: [...document.querySelectorAll('#dirCards .pe-rec')].filter(e => e.offsetParent !== null).length,
                tblVisible: q('.pe-tbl-wrap') ? q('.pe-tbl-wrap').offsetParent !== null : false,
                bentoVis: q('.pe-bento') ? q('.pe-bento').offsetParent !== null : false,
                mobSumVis: q('.pe-mob-summary') ? q('.pe-mob-summary').offsetParent !== null : false,
                pills: document.querySelectorAll('#deptPills .pe-pill-btn').length,
                pillBg: q('.pe-pill-btn.is-active') ? cs(q('.pe-pill-btn.is-active')).backgroundColor : null,
                info: q('#pagerInfo') ? q('#pagerInfo').innerText : null,
                pagerBtns: [...document.querySelectorAll('#pagerControls .pe-pg-btn')].map(b => b.textContent.trim()),
                fresh: q('#ngisPtrFreshness') ? q('#ngisPtrFreshness').innerText.trim() : null,
                canvasW: q('.pe-canvas') ? Math.round(r(q('.pe-canvas')).width) : null,
                tbH: q('.pe-toolbar') ? Math.round(r(q('.pe-toolbar')).height) : null,
                thTt: q('.pe-table thead th') ? cs(q('.pe-table thead th')).textTransform : null,
                thFs: q('.pe-table thead th') ? cs(q('.pe-table thead th')).fontSize : null,
                thBg: q('.pe-table thead tr') ? cs(q('.pe-table thead tr')).backgroundColor : null
              };
            }""")
            print(f"  [{name} {w}]", json.dumps(m))
            check(f"{kind}.{name}.no_overflow", m["ov"] <= 1, str(m["ov"]))
            check(f"{kind}.{name}.h1", m["h1"] and m["h1"]["t"] == title and m["h1"]["f"].replace('"','') == "Red Hat Text", str(m["h1"]))
            if w == 1440:
                check(f"{kind}.desktop.toolbar_one_row", m["tbH"] <= 64 and m["thTt"] == "uppercase" and m["thFs"] == "11px", json.dumps(m))
            if w >= 768:
                check(f"{kind}.{name}.table_mode", m["tblVisible"] and m["rows"] == 10, str(m["rows"]))
            else:
                ph = pg.eval_on_selector("#deptPills", "e => e.getBoundingClientRect().height")
                check(f"{kind}.{name}.pills_visible", ph >= 26, str(ph))
                check(f"{kind}.{name}.card_mode", not m["tblVisible"] and m["cards"] == 10 and m["mobSumVis"] and not m["bentoVis"], json.dumps(m))
            pg.screenshot(path=f"{OUT}/pe-{kind}-{name}.png", full_page=True)
        # restore desktop
        pg.set_viewport_size({"width": 1440, "height": 1000})
        pg.wait_for_timeout(300)
        # search filter
        first_name = pg.eval_on_selector("#dirBody tr[data-id] .pe-name-btn", "e => e.textContent.trim()")
        pg.fill("#dirSearch", first_name.split()[0])
        pg.wait_for_timeout(350)
        n_after = pg.eval_on_selector_all("#dirBody tr[data-id]", "els => els.length")
        check(f"{kind}.search_filters", 0 < n_after <= 10, str(n_after))
        # clear
        pg.click("#clearSearch")
        pg.wait_for_timeout(300)
        # pill filter
        pg.click('#deptPills .pe-pill-btn:not([data-pill="ALL"])')
        pg.wait_for_timeout(350)
        act_pill = pg.eval_on_selector('#deptPills .pe-pill-btn.is-active', "e => e.getAttribute('data-pill')")
        check(f"{kind}.pill_filter", act_pill != "ALL", str(act_pill))
        pg.click('#deptPills .pe-pill-btn[data-pill="ALL"]')
        pg.wait_for_timeout(250)
        # rows per page 5
        pg.select_option("#rowsPerPage", "5")
        pg.wait_for_timeout(300)
        check(f"{kind}.per_page_5", pg.eval_on_selector_all("#dirBody tr[data-id]", "els => els.length") == 5)
        # next page
        pg.click('#pagerControls .pe-pg-btn:not(.is-active):last-child')
        pg.wait_for_timeout(300)
        check(f"{kind}.pager_next", "Showing 6–10 of" in pg.inner_text("#pagerInfo") or "6–10 of" in pg.inner_text("#pagerInfo"), pg.inner_text("#pagerInfo"))
        pg.click('#pagerControls .pe-pg-btn[data-page="1"]')
        pg.wait_for_timeout(250)
        # sort
        if kind == "student":
            pg.select_option("#sortSelect", "gpa-desc")
            pg.wait_for_timeout(300)
            gpas = pg.eval_on_selector_all("#dirBody .pe-gpa-val", "els => els.map(e => parseFloat(e.textContent))")
            check("student.sort_gpa_desc", all(gpas[i] >= gpas[i+1] - 1e-6 for i in range(len(gpas)-1)), str(gpas))
            pg.select_option("#sortSelect", "name-asc")
        # quick view modal
        pg.click('#dirBody .pe-act-btn[data-act="view"]')
        pg.wait_for_selector("#profileModal:not(.hidden)", timeout=5000)
        pg.wait_for_timeout(800)
        check(f"{kind}.view_modal_open", pg.locator("#profileModalInner h2").count() >= 1)
        pg.screenshot(path=f"{OUT}/pe-{kind}-modal-view.png")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(250)
        check(f"{kind}.view_modal_esc_close", pg.eval_on_selector("#profileModal", "e => e.classList.contains('hidden')"))
        # kebab menu -> Edit
        pg.click('#dirBody .pe-act-btn[data-act="menu"]')
        pg.wait_for_timeout(200)
        check(f"{kind}.row_menu_open", pg.eval_on_selector("#peRowMenu", "e => e.classList.contains('is-open')"))
        pg.click('#peRowMenu [data-mact="edit"]')
        pg.wait_for_selector("#formModal:not(.hidden)", timeout=5000)
        check(f"{kind}.row_menu_edit_opens_form", True)
        pg.screenshot(path=f"{OUT}/pe-{kind}-modal-edit.png")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        # Add button opens create form
        pg.click("#btnAddRecord")
        pg.wait_for_selector("#formModal:not(.hidden)", timeout=5000)
        ft = pg.inner_text("#formTitle")
        check(f"{kind}.add_opens_form", "Register" in ft or "new" in ft, ft)
        # Intercept POST to avoid disk mutation, verify payload
        captured = {}
        def on_route(route):
            req = route.request
            if req.method == "POST":
                captured["body"] = req.post_data_json
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"status":"success","data":{"id":"SID-test123456","name":captured["body"].get("name")}}))
            else:
                route.continue_()
        pg.route("**/api/principal/roster/*", on_route)
        pg.fill("#fxName", "Test Person Probe")
        if kind == "teacher":
            pg.fill("#fxSubject", "Mathematics")
            pg.select_option("#fxDept", index=1)
            pg.fill("#fxEmail", "probe.teacher@ngis.edu.kh")
        pg.click("#formSaveBtn")
        pg.wait_for_timeout(900)
        check(f"{kind}.create_post_sent", captured.get("body", {}).get("name") == "Test Person Probe", str(captured))
        pg.unroute("**/api/principal/roster/*")
        pg.wait_for_timeout(600)
        # Export CSV download
        try:
            with pg.expect_download(timeout=5000) as dl:
                pg.click("#btnExport")
            d = dl.value
            check(f"{kind}.export_csv", d.suggested_filename.endswith(".csv"), d.suggested_filename)
        except Exception as e:
            check(f"{kind}.export_csv", False, str(e)[:100])

    print("ERRORS:", errs[:10])
    b.close()

print(f"TOTAL FAILURES: {len(failures)}")
for f in failures: print(" -", f)
