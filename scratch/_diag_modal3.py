"""Experiment: test candidate fixes for the grid-track percentage collapse."""
from playwright.sync_api import sync_playwright

ROSTER = "http://127.0.0.1:3000/pages/teacher/teacher-roster.html"

CANDIDATES = {
    "baseline": "",
    "A_width_min": "#studentDetailModal{display:grid !important;} #studentDetailModal>div{width:min(calc(100% - 32px),640px) !important; max-width:100% !important;}",
    "B_flex_backdrop": "#studentDetailModal{display:flex !important; align-items:center !important; justify-content:center !important;} #studentDetailModal>div{width:min(calc(100% - 32px),640px) !important; max-width:100% !important;}",
    "C_grid_stretch": "#studentDetailModal{display:grid !important; place-items:center !important; grid-template-columns:minmax(0,1fr) !important;} #studentDetailModal>div{width:100% !important; max-width:640px !important;}",
}

MEAS = r"""
() => {
  const card = document.querySelector('#studentDetailModal > div');
  const r = card.getBoundingClientRect();
  return {w: Math.round(r.width), x: Math.round(r.x), h: Math.round(r.height)};
}
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto(ROSTER, wait_until="networkidle")
    page.wait_for_timeout(900)
    page.evaluate("window.openStudentModal('SID-demo-15')")
    page.wait_for_timeout(300)
    for name, css in CANDIDATES.items():
        page.evaluate("(css)=>{let s=document.getElementById('__x'); if(!s){s=document.createElement('style');s.id='__x';document.head.appendChild(s);} s.textContent=css;}", css)
        page.wait_for_timeout(120)
        print(name, page.evaluate(MEAS))
    b.close()
