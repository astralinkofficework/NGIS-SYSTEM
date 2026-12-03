// Behavioral tests of the real enhancer; no browser geometry assertions.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
class Element {
  constructor(tag = 'div') {
    this.nodeType = 1; this.tagName = tag.toUpperCase(); this.children = [];
    this.attributes = new Map(); this.dataset = {}; this.style = {}; this.events = {};
    this.classes = new Set(); this.value = ''; this.textContent = ''; this.labels = [];
    this.classList = {
      add: (...c) => c.forEach(n => this.classes.add(n)),
      remove: (...c) => c.forEach(n => this.classes.delete(n)),
      contains: c => this.classes.has(c),
      toggle: (c, force) => { if (force) this.classes.add(c); else this.classes.delete(c); },
    };
  }
  get className() { return [...this.classes].join(' '); }
  set className(value) { this.classes = new Set(value.split(/\s+/).filter(Boolean)); }
  get parentElement() { return this.parentNode; }
  get type() { return this.getAttribute('type') || 'text'; }
  set type(value) { this.setAttribute('type', value); }
  get placeholder() { return this.getAttribute('placeholder') || ''; }
  getAttribute(n) { return this.attributes.get(n) ?? null; }
  setAttribute(n, v) { this.attributes.set(n, v); }
  hasAttribute(n) { return this.attributes.has(n); }
  appendChild(e) { e.remove(); this.children.push(e); e.parentNode = this; return e; }
  insertBefore(e, target) { if (!target) return this.appendChild(e); e.remove(); this.children.splice(this.children.indexOf(target), 0, e); e.parentNode = this; }
  remove() { if (this.parentNode) { const a = this.parentNode.children; a.splice(a.indexOf(this), 1); this.parentNode = null; } }
  matches(selector) {
    return selector.split(',').some(part => {
      const s = part.trim();
      if (s.startsWith('.')) return this.classes.has(s.slice(1));
      if (s.startsWith('#')) return this.getAttribute('id') === s.slice(1);
      const m = s.match(/^(\w+)?(?:\[([^=*\]]+)(\*?=)"?([^"\]]*)"?\])?$/);
      if (!m || (m[1] && this.tagName !== m[1].toUpperCase())) return false;
      if (!m[2]) return true;
      const value = this.getAttribute(m[2]) || '';
      return m[3] === '*=' ? value.includes(m[4]) : value === m[4];
    });
  }
  querySelectorAll(selector) { return this.children.flatMap(e => [...(e.matches(selector) ? [e] : []), ...e.querySelectorAll(selector)]); }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  closest(selector) { for (let e = this; e; e = e.parentElement) if (e.matches(selector)) return e; return null; }
  addEventListener(name, fn) { (this.events[name] ||= []).push(fn); }
  dispatchEvent(event) { (this.events[event.type] || []).forEach(fn => fn(event)); }
  focus() {}
}
const body = new Element('body');
const document = {body, readyState: 'loading', createElement: tag => new Element(tag),
  addEventListener() {}, querySelectorAll: () => body.querySelectorAll('input')};
const window = {requestAnimationFrame: cb => cb()};
vm.runInNewContext(fs.readFileSync(path.resolve(__dirname, '../assets/js/ngis-search.js'), 'utf8'), {window, document, Event});
let checks = 0;
function check(ok, label) { assert.ok(ok, label); checks++; console.log('PASS ' + label); }
function input(parent, skip = false) {
  const e = new Element('input'); e.type = 'search'; e.setAttribute('placeholder', 'Search students');
  if (skip) e.setAttribute('data-ngis-search-skip', 'true'); parent.appendChild(e); return e;
}
function icon(parent) { const e = new Element('span'); e.setAttribute('data-ngis-icon', 'search'); parent.appendChild(e); return e; }
const toolbar = new Element(); toolbar.className = 'filter-bar'; body.appendChild(toolbar);
const field = input(toolbar); const select = new Element('select'); toolbar.appendChild(select);
const neighborClear = new Element('button'); neighborClear.setAttribute('aria-label', 'Clear class filter'); toolbar.appendChild(neighborClear);
let filters = 0; field.addEventListener('input', () => filters++);
window.NGISSearch.refresh();
check(field.parentElement !== toolbar && select.parentElement === toolbar && !toolbar.classList.contains('ngis-search'), 'A toolbar containing filters is not mistaken for one search field');
check(neighborClear.parentElement === toolbar, 'An adjacent filter clear button is not moved into the search field');
check(field.parentElement.querySelectorAll('.ngis-search-icon').length === 1, 'A plain search field receives one search glyph');
field.value = 'Oudom'; field.dispatchEvent(new Event('input'));
check(field.parentElement.classList.contains('has-value') && filters === 1, 'Typing preserves the existing filtering handler');
const clear = field.parentElement.querySelector('.ngis-search-clear');
clear.dispatchEvent(new Event('click', {cancelable: true}));
check(field.value === '' && filters === 2 && !field.parentElement.classList.contains('has-value'), 'Clear empties the field and dispatches one filtering input event');
const header = new Element(); header.className = 'ngis-nav-search-wrap'; body.appendChild(header);
const originalIcon = icon(header); const headerInput = input(header); icon(header);
window.NGISSearch.refresh();
check(headerInput.parentElement === header && header.querySelectorAll('.ngis-search-icon').length === 1 && header.children.includes(originalIcon), 'Existing navbar search stays in one shell and duplicate glyphs are removed');
const teacher = new Element(); teacher.className = 'tp-search-box'; body.appendChild(teacher);
icon(teacher); const teacherInput = input(teacher, true);
const teacherClear = new Element('button'); teacherClear.setAttribute('aria-label', 'Clear search'); teacher.appendChild(teacherClear);
let pageClear = 0; teacherClear.addEventListener('click', () => pageClear++);
window.NGISSearch.refresh(); window.NGISSearch.refresh();
check(teacher.classList.contains('ngis-search') && teacherInput.classList.contains('ngis-search-input'), 'Page-owned teacher search inherits the shared geometry');
check(teacher.children.length === 3 && !teacherClear.events.click.slice(1).length, 'Page-owned search retains its one existing clear handler and no injected controls');
teacherClear.dispatchEvent(new Event('click'));
check(pageClear === 1, 'Page-owned clear runs once');
const legacy = new Element(); body.appendChild(legacy); legacy.appendChild(new Element('svg'));
const legacyInput = input(legacy, true); window.NGISSearch.refresh();
check(legacy.classList.contains('ngis-search') && legacy.children.length === 2 && legacyInput.classList.contains('ngis-search-input'), 'Legacy search with a direct SVG adopts shared geometry without a second icon');
check(field.events.input.length === 2, 'Repeated refresh does not duplicate search listeners');
const custom = new Element(); body.appendChild(custom); const customInput = input(custom, true);
window.NGISSearch.refresh();
check(customInput.parentElement === custom && !custom.classList.contains('ngis-search'), 'Explicitly skipped custom widgets are left intact');
const dropdownHost = new Element(); dropdownHost.className = 'ngis-nav-search-wrap'; body.appendChild(dropdownHost);
icon(dropdownHost); const dropdownInput = input(dropdownHost, true);
const results = new Element(); results.className = 'ngis-search-dropdown'; dropdownHost.appendChild(results);
const resultAction = new Element('button'); resultAction.setAttribute('aria-label', 'View result'); results.appendChild(resultAction);
window.NGISSearch.refresh();
check(results.parentElement === dropdownHost && results.children[0] === resultAction, 'A result dropdown is preserved when the navbar search is enhanced');
headerInput.value = 'Saved query'; window.NGISSearch.refresh();
check(header.classList.contains('has-value'), 'Refreshing a restored query synchronizes clear visibility without filtering again');
const globalSearch = fs.readFileSync(path.resolve(__dirname, '../assets/js/global-search.js'), 'utf8');
const syncGlobalClear = globalSearch.match(/function updateClearBtnState\(\) \{[\s\S]*?\n  \}/)[0];
const globalIds = {ngisGlobalSearchInput: headerInput, ngisDesktopSearchClear: header.querySelector('.ngis-search-clear')};
vm.runInNewContext(syncGlobalClear + '\nupdateClearBtnState();', {window, document: {getElementById: id => globalIds[id] || null}});
headerInput.value = '';
vm.runInNewContext(syncGlobalClear + '\nupdateClearBtnState();', {window, document: {getElementById: id => globalIds[id] || null}});
check(!header.classList.contains('has-value'), 'Global Search clears wrapper state after a programmatic clear');
headerInput.value = 'Recent search';
vm.runInNewContext(syncGlobalClear + '\nupdateClearBtnState();', {window, document: {getElementById: id => globalIds[id] || null}});
check(header.classList.contains('has-value'), 'Selecting a recent query restores Global Search clear visibility');
console.log(`${checks} shared search checks passed.`);
