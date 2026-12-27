"""Global typography & icon verification probe across portals and viewports."""
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/"
PORTALS = [
    "pages/student/student.html",
    "pages/teacher/teacher.html",
    "pages/principal/principal.html",
    "pages/admin/admin.html",
    "pages/student/student-assignments.html",
    "pages/principal/principal-services.html",
    "pages/shared/announcements.html",
]

JS = """() => {
  const f = s => { const e = document.querySelector(s); if (!e) return null; const c = getComputedStyle(e);
    return { f: c.fontFamily.split(',')[0].replace(/"/g,'').trim(), w: c.fontWeight, s: c.fontSize }; };
  const ms = [...document.querySelectorAll('.material-symbols-outlined')];
  const slots = [...document.querySelectorAll('[data-ngis-icon]')];
  return {
    body: f('body'), h1: f('main h1'), btn: f('button'), th: f('thead th'), td: f('tbody td'),
    inp: f('input:not([type=hidden])'),
    msCount: ms.length, msEmpty: ms.filter(e => !(e.textContent||'').trim()).length,
    msFont: ms[0] ? getComputedStyle(ms[0]).fontFamily.split(',')[0].replace(/"/g,'').trim() : null,
    msSize: ms[0] ? getComputedStyle(ms[0]).fontSize : null,
    svgIcons: document.querySelectorAll('.ngis-svg-icon').length,
    unfilledSlots: slots.filter(e => !e.querySelector('.material-symbols-outlined')).length,
    fontLinks: [...document.querySelectorAll('link[rel=stylesheet]')].filter(e => (e.getAttribute('href')||'').includes('fonts.googleapis.com/css2')).length,
    canonicalOk: (() => { const l = document.getElementById('ngisGoogleFonts'); return !!l && /Plus\+Jakarta\+Sans:wght@400;500;600;700;800/.test(l.href) && /Material\+Symbols\+Outlined:opsz,wght,FILL/.test(l.href); })(),
    loaded: [...document.fonts].filter(x => x.status === 'loaded').map(x => x.family),
    ov: document.documentElement.scrollWidth - innerWidth
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    for rel in PORTALS:
        r = pg.goto(BASE + rel, wait_until="domcontentloaded")
        pg.wait_for_timeout(800)
        d = pg.evaluate(JS)
        print(rel, r.status if r else None, d)
    print("JS_ERRORS", errs)
    b.close()
