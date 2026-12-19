import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/pages/teacher/teacher-roster.html"

JS = """
() => {
  const m = document.getElementById('studentDetailModal');
  const c = m.firstElementChild;
  const cs = getComputedStyle(m);
  const cc = getComputedStyle(c);
  return {
    modalClass: m.className,
    modalDisplay: cs.display,
    modalVisibility: cs.visibility,
    modalOpacity: cs.opacity,
    modalPlaceItems: cs.placeItems,
    modalGTC: cs.gridTemplateColumns,
    modalWidth: m.getBoundingClientRect().width,
    cardClass: c.className,
    cardWidth: cc.width,
    cardMaxWidth: cc.maxWidth,
    cardHeight: c.getBoundingClientRect().height,
    cardRadius: cc.borderRadius,
    cardDisplay: cc.display,
    tailwindImportant: !!(window.tailwind && window.tailwind.config && window.tailwind.config.important),
    bodyClass: document.body.className,
  };
}
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto(BASE, wait_until="networkidle")
    pg.wait_for_timeout(800)
    print("=== AT LOAD (desktop 1440) ===")
    print(json.dumps(pg.evaluate(JS), indent=2))
    pg.evaluate("window.openStudentModal('SID-demo-15')")
    pg.wait_for_timeout(300)
    print("=== AFTER OPEN ===")
    print(json.dumps(pg.evaluate(JS), indent=2))
    pg.evaluate("window.closeStudentModal()")
    pg.wait_for_timeout(200)
    print("=== AFTER CLOSE ===")
    print(json.dumps(pg.evaluate(JS), indent=2))
    b.close()
