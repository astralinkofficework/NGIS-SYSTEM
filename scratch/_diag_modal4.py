"""Experiment 2: definite (vw-based) card width vs grid-track fix, no backdrop change."""
from playwright.sync_api import sync_playwright

ROSTER = "http://127.0.0.1:3000/pages/teacher/teacher-roster.html"

CANDIDATES = {
    "baseline": "",
    "D_vw36_640": "#studentDetailModal>div{width:min(calc(100vw - 36px),640px) !important; max-width:100% !important;}",
    "E_vw32_600": "#studentDetailModal>div{width:min(calc(100vw - 32px),600px) !important; max-width:100% !important;}",
}

MEAS = r"""
() => {
  const card = document.querySelector('#studentDetailModal > div');
  const r = card.getBoundingClientRect();
  const cs = getComputedStyle(card);
  return {w: Math.round(r.width), x: Math.round(r.x), h: Math.round(r.height), cw: cs.width, cp: cs.paddingLeft};
}
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for vw, vh in [(1440, 900), (1280, 800), (768, 900), (430, 900), (320, 720)]:
        page = b.new_page(viewport={"width": vw, "height": vh})
        page.goto(ROSTER, wait_until="networkidle")
        page.wait_for_timeout(800)
        page.evaluate("window.openStudentModal('SID-demo-15')")
        page.wait_for_timeout(250)
        print(f"--- {vw}x{vh} ---")
        for name, css in CANDIDATES.items():
            page.evaluate("(css)=>{let s=document.getElementById('__x'); if(!s){s=document.createElement('style');s.id='__x';document.head.appendChild(s);} s.textContent=css;}", css)
            page.wait_for_timeout(100)
            print("   ", name, page.evaluate(MEAS))
        page.close()
    b.close()
