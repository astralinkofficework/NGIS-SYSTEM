"""Global Compact Table Standard audit (Playwright).

Measures every data table on every NGIS page against the AGENTS.md compact
table standard:
  - thead th: height 44px, font-size 12px, horizontal padding 16px
  - tbody td: font-size 14px (secondary text 12px), horizontal padding 16px
  - tbody tr: height >= 52px (60px+ for multi-line), 1px separators
  - checkboxes 18px, action icons ~18px, status badge min-height 24px
  - table container radius 12px

Usage: python tests/probe_tables.py [--base http://127.0.0.1:3000] [--json out]
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGES_DIR = ROOT / "pages"

PROBE = """
() => {
  const out = [];
  document.querySelectorAll('table').forEach(table => {
    // skip nested tables (a table inside another table) and invisible tables
    if (table.parentElement && table.parentElement.closest('table')) return;
    const rect = table.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return;
    const th = table.querySelector('thead th, thead td');
    const td = table.querySelector('tbody td');
    const tr = table.querySelector('tbody tr');
    if (!td || !tr) return;
    // only data tables inside the page main content
    const inMain = !!table.closest('main, .main, body');
    if (!inMain) return;
    const measure = el => {
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      return { h: Math.round(r.height), fs: cs.fontSize, fw: cs.fontWeight,
               pad: cs.paddingTop + '/' + cs.paddingRight + '/' + cs.paddingBottom + '/' + cs.paddingLeft,
               pt: parseFloat(cs.paddingTop), pb: parseFloat(cs.paddingBottom),
               pl: parseFloat(cs.paddingLeft), pr: parseFloat(cs.paddingRight),
               bb: cs.borderBottomWidth, va: cs.verticalAlign, bg: cs.backgroundColor };
    };
    const rows = table.querySelectorAll('tbody tr');
    let minRowH = null, maxRowH = 0;
    rows.forEach(rw => { const h = rw.getBoundingClientRect().height;
      if (h > 0) { if (minRowH === null || h < minRowH) minRowH = Math.round(h); maxRowH = Math.max(maxRowH, Math.round(h)); } });
    const cb = table.querySelector('tbody input[type=checkbox]');
    const cbSize = cb ? Math.round(cb.getBoundingClientRect().width) : null;
    const icon = table.querySelector('tbody td:last-child svg, tbody td:last-child [data-ngis-icon] svg, tbody .action-icon-btn svg, tbody .action-icon-btn [data-ngis-icon]');
    const iconSize = icon ? Math.round(icon.getBoundingClientRect().width) : null;
    const badge = table.querySelector('tbody .status-badge');
    const badgeH = badge ? Math.round(badge.getBoundingClientRect().height) : null;
    const wrap = table.closest('.tp-table-card, .tp-table-scroll, [class*="table-card"], [class*="overflow"], [class*="rounded"]');
    const radius = wrap ? getComputedStyle(wrap).borderRadius : getComputedStyle(table).borderRadius;
    out.push({
      cls: (table.className || '').toString().slice(0, 60),
      th: th ? measure(th) : null,
      td: measure(td),
      minRowH, maxRowH, rows: rows.length,
      cbSize, iconSize, badgeH, radius: (radius || '').slice(0, 20)
    });
  });
  return out;
}
"""


def collect_pages(base):
    return [urljoin(base + "/", p.relative_to(ROOT).as_posix())
            for p in sorted(PAGES_DIR.rglob("*.html"))]


def audit(base):
    pages = collect_pages(base)
    print(f"Auditing {len(pages)} pages at {base}")
    report = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_context(viewport={"width": 1440, "height": 2000}).new_page()
        for url in pages:
            rel = url.replace(base + "/", "")
            try:
                page.goto(url, wait_until="networkidle", timeout=25000)
            except Exception:
                try:
                    page.goto(url, wait_until="load", timeout=25000)
                except Exception as e:
                    report[rel] = [{"error": str(e)[:60]}]
                    continue
            page.wait_for_timeout(350)
            tables = page.evaluate(PROBE)
            if tables:
                report[rel] = tables
        browser.close()
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:3000")
    ap.add_argument("--json", default=str(ROOT / "tests" / "table_audit.json"))
    args = ap.parse_args()
    report = audit(args.base)
    n_tables = sum(len(v) for v in report.values())
    print(f"Pages with tables: {len(report)} | tables measured: {n_tables}")
    Path(args.json).write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"Full report: {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
