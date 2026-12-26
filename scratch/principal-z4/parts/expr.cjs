// Tokenize roughly and find any "/" that's not division, comment, or regex-literal start.
const fs=require('fs');
const s=fs.readFileSync(process.argv[2],'utf8');
let i=0,line=1;
const state={inS:null,bs:false,inBC:false,inLC:false,inRE:false,cls:null};
function adv(c){ if(c==='\n') line++; }
let prev='';
while(i<s.length){
  const c=s[i], n=s[i+1];
  if(state.inLC){ if(c==='\n'){state.inLC=false;line++;} i++; continue; }
  if(state.inBC){ if(c==='*'&&n==='/'){state.inBC=false;i+=2;continue;} if(c==='\n')line++; i++; continue; }
  if(state.inS){ if(state.bs){state.bs=false;i++;continue;} if(c==='\\'){state.bs=true;i++;continue;} if(c===state.inS){state.inS=null;} i++; continue; }
  if(state.inRE){ if(state.bs){state.bs=false;i++;continue;} if(c==='\\'){state.bs=true;i++;continue;} if(c==='[')state.cls='['; else if(c===']')state.cls=null; else if(c==='/'&&!state.cls){state.inRE=false; while(i+1<s.length&&/[a-z]/i.test(s[i+1]))i++;} i++; continue; }
  if(c==='/'&&n==='/'){state.inLC=true;i+=2;continue;}
  if(c==='/'&&n==='*'){state.inBC=true;i+=2;continue;}
  if(c==='/'){
    // regex start if previous significant char is an operator/punct
    let j=i-1; while(j>=0&&/\s/.test(s[j]))j--;
    const pj=j>=0?s[j]:'';
    if('=(:,!&|?+-{;['.includes(pj)||j<0){ state.inRE=true; i++; continue; }
    else { console.log('DIVISION at line',line,'ctx:',s.slice(Math.max(0,i-25),i+15).replace(/\n/g,' ')); i++; continue; }
  }
  if(c==='\''||c==='"'||c==='`'){state.inS=c;i++;continue;}
  if(c==='\n')line++;
  i++;
}
