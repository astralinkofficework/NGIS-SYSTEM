"""Diagnose why the roster student modal card measures ~405px on desktop."""
from playwright.sync_api import sync_playwright

ROSTER = "http://127.0.0.1:3000/pages/teacher/teacher-roster.html"

SCRIPT = r"""
() => {
  const modal = document.getElementById('studentDetailModal');
  const card = modal.querySelector(':scope > div');
  const cs = getComputedStyle(card);
  const mcs = getComputedStyle(modal);
  const r = card.getBoundingClientRect();
  const body = card.querySelector(':scope > div:nth-child(2)');
  return {
    cardRect: {x: r.x, y: r.y, w: r.width, h: r.height},
    cardWidth: cs.width, cardMaxWidth: cs.maxWidth, cardMinWidth: cs.minWidth,
    cardBoxSizing: cs.boxSizing, cardDisplay: cs.display, cardFlex: cs.flex,
    cardClasses: card.className,
    modalDisplay: mcs.display, modalPlaceItems: mcs.placeItems,
    modalJustifyItems: mcs.justifyItems, modalWidth: mcs.width,
    modalPadding: mcs.padding,
    bodyRect: body ? (()=>{const br=body.getBoundingClientRect();return {w:br.width,h:br.height};})() : null,
    bodyScrollH: body ? body.scrollHeight : null,
    bodyClientH: body ? body.clientHeight : null,
  };
}
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in [(1440, 900), (1024, 800), (768, 900), (390, 844)]:
        page = b.new_page(viewport={"width": w, "height": h})
        page.goto(ROSTER, wait_until="networkidle")
        page.wait_for_timeout(900)
        # open first row
        row = page.locator("tr[data-student-id]").first
        if row.count() == 0:
            page.evaluate("window.openStudentModal && window.openStudentModal('SID-demo-15')")
        else:
            row.click()
        page.wait_for_timeout(500)
        info = page.evaluate(SCRIPT)
        print(f"=== {w}x{h} ===")
        for k, v in info.items():
            print(f"  {k}: {v}")
        page.close()
    b.close()
