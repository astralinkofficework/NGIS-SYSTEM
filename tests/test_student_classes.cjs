// Executes the real shared read model. No rendered-layout claims.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const events = {}, timers = [], nodes = [], requests = [], toasts = [];
let responseData = {}, saveResult = null;
const document = {
  readyState: 'loading', hidden: false, activeElement: null, currentScript: null,
  addEventListener: (name, fn) => { events[name] = fn; },
  querySelectorAll: () => nodes,
  querySelector: () => null,
  createElement: () => ({}), head: {appendChild() {}}, body: {},
};
const window = {
  location: {href: 'http://localhost/pages/admin/admin-users-students.html'},
  localStorage: {getItem: () => 'verified-session', setItem() {}},
  addEventListener: (name, fn) => { events['window:' + name] = fn; },
  dispatchEvent: event => { if (events['window:' + event.type]) events['window:' + event.type](event); },
  setTimeout: fn => { timers.push(fn); }, setInterval() {},
  toast: (...args) => toasts.push(args),
  fetch: async (url, options) => {
    requests.push({url, options});
    if (options.method === 'PUT') return saveResult;
    return {ok: true, json: async () => ({data: responseData})};
  },
};
vm.runInNewContext(fs.readFileSync('assets/js/student-classes.js', 'utf8'), {
  window, document, URL, CustomEvent: class { constructor(type) { this.type = type; } },
  MutationObserver: class { observe() {} }, Map, Set, Array, Object, Number, String, JSON, Error,
});
const api = window.NGISStudentClasses;
let checks = 0;
function check(name, fn) { fn(); checks++; console.log('PASS ' + name); }
function node(id, edit = false) {
  const classes = new Set();
  return {dataset: {ngisStudentClasses: id}, innerHTML: '', textContent: '',
    hasAttribute: attr => attr === 'data-main-edit' && edit,
    getAttribute: () => null,
    classList: {contains: name => classes.has(name), add: name => classes.add(name)},
    querySelector: () => null, contains: () => false};
}
function summary(main = 'Khmer — Grade 12A', version = 1, year = 'current') {
  return {studentKey: 'opaque', mainClassLabel: main, mainClassVersion: version, mainClassAcademicYearId: year,
    mainClass: main === 'Main class not assigned' ? null : {classId: 'khm'}, canChangeMainClass: true,
    classAssignments: [{classId: 'khm', label: 'Khmer — Grade 12A'}, {classId: 'eng', label: 'English — Grade 11B'}],
    additionalClasses: [{classId: 'eng', label: 'English — Grade 11B'}]};
}
async function flush() { while (timers.length) timers.shift()(); await new Promise(setImmediate); }
// v3.0 renders the Main Class as structured spans in .ngis-main-class-label
// (never a flat "Main Class: Department — Grade" string).
function mainBlock(html) {
  const match = html.match(/<div class="ngis-main-class-label[^"]*">([\s\S]*?)<\/div>/);
  return match ? match[1] : '';
}
(async () => {
  check('missing assignment never falls back to class or first enrollment', () => {
    assert.equal(api.label({class: '10A', enrollments: [{class: '11B'}]}), 'Main class not assigned');
  });
  check('Main Class precedes secondary expandable classes', () => {
    const html = api.html({id: 'opaque', ...summary()});
    assert.ok(html.indexOf('ngis-main-class-label') < html.indexOf('ngis-other-classes'));
    assert.ok(mainBlock(html).includes('Grade 12A') && mainBlock(html).includes('Khmer'));
    assert.ok(html.includes('class="ngis-oc-toggle"'));
    assert.ok(html.includes('Other Classes <span class="ngis-oc-count-wrap">'));
    assert.ok(!html.includes('<details'));
    assert.ok(!html.includes('Change Main Class'));
  });
  check('only server-authorized admins receive the editor', () => {
    assert.ok(api.html({id: 'opaque', ...summary()}, true).includes('Save Main Class'));
    assert.ok(!api.html({id: 'opaque', ...summary(), canChangeMainClass: false}, true).includes('<form>'));
  });
  check('names and labels are escaped', () => {
    const html = api.html({id: '"<script>', mainClassLabel: '<img onerror=bad>', additionalClasses: [{label:'<script>bad</script>'}]});
    assert.ok(!html.includes('<script>'));
    assert.ok(!html.includes('<img'));
  });
  check('academic context uses exact enrollment instead of Main', () => {
    assert.equal(api.contextLabel(summary(), 'eng'), 'English — Grade 11B');
    assert.equal(api.contextLabel(summary(), 'unknown'), 'Class enrollment unavailable');
  });
  nodes.push(node('opaque', true)); responseData = {opaque: summary()};
  events.DOMContentLoaded(); await flush();
  check('fresh authenticated batch data populates general identity', () => {
    assert.ok(mainBlock(nodes[0].innerHTML).includes('Grade 12A'));
    assert.ok(mainBlock(nodes[0].innerHTML).includes('Khmer'));
    assert.equal(requests[0].options.headers.Authorization, 'Bearer verified-session');
    assert.equal(requests[0].options.cache, 'no-store');
  });
  responseData = {opaque: summary('English — Grade 11B', 2)};
  events['window:storage']({key:'ngis_main_class_updated'}); await flush();
  check('another tab changing Main updates existing cards', () => assert.ok(mainBlock(nodes[0].innerHTML).includes('Grade 11B')));
  responseData = {opaque: summary('Khmer — Grade 12A', 1)};
  api.refresh(); await flush();
  check('late response cannot regress a newer revision', () => assert.equal(nodes[0]._mainClass.mainClassVersion, 2));
  responseData = {opaque: summary('Main class not assigned', 0, 'next-year')};
  api.refresh(); await flush();
  check('year rollover removes prior-year Main even with lower revision', () => {
    assert.equal(nodes[0]._mainClass.mainClassAcademicYearId, 'next-year');
    assert.ok(nodes[0].innerHTML.includes('Main class not assigned'));
  });
  responseData = {opaque: summary()}; api.refresh(); await flush();
  const currentNode = nodes[0], status = {textContent:''}, button = {disabled:false, blur() {}};
  // v3.0 editor is a .ngis-main-class-editor disclosure (button + collapse panel),
  // not a <details> element.
  const editorToggle = {setAttribute() {}};
  const editorPanel = {setAttribute() {}, removeAttribute() {}};
  const editor = {attrs:{}, setAttribute(k, v) { this.attrs[k] = v; },
    querySelector: selector => selector === ':scope > .ngis-oc-toggle' ? editorToggle :
      selector === ':scope > .ngis-oc-collapse' ? editorPanel : null};
  const form = {dataset:{}, elements:{classId:{value:'eng'},reason:{value:'Reviewed by administrator'}},
    closest: () => currentNode, querySelector: selector => selector === 'button[type="submit"]' ? button : status,
    setAttribute() {}, removeAttribute() {}};
  currentNode.querySelector = selector => selector === '.ngis-main-class-editor' ? editor : null;
  const event = {preventDefault() {}, target:{closest:()=>form}};
  saveResult = {ok:false,json:async()=>({error:{message:'The Main Class changed. Reload the student and try again.'}})};
  await events.submit(event);
  check('conflicts preserve input and never display success', () => {
    assert.ok(status.textContent.includes('Reload the student'));
    assert.equal(form.elements.reason.value,'Reviewed by administrator');
    assert.equal(toasts.length,0);
    assert.equal(button.disabled,false);
  });
  saveResult = {ok:true,json:async()=>({data:summary('English — Grade 11B',2)})};
  await events.submit(event);
  check('successful save carries current year, reason and revision', () => {
    const body = JSON.parse(requests.at(-1).options.body);
    assert.equal(body.academicYearId,'current'); assert.equal(body.version,1);
    assert.equal(body.reason,'Reviewed by administrator');
    assert.equal(toasts.length,1); assert.equal(editor.attrs['data-expanded'],'false');
    assert.ok(mainBlock(currentNode.innerHTML).includes('Grade 11B'));
  });
  console.log(checks + ' checks passed');
})().catch(error => { console.error(error); process.exitCode = 1; });
