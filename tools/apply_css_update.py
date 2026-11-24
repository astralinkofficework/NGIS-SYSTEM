css_path = 'pages/student/css/profile-v2.css'
with open(css_path, 'r', encoding='utf-8') as f:
    css = f.read()

# 1. Update Hero banner and remove lines 20-33
hero_banner_old = '''.profile-v2-page #heroBanner .hero,
.profile-v2-page .hero.hero-main {
  background: linear-gradient(115deg, #0F5132 0%, #176B45 55%, #1B7A50 100%) !important;
  border-bottom: none;
  padding-bottom: 44px;
}
.profile-v2-page .hero-body { padding-bottom: 8px; }
.profile-v2-page .hero-title { color: #ffffff !important; font-weight: 400 !important; letter-spacing: -.02em; }
.profile-v2-page .hero-greeting { color: rgba(255,255,255,.86) !important; font-weight: 400 !important; }
.profile-v2-page .hero-date { color: rgba(255,255,255,.72) !important; }
.profile-v2-page #heroBanner .hero-topbar,
.profile-v2-page .hero.hero-main .hero-topbar {
  background: #ffffff !important;
  background-color: #ffffff !important;
  color: var(--text) !important;
}
.profile-v2-page .hero-topbar .htb-chip-name,
.profile-v2-page .hero-topbar .htb-chip-meta,
.profile-v2-page .hero-topbar .htb-search-input,
.profile-v2-page .hero-topbar .htb-brand-wrap {
  color: var(--text) !important;
}
.profile-v2-page .hero-topbar .htb-search-wrap { background: var(--surface-2, #F7F9F7) !important; border-color: var(--border) !important; }'''

hero_banner_new = '''.profile-v2-page #heroBanner .hero,
.profile-v2-page .hero.hero-main {
  background: linear-gradient(115deg, #0F5132 0%, #176B45 55%, #1B7A50 100%) !important;
  border-bottom: none;
  padding-bottom: 56px !important;
}
.profile-v2-page .hero-body { padding-bottom: 8px; }
.profile-v2-page .hero-title { color: #ffffff !important; font-weight: 400 !important; letter-spacing: -.02em; }
.profile-v2-page .hero-greeting { color: rgba(255,255,255,.86) !important; font-weight: 400 !important; }
.profile-v2-page .hero-date { color: rgba(255,255,255,.72) !important; }'''

if hero_banner_old in css:
    css = css.replace(hero_banner_old, hero_banner_new)
    print('Replaced hero banner & removed topbar overrides')
else:
    print('hero_banner_old not found directly, checking partial')

# 2. Update Page shell & Grid section
page_shell_old = '''/* ── Page shell ── */
.pf2-page {
  width: 100%;
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 clamp(14px, 3vw, 32px) 56px;
  box-sizing: border-box;
}
.pf2-status {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 24px;
  padding: 8px 16px;
  border-radius: 9999px;
  background: var(--surface, #fff);
  border: 1px solid var(--border);
  box-shadow: 0 1px 3px rgba(16,24,18,.06);
  font-size: 12px;
  color: var(--text);
  position: relative;
  z-index: 2;
}
.pf2-status-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--pf2-green); }
.pf2-status-sep { color: var(--faint); }

.pf2-grid {
  display: grid;
  grid-template-columns: minmax(260px, 340px) minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}
.pf2-left, .pf2-right { display: flex; flex-direction: column; gap: 18px; min-width: 0; }

/* ── Unified profile content container overlapping the hero (desktop base) ── */
.pf2-overlap {
  position: relative;
  z-index: 20;
  margin-top: -94px; /* desktop: ~70px overlap into the green hero (after pf2-page padding-top) */
}'''

page_shell_new = '''/* ── Page shell & Overlap ── */
.profile-v2-page .subpage-container.pf2-page,
.main > #heroBanner + .subpage-container.pf2-page,
.main > .hero.hero-main + .subpage-container.pf2-page {
  width: 100%;
  max-width: 1280px;
  margin: -92px auto 0 !important; /* desktop: ~70px overlap into the green hero */
  padding: 0 clamp(16px, 3vw, 32px) 64px !important;
  position: relative !important;
  z-index: 20 !important;
  box-sizing: border-box !important;
}

.pf2-overlap {
  position: relative;
  z-index: 20;
  margin-top: 0;
}

.pf2-grid {
  display: grid;
  grid-template-columns: 310px minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}
.pf2-left { display: flex; flex-direction: column; gap: 18px; min-width: 0; }
.pf2-right { min-width: 0; }

/* ── Main Information Card ── */
.pf2-main-card {
  background: var(--surface, #fff);
  border: 1px solid var(--border);
  border-radius: var(--pf2-r, 18px);
  box-shadow: 0 1px 3px rgba(16,24,18,.05), 0 10px 24px -14px rgba(16,24,18,.12);
  overflow: hidden;
}
.pf2-main-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 18px;
  border-bottom: 1px solid var(--border);
  background: #fafbfb;
}
.pf2-main-body {
  padding: 22px 24px 24px;
}
.pf2-pane-inner {
  min-width: 0;
}
.pf2-status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  border-radius: 9999px;
  background: #ffffff;
  border: 1px solid var(--border);
  font-size: 11.5px;
  color: var(--text);
  white-space: nowrap;
  flex-shrink: 0;
}
.pf2-status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--pf2-green, #176B45);
}
.pf2-status-sep {
  color: var(--faint, #A0AEC0);
}'''

if page_shell_old in css:
    css = css.replace(page_shell_old, page_shell_new)
    print('Replaced page shell & added main card styles')
else:
    print('page_shell_old not found directly')

# 3. Update responsive section at bottom
resp_old = '''/* ══════════════════════════════════════════════════════════════
   Hero overlap — tablet & mobile overrides (placed last for precedence)
   ══════════════════════════════════════════════════════════════ */

/* Tablet: lighter overlap (30–40px), keep two columns */
@media (max-width: 1024px) and (min-width: 769px) {
  .pf2-overlap { margin-top: -51px; } /* ~35px overlap after pf2-page padding-top */
  .pf2-grid { grid-template-columns: minmax(240px, 300px) minmax(0, 1fr); }
}

/* Mobile: stack profile card and info panel vertically, 16px side padding, light overlap (16–24px) */
@media (max-width: 768px) {
  .pf2-overlap { margin-top: -36px; } /* ~20px overlap after pf2-page padding-top */
  .pf2-page { padding-inline: 16px; }
  .pf2-grid { grid-template-columns: 1fr; gap: 16px; }
  .pf2-left, .pf2-right { width: 100%; }
  .pf2-identity { padding-bottom: 18px; }
  .pf2-form-card { padding: 18px 14px; }
}

/* Smaller mobile: keep 16px side padding instead of 12px from earlier breakpoint */
@media (max-width: 640px) {
  .pf2-page { padding-inline: 16px; }
}'''

resp_new = '''/* ══════════════════════════════════════════════════════════════
   Hero overlap & layout — tablet & mobile overrides (placed last for precedence)
   ══════════════════════════════════════════════════════════════ */

/* Tablet: 30–40px overlap, 2-column layout */
@media (max-width: 1024px) and (min-width: 769px) {
  .profile-v2-page .subpage-container.pf2-page,
  .main > #heroBanner + .subpage-container.pf2-page,
  .main > .hero.hero-main + .subpage-container.pf2-page {
    margin-top: -56px !important; /* ~36px net overlap */
    padding: 0 20px 48px !important;
  }
  .pf2-grid {
    grid-template-columns: 280px minmax(0, 1fr) !important;
    gap: 16px !important;
  }
  .pf2-tab { min-width: 110px; font-size: 11.5px; padding: 7px 10px; }
}

/* Mobile: 16–24px overlap, single-column stack, 16px side padding */
@media (max-width: 768px) {
  .profile-v2-page .subpage-container.pf2-page,
  .main > #heroBanner + .subpage-container.pf2-page,
  .main > .hero.hero-main + .subpage-container.pf2-page {
    margin-top: -36px !important; /* ~20px net overlap */
    padding-inline: 16px !important;
    padding-bottom: 48px !important;
  }
  .pf2-grid {
    grid-template-columns: 1fr !important;
    gap: 16px !important;
  }
  .pf2-left, .pf2-right {
    width: 100% !important;
  }
  .pf2-identity { padding-bottom: 18px; }
  .pf2-main-head {
    flex-direction: column !important;
    align-items: stretch !important;
    gap: 10px !important;
    padding: 12px 14px !important;
  }
  .pf2-tabs {
    width: 100% !important;
    overflow-x: auto !important;
    -webkit-overflow-scrolling: touch !important;
  }
  .pf2-tab {
    flex: 1 0 auto !important;
    min-width: 110px !important;
    font-size: 11.5px !important;
    padding: 7px 10px !important;
  }
  .pf2-status-pill {
    align-self: flex-start !important;
  }
  .pf2-main-body {
    padding: 16px 14px !important;
  }
  .pf2-form-grid {
    grid-template-columns: 1fr !important;
    gap: 12px !important;
  }
  .pf2-metrics {
    grid-template-columns: 1fr !important;
    gap: 12px !important;
  }
}

@media (max-width: 480px) {
  .profile-v2-page .subpage-container.pf2-page,
  .main > #heroBanner + .subpage-container.pf2-page,
  .main > .hero.hero-main + .subpage-container.pf2-page {
    padding-inline: 16px !important;
  }
  .pf2-tab { min-width: 95px !important; font-size: 11px !important; padding: 6px 8px !important; }
}

/* Dark mode */
html[data-theme="dark"] .profile-v2-page .pf2-main-card {
  background: #111827 !important;
  border-color: #1E293B !important;
  color: #F8FAFC !important;
}
html[data-theme="dark"] .profile-v2-page .pf2-main-head {
  background: #0F172A !important;
  border-color: #1E293B !important;
}
html[data-theme="dark"] .profile-v2-page .pf2-status-pill {
  background: #1E293B !important;
  border-color: #334155 !important;
  color: #F8FAFC !important;
}'''

if resp_old in css:
    css = css.replace(resp_old, resp_new)
    print('Replaced responsive section')
else:
    print('resp_old not found directly')

with open(css_path, 'w', encoding='utf-8') as f:
    f.write(css)

print('Updated profile-v2.css successfully!')
