import base64
import json
import os
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
USER = {"id": "STU-2024-089", "firstName": "Nrinphouneta", "lastName": "Hok", "email": "student@ngis.edu.kh", "role": "student", "portal": "student"}
OUT = "scratch/profile-z4"

# 1x1 green PNG for the photo picker
PNG = os.path.join(OUT, "test-avatar.png")
with open(PNG, "wb") as fh:
    fh.write(base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    ))

results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS" if ok else "FAIL"), "-", name, ("| " + str(detail)) if detail != "" else "")

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1440, "height": 1000})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.add_init_script("localStorage.setItem('ngis_token', 'mock-jwt-token-student'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
    pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
    pg.wait_for_selector(".stp-id-card", timeout=10000)
    pg.wait_for_timeout(1000)

    # --- Edit Information flow ---
    edit = pg.query_selector('[data-action="edit-profile"]')
    check("edit button present", edit is not None)
    if edit:
        edit.click()
        pg.wait_for_timeout(900)
        info = pg.evaluate("""() => {
          const dlg = document.querySelector('.ngis-sheet-panel--account');
          return {
            open: !!dlg,
            title: dlg ? (dlg.querySelector('h2, .ngis-sheet-title, .ac-sheet-title') || {}).textContent || '' : '',
            inputs: dlg ? dlg.querySelectorAll('input, textarea, select').length : 0,
            save: dlg ? !!dlg.querySelector('[data-action="save"]') : false,
            cancel: dlg ? !!dlg.querySelector('[data-action="cancel"]') : false,
            cls: dlg ? dlg.className : ''
          };
        }""")
        print("EDIT INFO:", json.dumps(info))
        check("edit sheet opened", info["open"])
        check("edit sheet has inputs", info["inputs"] > 0, info["inputs"])
        check("edit sheet has save+cancel", info["save"] and info["cancel"])
        pg.screenshot(path=f"{OUT}/i-desktop-edit.png")
        cancel = pg.query_selector('.ngis-sheet-backdrop.is-open [data-action="cancel"]')
        if cancel:
            cancel.click()
            pg.wait_for_timeout(900)
        closed = pg.evaluate("() => !document.querySelector('.ngis-sheet-panel[data-open=\"true\"], .ngis-sheet-backdrop[data-open=\"true\"]') || document.querySelectorAll('.ngis-sheet-backdrop.is-open').length === 0")
        focus = pg.evaluate("() => document.activeElement ? document.activeElement.getAttribute('data-action') : null")
        print("AFTER CANCEL:", {"closed": closed, "focus": focus})
        check("edit sheet closed on cancel", closed)

    # --- Change Photo flow (picker -> preview -> cancel; no write) ---
    pg.wait_for_timeout(400)
    try:
        with pg.expect_file_chooser(timeout=5000) as fc_info:
            pg.click('.stp-change-photo')
        fc = fc_info.value
        check("change-photo opens file chooser", True)
        fc.set_files(PNG)
        pg.wait_for_timeout(1000)
        photo = pg.evaluate("""() => {
          const img = document.querySelector('.ac-photo-preview');
          const dlg = document.querySelector('.ngis-sheet-panel--account-photo');
          return {
            preview: !!img,
            natural: img ? img.naturalWidth : 0,
            save: dlg ? !!dlg.querySelector('[data-action="save"]') : false,
            cancel: dlg ? !!dlg.querySelector('[data-action="cancel"]') : false,
            title: dlg ? (dlg.querySelector('h2, .ngis-sheet-title, .ac-sheet-title') || {}).textContent || '' : ''
          };
        }""")
        print("PHOTO PREVIEW:", json.dumps(photo))
        check("photo preview sheet opened", photo["preview"])
        check("photo preview has save+cancel", photo["save"] and photo["cancel"])
        pg.screenshot(path=f"{OUT}/i-desktop-photo.png")
        cancel = pg.query_selector('.ngis-sheet-backdrop.is-open [data-action="cancel"]')
        if cancel:
            cancel.click()
            pg.wait_for_timeout(900)
        after = pg.evaluate("() => ({ open: document.querySelectorAll('.ngis-sheet-panel').length, inputVal: (document.getElementById('acPhotoInput') || {}).value || '', btn: !!document.querySelector('.stp-change-photo') })")
        print("AFTER PHOTO CANCEL:", after)
        check("photo sheet closed on cancel", after["open"] == 0)
    except Exception as exc:
        check("change-photo opens file chooser", False, str(exc)[:120])

    # --- Activity refresh flow ---
    pg.click("#acTab-activity")
    pg.wait_for_timeout(1000)
    refresh = pg.query_selector('.stp-act-refresh')
    check("activity refresh button present", refresh is not None)
    if refresh:
        busy = pg.evaluate("""() => {
          const b = document.querySelector('.stp-act-refresh');
          b.click();
          const n = document.querySelector('.stp-act-refresh');
          return n ? { disabled: n.disabled, text: n.innerText.trim(), hasSpinner: !!n.querySelector('.stp-spinner'), busy: n.getAttribute('aria-busy') } : null;
        }""")
        print("REFRESH BUSY:", busy)
        check("refresh shows busy state", busy is not None and busy["disabled"] and busy["hasSpinner"] and "Refreshing" in busy["text"] and busy["busy"] == "true", busy)
        vis = pg.evaluate("() => [...document.querySelectorAll('.stp-act-refresh > *')].map(e => getComputedStyle(e).visibility)")
        check("busy spinner + label visible", vis and all(v == "visible" for v in vis), vis)
        pg.wait_for_timeout(1800)
        items = pg.evaluate("() => ({ items: document.querySelectorAll('.stp-activity-item').length, btn: document.querySelector('.stp-act-refresh') ? document.querySelector('.stp-act-refresh').innerText.trim() : null, disabled: document.querySelector('.stp-act-refresh') ? document.querySelector('.stp-act-refresh').disabled : null })")
        print("AFTER REFRESH:", items)
        check("activity reloaded", items["items"] > 0 and items["disabled"] is False)

    # --- Mobile check: tabs + edit flow at 390 ---
    pg.set_viewport_size({"width": 390, "height": 1000})
    pg.wait_for_timeout(500)
    pg.click("#acTab-personal")
    pg.wait_for_timeout(900)
    m = pg.evaluate("""() => {
      const b = document.querySelector('.stp-edit-btn');
      const t = document.querySelectorAll('.stp-tab');
      return {
        edit: b ? { w: Math.round(b.getBoundingClientRect().width), h: Math.round(b.getBoundingClientRect().height), fs: getComputedStyle(b).fontSize } : null,
        tabLabels: [...t].map(x => x.innerText.trim()),
        overflow: document.documentElement.scrollWidth - innerWidth
      };
    }""")
    print("MOBILE:", m)
    check("mobile no horizontal overflow", m["overflow"] <= 0, m["overflow"])
    pg.screenshot(path=f"{OUT}/i-mobile-personal.png", full_page=True)

    check("no console/page errors", len(errs) == 0, errs[:3])
    ctx.close()
    b.close()

failed = [r for r in results if not r[1]]
print("\nRESULT: %d passed, %d failed" % (len(results) - len(failed), len(failed)))
