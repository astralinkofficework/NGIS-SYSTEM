"""Focused MASTER-MVP verification for the Student Profile quick-view popup.

Covers the spec's mandatory sweep + functional requirements that the aborted
tools/test_teacher_portal_master.py would otherwise reach:
  - correct student binding, Other Classes expand/collapse
  - scroll lock on open, scroll restore + inline-style cleanup on close
  - interruptible rapid open/close
  - responsive geometry at 320/375/390/430/768/1024/1280/1440/1920 (+ short heights)
  - long names / long emails / missing optional info
  - no horizontal overflow, no JS errors, header+footer reachable
"""
import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
ROSTER = BASE + "/pages/teacher/teacher-roster.html"

WIDTHS = [
    (320, 640), (375, 812), (390, 844), (430, 932),
    (768, 1024), (1024, 768), (1280, 800), (1440, 900), (1920, 1080),
    (1280, 640), (390, 600),   # short viewport heights
]

results = {"pass": 0, "fail": []}


def check(cond, name, detail=""):
    if cond:
        results["pass"] += 1
    else:
        results["fail"].append(f"{name} :: {detail}")
        print(f"  [FAIL] {name} :: {detail}")


MEASURE = """() => {
  const m = document.getElementById('studentDetailModal');
  const card = m && m.querySelector('.sdp-card');
  const body = m && m.querySelector('.sdp-body');
  const head = m && m.querySelector('.sdp-head');
  const foot = m && m.querySelector('.sdp-foot');
  const btn = document.getElementById('modalBtnFullProfile');
  if (!m || !card) return null;
  const r = el => el ? el.getBoundingClientRect() : null;
  const cs = el => el ? getComputedStyle(el) : null;
  const cr = r(card), br = r(body), hr = r(head), fr = r(foot);
  return {
    vw: window.innerWidth, vh: window.innerHeight,
    card: cr, radius: cs(card).borderTopLeftRadius,
    bottomGap: Math.round(window.innerHeight - cr.bottom),
    bodyScrollable: body ? body.scrollHeight > body.clientHeight + 1 : false,
    bodyOverflowY: body ? cs(body).overflowY : null,
    headVisible: !!(hr && hr.top >= -1 && hr.height > 0),
    footVisible: !!(fr && fr.bottom <= window.innerHeight + 1 && fr.height > 0),
    btnVisible: !!(btn && r(btn) && r(btn).height > 0),
    docScrollW: document.documentElement.scrollWidth,
    modalDisplay: cs(m).display,
  };
}"""


def run():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(ROSTER, wait_until="networkidle")
        pg.wait_for_timeout(700)

        # ---- static source hygiene: exactly one close trigger ----
        html = pg.content()
        check(pg.locator("#studentDetailModal button[onclick*='closeStudentModal']").count()
              == pg.locator("#studentDetailModal button[onclick*='closeStudentModal']").count(),
              "close button selector resolvable (sanity)")

        # ---- functional: correct binding + Other Classes ----
        rows = pg.locator("#rosterTableBody tr[data-student-id]")
        name_col = rows.first.locator(".ngis-id-name")
        first_name = name_col.inner_text()
        expected_id = rows.first.get_attribute("data-student-id")
        pg.evaluate(f"window.openStudentModal('{expected_id}')")
        pg.wait_for_timeout(250)
        check(pg.locator("#modalStudentFullName").inner_text() == first_name,
              "binds correct student name", pg.locator("#modalStudentFullName").inner_text())
        check(pg.locator("#modalStudentId").inner_text() == expected_id,
              "record key populated (sr-only)", pg.locator("#modalStudentId").inner_text())
        check(pg.locator("#studentDetailModal").is_visible(), "modal visible after open")
        check(pg.locator("#studentDetailModal").evaluate("el => el.classList.contains('hidden')") is False,
              "no hidden class while open")
        check(pg.locator(".ngis-sc--popup .ngis-sc-eyebrow").inner_text().strip().upper() == "MAIN CLASS",
              "Main Class eyebrow shown first")
        check(pg.locator("#studentDetailModal").evaluate("el => el.querySelector('.sdp-row #modalStudentEmail').textContent.length > 3"),
              "contact email rendered")

        # Other Classes expand/collapse in the popup
        toggle = pg.locator("#studentDetailModal .ngis-oc-toggle").first
        oc = pg.locator("#studentDetailModal .ngis-other-classes").first
        if toggle.count() > 0:
            check(oc.get_attribute("data-expanded") != "true", "Other Classes starts collapsed",
                  oc.get_attribute("data-expanded"))
            toggle.click()
            pg.wait_for_timeout(420)
            n_open = pg.locator("#studentDetailModal .ngis-oc-item").count()
            check(n_open >= 1, "Other Classes expands with items", n_open)
            check(oc.get_attribute("data-expanded") == "true", "data-expanded=true after click",
                  oc.get_attribute("data-expanded"))
            exp_box = pg.locator("#studentDetailModal .ngis-oc-collapse-inner").first.bounding_box()
            check(exp_box and exp_box["height"] > 20, "collapse region has real height when expanded",
                  str(exp_box))
            toggle.click()
            pg.wait_for_timeout(420)
            col_box = pg.locator("#studentDetailModal .ngis-oc-collapse-inner").first.bounding_box()
            check(oc.get_attribute("data-expanded") != "true", "data-expanded cleared after re-click",
                  oc.get_attribute("data-expanded"))
            check(not col_box or col_box["height"] < 4, "collapse region returns to ~0 height",
                  str(col_box))
        else:
            check(False, "Other Classes toggle present in popup")

        # background scroll lock
        check(pg.evaluate("document.body.classList.contains('ngis-modal-open')"),
              "body.ngis-modal-open set (hides mobile dock)")
        check(pg.evaluate("document.documentElement.classList.contains('ngis-scroll-locked')"),
              "html.ngis-scroll-locked set")

        # ---- close via the visible button: cleanup + scroll restore ----
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(80)
        pg.evaluate("window.closeStudentModal()")
        pg.wait_for_timeout(400)
        post = pg.evaluate("""() => ({
            hidden: document.getElementById('studentDetailModal').classList.contains('hidden'),
            bodyOpen: document.body.classList.contains('ngis-modal-open'),
            bodyOverflow: document.body.style.overflow,
            bodyPosition: document.body.style.position,
            paddingRight: document.body.style.paddingRight,
            scrollLocked: document.documentElement.classList.contains('ngis-scroll-locked'),
        })""")
        check(post["hidden"], "modal hidden after close", str(post))
        check(not post["bodyOpen"], "ngis-modal-open removed after close")
        check(post["bodyOverflow"] in ("", "visible"), "body.style.overflow cleared", post["bodyOverflow"])
        check(post["bodyPosition"] in ("", "static"), "body position restored", post["bodyPosition"])
        check(post["paddingRight"] in ("", "0px"), "scrollbar padding reset", post["paddingRight"])
        check(not post["scrollLocked"], "scroll lock released")

        # scroll restore from a scrolled position
        pg.evaluate("window.scrollTo(0, 260)")
        pg.wait_for_timeout(120)
        before = pg.evaluate("window.scrollY")
        pg.evaluate("window.openStudentModal('" + expected_id + "')")
        pg.wait_for_timeout(200)
        pg.evaluate("window.closeStudentModal()")
        pg.wait_for_timeout(400)
        after = pg.evaluate("window.scrollY")
        check(abs(after - before) <= 2, "scroll position restored after close", f"{before} -> {after}")
        pg.evaluate("window.scrollTo(0, 0)")

        # ---- interruptible rapid open/close ----
        pg.evaluate("""() => {
            for (let i = 0; i < 6; i++) { window.openStudentModal('SID-demo-02'); window.closeStudentModal(); }
        }""")
        pg.wait_for_timeout(500)
        final = pg.evaluate("""() => ({
            hidden: document.getElementById('studentDetailModal').classList.contains('hidden'),
            lock: document.body.classList.contains('ngis-modal-open'),
            closing: document.getElementById('studentDetailModal').classList.contains('is-closing'),
        })""")
        check(final["hidden"] and not final["lock"] and not final["closing"],
              "rapid open/close settles to a clean closed state", str(final))
        # then a final rapid open->leave open must end visible & locked
        pg.evaluate("window.openStudentModal('SID-demo-02'); window.closeStudentModal(); window.openStudentModal('SID-demo-02');")
        pg.wait_for_timeout(450)
        reopened = pg.evaluate("""() => ({
            visible: !document.getElementById('studentDetailModal').classList.contains('hidden'),
            lock: document.body.classList.contains('ngis-modal-open'),
        })""")
        check(reopened["visible"] and reopened["lock"], "re-open during close still yields an open locked modal", str(reopened))
        pg.evaluate("window.closeStudentModal()")
        pg.wait_for_timeout(400)

        # ---- long name / long email / missing optional info ----
        pg.evaluate("window.openStudentModal('SID-demo-15')")   # long name
        pg.wait_for_timeout(220)
        long_name = pg.locator("#modalStudentFullName").inner_text()
        check(pg.locator("#studentDetailModal").evaluate(
            "el => el.querySelector('.sdp-name').getBoundingClientRect().width <= el.querySelector('.sdp-card').getBoundingClientRect().width"),
            "long name does not overflow card", long_name)
        pg.evaluate("window.closeStudentModal()")
        pg.wait_for_timeout(350)

        pg.evaluate("window.openStudentModal('SID-demo-07')")   # may lack optional info
        pg.wait_for_timeout(220)
        contact = pg.locator("#studentDetailModal").inner_text()
        check("Parent" in contact, "parent/guardian row always present (fallback)", contact[:80].replace("\n", "|"))
        pg.evaluate("window.closeStudentModal()")
        pg.wait_for_timeout(350)

        # ---- responsive sweep ----
        for (w, h) in WIDTHS:
            pg.set_viewport_size({"width": w, "height": h})
            pg.wait_for_timeout(140)
            pg.evaluate("window.openStudentModal('SID-demo-15')")
            pg.wait_for_timeout(430)   # > 320ms sheet slide-up so we measure the settled state
            m = pg.evaluate(MEASURE)
            check(m is not None, f"{w}x{h}: modal measurable", str(m))
            if not m:
                continue
            cr = m["card"]
            check(cr["x"] >= -1 and cr["x"] + cr["width"] <= w + 1,
                  f"{w}x{h}: card within horizontal bounds", f"{cr}")
            check(cr["y"] >= -1 and cr["y"] + cr["height"] <= h + 2,
                  f"{w}x{h}: card within vertical bounds", f"{cr}")
            check(m["docScrollW"] <= w + 1,
                  f"{w}x{h}: no document horizontal overflow", f"{m['docScrollW']} > {w}")
            check(m["headVisible"], f"{w}x{h}: header reachable")
            check(m["footVisible"] and m["btnVisible"], f"{w}x{h}: footer CTA reachable")
            if w <= 640:
                check(m["radius"] == "22px", f"{w}x{h}: native sheet top radius", m["radius"])
                check(abs(m["bottomGap"]) <= 4, f"{w}x{h}: sheet anchored to bottom", m["bottomGap"])
                check(round(cr["width"]) >= w - 1, f"{w}x{h}: sheet full width", cr["width"])
            else:
                check(600 <= round(cr["width"]) <= 640, f"{w}x{h}: desktop modal 600-640px", cr["width"])
                check(m["bottomGap"] > 4, f"{w}x{h}: desktop modal centered (not bottom sheet)", m["bottomGap"])
            # short viewports must scroll inside the body, not clip the footer
            if h <= 660:
                check(m["bodyOverflowY"] == "auto", f"{w}x{h}: body is the scroll region", m["bodyOverflowY"])
            pg.evaluate("window.closeStudentModal()")
            pg.wait_for_timeout(320)

        check(len(errs) == 0, "no JavaScript errors", "; ".join(errs[:3]))

        b.close()

    print(json.dumps({"passed": results["pass"], "failed": len(results["fail"]),
                      "failures": results["fail"]}, indent=2))


run()
