# Shared responsive architecture

Updated 2026-12-03. This extends the existing HTML/CSS/vanilla JavaScript shell.

| Component | Owner | Contract |
| --- | --- | --- |
| Search | `ngis-search.js`, `ngis-search.css` | One shell, one left icon; preserve filters and event handlers |
| Search/filter controls | Shared search CSS, teacher portal tokens | 44px height; 8px radius; 18px icon; 14px desktop, 16px phone input text |
| Overlay scroll | `NGIS_SCROLL_LOCK` in `layout.js` | Ownership per component; restore position and inline style priorities |
| Legacy modal locks | `NGIS_MODAL_LOCK` adapter | Participate in the same ownership manager |
| Dialog focus / Escape | `NGIS_MODAL` | Shared stack; idempotent adoption/release |
| Workspace editors | `NGIS_PANEL` in `modal-system.js` | Inline desktop; full-screen dialog through 1024px; restore original DOM position |
| Editor anatomy | `modal-foundation.css` | Header, scrolling body, footer as siblings |
| Keyboard / viewport | Shared modal system | VisualViewport height and top offset; dynamic viewport fallback |
| Status pills | `NGIS_STATUS`, `status-badges.css` | Existing success/error/pending palette and dimensions |
| Tables / pagination | Existing compact tables / pagination | Canonical shared components retained |
| Dock clearance | Existing `bottom-nav.css`, layout measurements | Body owns clearance; dock hidden under dialogs |
| Motion | Existing motion system | Entrance 250ms, exit 200ms; reduced motion honored |
| Shell delivery | Service worker v2.2.1 | Fresh documents/assets; no authenticated response caching |

Search opt-out means retaining a page's behavior. Known search shells still
receive shared styling, but the enhancer does not add another clear button or
filter listener. A toolbar with multiple controls must never become a search
shell. Dropdown contents and neighboring filter buttons remain intact.
Programmatic changes, including recent queries and Global Search clearing,
call `NGISSearch.sync(input)` to update presentation without repeating a request.
Glyph recognition must never classify an entire results dropdown as an icon.

Workspace editors call `NGIS_PANEL.open()` once visible, then call
`NGIS_PANEL.close()` after their exit completes. Mobile editors move to body so
page transforms and overflow cannot clip them. On desktop or close, they return
to their original slot. Escape uses the page's existing busy/unsaved-change guard.
Mobile shows Back; desktop shows Close. Data and authorization stay with the
existing page and API.

Do not infer overlay visibility from `body.tp-panel-open` or `body.sidebar-open`.
The scroll watchdog inspects actual rendered overlay elements, so stale flags
cannot hold the page locked. Do not directly unlock another component's owner.
Retained dialogs reacquire ownership on page restoration. Dialog focus return
belongs to each stack entry. Desktop resize releases modal behavior without
moving focus back to the row that originally opened the editor.

The canonical navigation regression gate evaluates the actual `NAV` and
`MOB_NAV_TABS` objects, checks targets on disk, and exercises tab selection.
The primary Admin, Principal, Student and Teacher portals stay separate; existing
Super Admin and staff directory allowances are retained. This is a source/logic
gate, not a browser navigation or backend authorization test.

Where `fetch()` provides no upload progress, show pending work without a
percentage. A displayed completion requires the server's response.

Run the complete automated verification from the project directory in a normal
terminal:

```powershell
py -3.14 tools/verify_responsive.py
```

It runs the existing source/API gates, starts a local test server if needed,
checks browser startup, tests lesson uploads against an isolated fixture, and
runs the full viewport matrix. It stops only a server it started. Per-step logs,
the summary, viewport results and failure screenshots are written under
`scratch/verification-<run>/`. No screenshot is fabricated when rendering fails.

Use `--browser-executable` with an installed Chromium/Chrome/Edge executable if
the default Playwright browser is unavailable. `--quick` and `--source-only`
remain incomplete verification states; neither reports a full automated pass.
The summary always records physical devices as untested.

For a browser-only audit with an already reachable development server:

```powershell
py -3.14 tests/probe_global_shell_audit.py --widths 320,375,390,430,768,1024,1280,1440,1920 --heights 844,560 --json scratch/responsive-audit.json
```

This covers portrait and short-height layouts. Physical iOS Safari, standalone
PWA chrome, actual keyboards, Android, trackpads and Safari must be checked
separately; desktop viewport emulation cannot certify them. A source or Node
test is never reported as a rendered-page test.
