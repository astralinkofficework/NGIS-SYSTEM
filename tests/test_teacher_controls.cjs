// Exercise the actual Teacher normalizer without requests or school data writes.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
let checks=0,role='teacher';
function check(value,label){assert.ok(value,label);checks++;console.log('PASS '+label);}
function control(tag='INPUT',type='text',options={}){
  const attrs={type,...options.attrs},classes=new Set(options.classes||[]);
  return {tagName:tag,nodeType:1,value:'Entered value',required:true,disabled:false,
    classList:{add:c=>classes.add(c),contains:c=>classes.has(c)},classes,
    getAttribute:k=>attrs[k]||null,hasAttribute:k=>Object.hasOwn(attrs,k),
    closest(selector){
      if(selector.startsWith('main,'))return options.owner===false?null:{};
      if(selector.startsWith('#sidebar,'))return options.protected?{}:null;
      if(selector.startsWith('.ngis-search,'))return options.searchShell?{}:null;
      return null;
    },
    matches(selector){if(selector==='input, select, textarea')return true;return options.search||false;},querySelectorAll:()=>[]};
}
const plain=control(),select=control('SELECT','',{classes:['ks-select']}),textarea=control('TEXTAREA');
const excluded=[control('INPUT','search'),control('INPUT','checkbox'),control('INPUT','file'),control('INPUT','hidden'),control('INPUT','radio'),control('INPUT','text',{protected:true}),control('INPUT','text',{owner:false}),control('INPUT','text',{searchShell:true}),control('INPUT','text',{attrs:{'data-tp-control-skip':''}}),control('INPUT','text',{attrs:{placeholder:'Search students'}})];
let all=[plain,select,textarea,...excluded];
function wrap(){
  const title={},heading={children:[],appendChild(child){this.children.push(child);if(child.parentNode)child.parentNode.children=child.parentNode.children.filter(c=>c!==child);child.parentNode=this;}};
  return {nodeType:1,querySelector:s=>s==='.tp-page-title'?title:s==='.tp-page-heading'?heading:null,title,heading};
}
const document={readyState:'loading',body:{getAttribute:key=>key==='data-role'?role:null},querySelectorAll:()=>all,addEventListener(){},createElement:wrap,title:'NGIS - Roster'};
const window={location:{pathname:'/pages/teacher/teacher-roster.html'},HERO_CONFIG:{title:'Student Roster'},PAGE:{}};
let source=fs.readFileSync('assets/js/teacher-portal.js','utf8');
source=source.replace('  window.NGISTeacherPortal = {','  window.__normalizeHeader = normalizeLegacyHeader;\n  window.NGISTeacherPortal = {');
vm.runInNewContext(source,{window,document,console,Array,setTimeout,clearTimeout});
window.NGISTeacherPortal.normalizeControls(document);
check(plain.classes.has('tp-input')&&select.classes.has('tp-select')&&textarea.classes.has('tp-textarea'),'Text, select and textarea controls inherit the shared Teacher variants');
check(select.classes.has('ks-select'),'Existing module classes are retained');
check(excluded.every(el=>!el.classes.has('tp-input')),'Search, shell controls, special inputs and explicit opt-outs remain under their owners');
check(plain.value==='Entered value'&&plain.required&&!plain.disabled,'Normalization preserves entered values, validation and disabled state');
const inserted=control();window.NGISTeacherPortal.normalizeControls(inserted);
check(inserted.classes.has('tp-input'),'A dynamically inserted control can normalize as the subtree root');
role='principal';const outsider=control();all=[outsider];window.NGISTeacherPortal.normalizeControls(document);
check(!outsider.classes.size,'An explicit non-Teacher role is never normalized, even on a stale Teacher pathname');role='teacher';
function legacy(contextual,action){
  const parent={children:[],classList:{contains:()=>false},id:'existing-header',querySelector:()=>action?{}:null};
  const host={replaceChild(next,old){this.next=next;this.old=old;}};parent.parentNode=host;
  const context={id:contextual?'currentAcademicYear':'',textContent:contextual?'Academic Year 2026–2027':'A generic explanatory paragraph',tagName:'P',parentNode:parent,hasAttribute:()=>false,remove(){this.removed=true;}};
  const h1={id:'liveHeading',parentElement:parent,parentNode:parent,nextElementSibling:context,querySelector:()=>null,cloneNode:()=>({textContent:'Student Roster',querySelectorAll:()=>[]})};
  parent.children=[h1,context];parent.replaceChild=(next,old)=>{parent.replacement=next;};
  const result=window.__normalizeHeader({},h1);return {result,context,parent,host};
}
let header=legacy(true,false);
check(header.result.title.id==='liveHeading','Header normalization preserves live heading IDs');
check(header.result.heading.children[0]===header.context&&!header.context.removed,'Academic context keeps its original DOM node and listeners');
check(header.result.id==='existing-header','Replacing a legacy header preserves its wrapper ID');
header=legacy(false,true);
check(header.context.removed&&header.parent.replacement===header.result,'Generic header copy is removed while existing header actions remain in place');
check(!source.includes("(meta.subtitle ? '<p class=\"tp-page-subtitle\""),'Automatic headers do not invent descriptive filler');
console.log(`${checks} Teacher control/header behavior checks passed.`);
