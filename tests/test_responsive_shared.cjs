// Exercise real lock/panel code without launching a browser or using school data.
// Geometry, native scrolling and iOS chrome still require the Playwright/device probes.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
let checks = 0;
function check(value, label) { assert.ok(value, label); checks++; console.log('PASS ' + label); }
function node() {
  const classes = new Set(), attrs = new Map(), priority = new Map();
  return {
    children: [], hidden: false, isConnected: true, offsetWidth: 100,
    style: {
      getPropertyValue(name) { return this[name] || ''; },
      getPropertyPriority(name) { return priority.get(name) || ''; },
      setProperty(name, value, level = '') { this[name] = value; priority.set(name, level); },
      removeProperty(name) { delete this[name]; priority.delete(name); },
    },
    classList: {
      add(...names) { names.forEach(n => classes.add(n)); },
      remove(...names) { names.forEach(n => classes.delete(n)); },
      contains(name) { return classes.has(name); },
      toggle(name, force) { if (force === undefined) force = !classes.has(name); if (force) classes.add(name); else classes.delete(name); return force; },
    },
    getAttribute(name) { return attrs.has(name) ? attrs.get(name) : null; },
    setAttribute(name, value) { attrs.set(name, value); },
    removeAttribute(name) { attrs.delete(name); },
    appendChild(child) { child.remove(); this.children.push(child); child.parentNode = this; },
    insertBefore(child, before) { child.remove(); this.children.splice(this.children.indexOf(before), 0, child); child.parentNode = this; },
    removeChild(child) { this.children.splice(this.children.indexOf(child), 1); child.parentNode = null; },
    remove() { if (this.parentNode) this.parentNode.removeChild(this); },
    querySelectorAll() { return []; }, querySelector() { return null; },
    getClientRects() { return this.hidden ? [] : [{}]; },
    getBoundingClientRect() { return {width: 390, height: 844}; },
  };
}
const body = node(), html = node(), windowEvents = {}, documentEvents = {};
const timers = new Set(); let overlays = [], scroll = null;
const document = {body, documentElement: html, activeElement: {focus() {}}, readyState: 'loading',
  createElement: node, createComment: node,
  addEventListener(name, cb) { (documentEvents[name] ||= []).push(cb); },
  querySelectorAll(selector) { return selector.includes("[role='dialog']") ? overlays : []; },
};
const window = {innerWidth: 390, scrollY: 260, scrollX: 0,
  scrollTo(x, y) { scroll = [x, y]; },
  addEventListener(name, cb) { (windowEvents[name] ||= []).push(cb); },
  getComputedStyle(el) { return {display: el.hidden ? 'none' : 'flex', visibility: el.visibility || 'visible', opacity: '1'}; },
};
const context = {window, document, getComputedStyle: window.getComputedStyle,
  setInterval(cb) { timers.add(cb); return cb; }, clearInterval(cb) { timers.delete(cb); },
  setTimeout, requestAnimationFrame: cb => cb(), console,
};
const layout = fs.readFileSync(path.join(root, 'assets/js/layout.js'), 'utf8');
vm.runInNewContext(layout.slice(layout.indexOf('  var viewportScrollLock ='), layout.indexOf('  /* Hard release on real navigation')), context);
const lock = window.NGIS_SCROLL_LOCK;
body.style.setProperty('width', '95%', 'important');
lock.acquire('sidebar'); window.NGIS_MODAL_LOCK.lock(); window.NGIS_MODAL_LOCK.unlock();
check(lock.isLocked() && body.style.position === 'fixed', 'A legacy popup cannot release the sidebar lock');
lock.release('sidebar');
check(!lock.isLocked() && body.style.width === '95%' && body.style.getPropertyPriority('width') === 'important', 'Final release restores original inline style and priority');
check(JSON.stringify(scroll) === '[0,260]', 'Final release restores the original scroll position');
lock.acquire('same'); lock.acquire('same'); lock.release('same');
check(!lock.isLocked() && !timers.size, 'Repeated acquisition by one owner does not leak a lock or watchdog');
lock.acquire('cleanup'); window.NGIS_MODAL_LOCK.forceCleanup();
check(body.style.width === '95%' && body.style.getPropertyPriority('width') === 'important', 'Cleanup restores saved styles without erasing them afterwards');
body.classList.add('tp-panel-open', 'sidebar-open'); lock.acquire('stale');
[...timers].forEach(tick => tick());
check(!lock.isLocked() && !body.classList.contains('tp-panel-open') && !body.classList.contains('sidebar-open'), 'Stale body flags cannot keep an absent overlay locked');
const visible = node(); overlays = [visible]; lock.acquire('live');
window.NGIS_MODAL_LOCK.forceCleanup(); [...timers].forEach(tick => tick());
check(lock.isLocked(), 'Resume/watchdog preserves a visible dialog');
visible.hidden = true; [...timers].forEach(tick => tick());
check(!lock.isLocked(), 'Watchdog releases a disappeared dialog');
overlays = [];
const viewportEvents = {};
window.visualViewport = {height: 844, offsetTop: 0, addEventListener(n, cb) { viewportEvents[n] = cb; }};
vm.runInNewContext(fs.readFileSync(path.join(root, 'assets/js/modal-system.js'), 'utf8'), context);
window.visualViewport.height = 420; window.visualViewport.offsetTop = 32; viewportEvents.resize();
check(html.style.getPropertyValue('--ngis-overlay-height') === '420px' && html.style.getPropertyValue('--ngis-overlay-top') === '32px', 'Visual viewport changes publish keyboard height and offset to shared CSS');
const parent = node(), before = node(), panel = node(), after = node();
parent.appendChild(before); parent.appendChild(panel); parent.appendChild(after);
panel.setAttribute('role', 'region');
window.NGIS_PANEL.open(panel, {onEscape() {}});
check(panel.parentNode === body && panel.getAttribute('aria-modal') === 'true', 'Mobile editor mounts outside page transforms as a dialog');
check(lock.isLocked() && body.classList.contains('tp-panel-open'), 'Mobile editor holds the shared lock and hides the dock');
window.NGIS_PANEL.open(panel);
window.NGIS_PANEL.close(panel); window.NGIS_PANEL.close(panel);
check(parent.children[1] === panel && parent.children.length === 3, 'Repeated close restores the original workspace slot without leftover markers');
check(panel.getAttribute('role') === 'region' && panel.getAttribute('aria-modal') === null && !lock.isLocked(), 'Closing restores semantics and releases ownership once');
window.innerWidth = 1440; window.NGIS_PANEL.open(panel);
check(panel.parentNode === parent && !lock.isLocked(), 'Desktop editor remains inline and leaves page scrolling available');
window.innerWidth = 1024; windowEvents.resize.forEach(cb => cb());
check(panel.parentNode === body && lock.isLocked(), '1024px boundary uses the full-screen editor');
window.innerWidth = 1025; windowEvents.resize.forEach(cb => cb());
check(panel.parentNode === parent && !lock.isLocked(), 'Crossing back to desktop restores the grid and page scrolling');
window.innerWidth = 390; windowEvents.resize.forEach(cb => cb());
documentEvents['ngis:page-destroy'].forEach(cb => cb());
check(panel.parentNode === parent && !lock.isLocked() && !body.classList.contains('tp-panel-open'), 'SPA page destruction removes editor ownership and dock-hiding residue');
const box = node(), dialog = node();
const firstAdapter = window.NGIS_MODAL.adopt(dialog, {box});
const secondAdapter = window.NGIS_MODAL.adopt(dialog, {box});
check(firstAdapter === secondAdapter, 'Repeated adoption has one modal owner');
firstAdapter.release(); firstAdapter.release();
check(!window.NGIS_MODAL.isOpen() && !lock.isLocked(), 'Repeated adapter release leaves no modal stack residue');
const focusHistory = [];
const outerTrigger = {isConnected: true, focus() { focusHistory.push('outer'); }};
const innerTrigger = {isConnected: true, focus() { focusHistory.push('inner'); }};
document.activeElement = outerTrigger;
const outerDialog = window.NGIS_MODAL.adopt(node(), {box: node()});
document.activeElement = innerTrigger;
const innerDialog = window.NGIS_MODAL.adopt(node(), {box: node()});
innerDialog.release(); outerDialog.release();
check(JSON.stringify(focusHistory) === '["inner","outer"]', 'Nested dialogs restore each dialog own opener in reverse order');
const resumeDialog = node();
const resumeAdapter = window.NGIS_MODAL.adopt(resumeDialog, {box: node()});
lock.releaseAll();
window.NGIS_MODAL.reconcile();
check(lock.isLocked() && window.NGIS_MODAL.current() === resumeDialog, 'Resuming a retained dialog reacquires its background lock');
resumeAdapter.release();
document.activeElement = outerTrigger;
window.innerWidth = 390; window.NGIS_PANEL.open(panel);
const focusBeforeResize = focusHistory.length;
window.innerWidth = 1440; windowEvents.resize.forEach(cb => cb());
check(focusHistory.length === focusBeforeResize, 'Switching an open editor to desktop does not move focus to its former opener');
window.NGIS_PANEL.close(panel);
const invisibleDialog = node(); invisibleDialog.visibility = 'hidden';
window.NGIS_MODAL.adopt(invisibleDialog, {box: node()}); window.NGIS_MODAL.reconcile();
check(!lock.isLocked() && !window.NGIS_MODAL.isOpen(), 'A visibility-hidden dialog cannot retain the scroll lock or keyboard trap');
console.log(`${checks} responsive lifecycle checks passed.`);
