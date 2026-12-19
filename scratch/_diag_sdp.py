import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
ROSTER = BASE + "/pages/teacher/teacher-roster.html"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(ROSTER, wait_until="networkidle")
    pg.wait_for_timeout(700)

    first_id = pg.locator("#rosterTableBody tr[data-student-id]").first.get_attribute("data-student-id")
    first_name = pg.locator("#rosterTableBody tr[data-student-id]").first.locator(".ngis-id-name").inner_text()
    print("first_id", first_id, "first_name", repr(first_name))

    pg.evaluate(f"window.openStudentModal('{first_id}')")
    pg.wait_for_timeout(400)

    info = pg.evaluate("""() => {
        const m = document.getElementById('studentDetailModal');
        const span = document.getElementById('modalStudentFullName');
        const card = m && m.querySelector('.sdp-card');
        const body = m && m.querySelector('.sdp-body');
        const head = m && m.querySelector('.sdp-head');
        const r = el => el ? el.getBoundingClientRect() : null;
        const cs = el => el ? getComputedStyle(el) : null;
        return {
            modalHiddenClass: m ? m.classList.contains('hidden') : null,
            modalDisplay: cs(m) ? cs(m).display : null,
            modalOpacity: cs(m) ? cs(m).opacity : null,
            modalRect: r(m),
            cardRect: r(card),
            cardCS: card ? {w: cs(card).width, mw: cs(card).maxWidth, radius: cs(card).borderRadius} : null,
            headRect: r(head),
            bodyRect: r(body),
            spanExists: !!span,
            spanText: span ? span.textContent : null,
            spanRect: r(span),
            spanCS: span ? {display: cs(span).display, visibility: cs(span).visibility, opacity: cs(span).opacity, fontSize: cs(span).fontSize} : null,
            spanHTML: span ? span.outerHTML.slice(0,200) : null,
            nameH3HTML: document.getElementById('modalStudentName') ? document.getElementById('modalStudentName').outerHTML.slice(0,300) : null,
            dupFullNameIDs: document.querySelectorAll('#modalStudentFullName').length,
            bodyClass: document.body.className,
            htmlClass: document.documentElement.className,
            bodyOverflow: document.body.style.overflow,
            scrollY: window.scrollY,
            modalDisplayGTC: cs(m) ? cs(m).gridTemplateColumns : null,
        };
    }""")
    print(json.dumps(info, indent=2))
    print("PAGE ERRORS:", errs)
    b.close()
