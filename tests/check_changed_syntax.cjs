// Parse changed JS and inline scripts without executing application code.
const fs=require('node:fs'), path=require('node:path'), vm=require('node:vm');
const {execFileSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');
let files=execFileSync('git',['-c','diff.ignoreSubmodules=all','diff','--name-only','--ignore-submodules=all'],{cwd:root,encoding:'utf8'}).trim().split(/\r?\n/);
files.push('assets/js/lost-found-view.js','tests/probe_main_class_consumers.py');
let checks=0;
for(const file of new Set(files)){
 const target=path.join(root,file);if(!fs.existsSync(target))continue;
 const source=fs.readFileSync(target,'utf8');
 if(/\.(js|cjs)$/.test(file)){new vm.Script(source,{filename:file});checks++;}
 else if(file.endsWith('.html')){
  for(const match of source.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)){
   if(/\bsrc\s*=|type\s*=\s*["'](?:application\/ld\+json|application\/json|text\/template)/i.test(match[1]))continue;
   new vm.Script(match[2],{filename:file+' inline script'});checks++;
  }
 }
}
console.log(checks+' changed JavaScript/inline-script syntax checks passed.');
