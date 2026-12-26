const fs=require('fs');
const file=process.argv[2]||'assets/js/principal-zip-pages.js';
const s=fs.readFileSync(file,'utf8');
let d=0,inS=null,inC=null,bs=false,inLC=false,inBC=false,line=1;
for(let i=0;i<s.length;i++){
  const c=s[i],n=s[i+1];
  if(c==='\n'){line++;inLC=false;continue;}
  if(inLC)continue;
  if(inBC){ if(c==='*'&&n==='/'){inBC=false;i++;} continue; }
  if(inS){ if(bs){bs=false;continue;} if(c==='\\'){bs=true;continue;} if(c===inS){inS=null;} continue; }
  if(inC){ if(c==='\\'){i++;continue;} if(c===inC){inC=null;} continue; }
  if(c==='/'&&n==='/'){inLC=true;i++;continue;}
  if(c==='/'&&n==='*'){inBC=true;i++;continue;}
  if(c==="'"||c==='"'||c==='`'){inS=c;continue;}
  if(c==='{')d++;
  if(c==='}'){d--; if(d<0){console.log('extra } at line',line);break;} }
console.log('depth at end',d);
