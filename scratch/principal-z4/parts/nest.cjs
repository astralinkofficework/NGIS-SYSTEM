const fs=require('fs');
const s=fs.readFileSync(process.argv[2],'utf8');
let d=0,inS=null,bs=false,inLC=false,inBC=false,line=1;
let prev2=-1,prev1=-1;
const out=[];
for(let i=0;i<=s.length;i++){
  const c=s[i],n=s[i+1];
  if(c==='\n'||i===s.length){ line++; inLC=false; 
    if(process.argv[3]){ out.push([line-1,prev2,prev1,d]); }
    prev2=prev1; prev1=d; continue; }
  if(inLC)continue;
  if(inBC){ if(c==='*'&&n==='/'){inBC=false;i++;} continue; }
  if(inS){ if(bs){bs=false;continue;} if(c==='\\'){bs=true;continue;} if(c===inS){inS=null;} continue; }
  if(c==='/'&&n==='/'){inLC=true;i++;continue;}
  if(c==='/'&&n==='*'){inBC=true;i++;continue;}
  if(c==='\''||c==='"'||c==='`'){inS=c;continue;}
  if(c==='{')d++;
  if(c==='}')d--;
}
if(process.argv[3]){
  const rows=out; let prev=0;
  for(const [ln,before,after,cur] of rows){
    if(cur<prev){ console.log('line',ln,'depth dropped to',cur); }
    prev=cur;
  }
}
console.log('total depth', d);
