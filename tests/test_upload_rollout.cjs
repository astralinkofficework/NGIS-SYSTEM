// Guard global wiring and discover upload consumers, without server writes.
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const root = path.resolve(__dirname, '..');
const read = file => fs.readFileSync(path.join(root, file), 'utf8');
function walk(dir) { return fs.readdirSync(dir, {withFileTypes:true}).flatMap(e => e.isDirectory() ? walk(path.join(dir,e.name)) : [path.join(dir,e.name)]); }
let checks = 0;
function check(value, label) { assert.ok(value,label); checks++; console.log('PASS '+label); }
const layout = read('assets/js/layout.js'), router = read('assets/js/ngis-router.js');
check(layout.includes('"assets/js/upload-feedback.js"'), 'Shared layout loads the live upload observer');
check(/uploadCss\.setAttribute\("data-ngis-shell", ""\)/.test(layout) && layout.includes('assets/css/upload-feedback.css'), 'Upload stylesheet survives portal navigation');
check(router.includes('low.indexOf("assets/js/upload-feedback.js") !== -1'), 'Router retains the shared upload observer');
check(!layout.includes('upload-feedback-design') && !router.includes('upload-feedback-design'), 'Simulated preview code remains isolated');
const sources = [...walk(path.join(root,'assets/js')), ...walk(path.join(root,'pages'))].filter(p => p.endsWith('.js') && !path.basename(p).startsWith('upload-feedback'));
const uploadSources = sources.filter(p => /new FormData\(|new XMLHttpRequest\(|avatarBase64:/.test(fs.readFileSync(p,'utf8')));
const consumers = walk(path.join(root,'pages')).filter(p => p.endsWith('.html')).filter(p => {
  const s=fs.readFileSync(p,'utf8');
  return /new FormData\(|new XMLHttpRequest\(/.test(s) || uploadSources.some(js => s.includes(path.basename(js))) || s.includes('ngis-register.js') || p.endsWith('admin-news.html');
});
check(consumers.length >= 20, 'Discovery covers existing upload and registration consumers');
for (const page of consumers) check(fs.readFileSync(page,'utf8').includes('layout.js'), path.relative(root,page)+' uses the shared shell');
console.log(`${checks} upload rollout checks passed (${consumers.length} consumer pages, ${uploadSources.length} request/form source files).`);
