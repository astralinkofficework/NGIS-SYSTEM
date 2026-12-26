const fs=require('fs');
const src=fs.readFileSync(process.argv[2],'utf8').split(/\r?\n/);
let depth=0;
for(let i=0;i<src.length;i++){
  const line=src[i];
  const before=depth;
  let inS=null, esc=false;
  for(let j=0;j<line.length;j++){
    const c=line[j];
    if(inS){ if(esc){esc=false;continue;} if(c==='\\'){esc=true;continue;} if(c===inS) inS=null; continue;}
    if(c==='"'||c==="'"||c==='`'){inS=c;continue;}
    if(c==='/'&&line[j+1]==='/')break;
    if(c==='{')depth++;
    if(c==='}')depth--;
  }
  if(process.argv[3]&&depth<0){console.log('NEG at line',i+1,'before',before,':',line.trim().slice(0,160));break;}
}
console.log('final',depth);
