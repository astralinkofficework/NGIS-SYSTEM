// Validate actual shared navigation objects and route targets; no rendered-page claims.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'assets/js/layout.js'), 'utf8');
let checks = 0;
function check(ok, label) { assert.ok(ok, label); checks++; console.log('PASS ' + label); }
function readObject(name) {
  const match = source.match(new RegExp('const ' + name + ' = (\\{[\\s\\S]*?\\n  \\});'));
  assert.ok(match, name + ' must be provided by the shared layout');
  return vm.runInNewContext('(' + match[1] + ')');
}
function hrefs(value) {
  if (!value || typeof value !== 'object') return [];
  return [value.href, ...Object.values(value).flatMap(hrefs)].filter(Boolean);
}
const allowed = {admin: ['admin', 'shared'], teacher: ['teacher', 'shared'], student: ['student', 'shared'],
  principal: ['principal', 'shared'], superadmin: ['admin', 'shared'], staff: ['admin', 'principal', 'shared']};
const sidebar = readObject('NAV'), mobile = readObject('MOB_NAV_TABS');
for (const [name, config] of [['sidebar', sidebar], ['mobile', mobile]]) {
  for (const [role, navigation] of Object.entries(config)) {
    const urls = hrefs(navigation);
    const missing = urls.filter(url => !fs.existsSync(path.join(root, url.split(/[?#]/)[0])));
    check(missing.length === 0, `${role} ${name} links resolve to existing files: ${missing.join(', ')}`);
    check(urls.every(url => !url.startsWith('pages/') || allowed[role].includes(url.split('/')[1])), `${role} ${name} links remain in the permitted portal directories`);
    check(urls.every(url => !/attendance|student-chat|group-chat|pages\/messaging\//.test(url)), `${role} ${name} excludes retired modules`);
  }
}
const start = source.indexOf('function getRoleActiveTab(');
const end = source.indexOf('function buildBottomNav(', start);
const getActive = source.slice(start, end);
for (const [role, tabs] of Object.entries(mobile)) {
  check(new Set(tabs.map(t => t.id)).size === tabs.length, `${role} mobile tab IDs are unique`);
  for (const tab of tabs) {
    const url = new URL(tab.href, 'https://ngis.test/');
    const current = vm.runInNewContext(getActive + '\ngetRoleActiveTab(role, active);', {role, active: tab.id, window: {location: {pathname: url.pathname}}});
    check(current === tab.id, `${role} ${tab.label} target selects its own mobile tab (${current})`);
  }
}
const detail = vm.runInNewContext(getActive + '\ngetRoleActiveTab("teacher", "roster");', {window: {location: {pathname: '/pages/teacher/teacher-student-profile.html'}}});
check(detail === 'classes', 'Teacher student profile inherits the Classes tab');
console.log(`${checks} portal navigation checks passed.`);
