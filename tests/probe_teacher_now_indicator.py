"""Live current-time indicator checks (teacher-calendar.html, fixed clock)."""
import datetime
import sys
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:3000/pages/teacher/teacher-calendar.html"
INIT = "localStorage.setItem('ngis_token','mock-jwt-token-teacher');localStorage.setItem('ngis_demo_mode','0');"
TUE = "2026-12-22T"


def state(pg):
    return pg.evaluate("""() => {
      const root=document.getElementById('teacherTimetableContainer');
      const lines=Array.from(root.querySelectorAll('.ttw-now-line')).map(l=>{
        const r=l.getBoundingClientRect(); const holder=l.parentNode; const b=holder.getBoundingClientRect();
        return {text:l.textContent.trim(), relLeft:Math.round(r.left-b.left), relTop:Math.round(r.top-b.top), w:Math.round(r.width),
                holder:holder.className, shown: getComputedStyle(holder).display!=='none' && r.width>0};
      });
      const day=root.querySelector('.ttw-m-day-title');
      return {lines, mobileDay: day ? day.textContent.trim() : null, chips: Array.from(root.querySelectorAll('.ttw-day-chip.active')).map(c=>c.textContent)};
    }""")


def run():
    ok = []
    def check(name, cond, detail=""):
        ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("  — " + str(detail) if detail != "" else ""))

    with sync_playwright() as p:
        b = p.chromium.launch()
        # ── In-period, desktop ───────────────────────────────────────────
        c = b.new_context(viewport={"width": 1440, "height": 900}); c.add_init_script(INIT)
        pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        pg.clock.install(time=datetime.datetime.fromisoformat(TUE + "10:15:00+07:00"))
        pg.goto(URL, wait_until="networkidle"); pg.wait_for_timeout(1500)
        s = state(pg)
        check("indicator visible during a period (desktop)", len(s["lines"]) == 1 and s["lines"][0]["shown"], s["lines"])
        check("indicator label shows the school time", s["lines"] and s["lines"][0]["text"] == "10:15 — Now", s["lines"])
        # position must match the 09:30–10:20 cell of Tuesday (45/50 down)
        frac = pg.evaluate("""() => { const line=document.querySelector('.ttw-desktop .ttw-now-line'); if(!line) return null;
            const l=line.getBoundingClientRect(); const holder=document.querySelector('.ttw-desktop').getBoundingClientRect();
            const cells=Array.from(document.querySelectorAll('.ttw-desktop [data-ttw-day]')).filter(c=>c.getAttribute('data-ttw-start')==='09:30');
            const col=cells.find(c=>{const r=c.getBoundingClientRect(); return l.left>=r.left-1 && l.left<=r.right+1;});
            if(!col) return null; const r=col.getBoundingClientRect(); return (l.top-r.top)/r.height; }""")
        check("position matches the timetable scale (45/50 = 0.90)", frac is not None and abs(frac - 0.90) < 0.04, frac)
        line_left = s["lines"][0]["relLeft"]
        check("indicator sits inside today's column (left > first column)", line_left > 120, line_left)
        c.close()

        # ── Lunch break gap ──────────────────────────────────────────────
        c = b.new_context(viewport={"width": 1440, "height": 900}); c.add_init_script(INIT)
        pg = c.new_page(); pg.clock.install(time=datetime.datetime.fromisoformat(TUE + "12:00:00+07:00"))
        pg.goto(URL, wait_until="networkidle"); pg.wait_for_timeout(1500)
        s = state(pg)
        check("indicator visible during the lunch break", len(s["lines"]) == 1, s["lines"])
        c.close()

        # ── Outside schedule ─────────────────────────────────────────────
        c = b.new_context(viewport={"width": 1440, "height": 900}); c.add_init_script(INIT)
        pg = c.new_page(); pg.clock.install(time=datetime.datetime.fromisoformat(TUE + "20:00:00+07:00"))
        pg.goto(URL, wait_until="networkidle"); pg.wait_for_timeout(1200)
        check("indicator hidden outside the displayed schedule", len(state(pg)["lines"]) == 0)
        c.close()

        # ── Mobile: today's day view, switching days ─────────────────────
        c2 = b.new_context(viewport={"width": 390, "height": 844}); c2.add_init_script(INIT)
        m = c2.new_page(); m.clock.install(time=datetime.datetime.fromisoformat(TUE + "10:15:00+07:00"))
        m.goto(URL, wait_until="networkidle"); m.wait_for_timeout(1500)
        ms = state(m)
        check("mobile: indicator shown in today's schedule", len(ms["lines"]) == 1 and ms["lines"][0]["holder"].startswith("ttw-mobile"), ms)
        other = m.locator(".ttw-day-chip:not(.active)").first
        other.click(); m.wait_for_timeout(900)
        check("mobile: hidden when another day is selected", len(state(m)["lines"]) == 0, state(m)["lines"])
        m.locator(".ttw-day-chip.active")  # currently other day
        m.locator(".ttw-day-chip", has_text="Tue").first.click(); m.wait_for_timeout(900)
        check("mobile: redrawn right after switching back to today", len(state(m)["lines"]) == 1)
        check("mobile: no horizontal overflow", m.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1)
        check("no page errors on the calendar page", not errs, errs)
        c2.close(); b.close()
    print("\n%d/%d" % (sum(ok), len(ok)))
    return all(ok)


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
