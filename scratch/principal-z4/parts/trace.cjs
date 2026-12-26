const fs=require('fs');
const s=fs.readFileSync(process.argv[2],'utf8');
const lo=+process.argv[3], hi=+process.argv[4];
let d=0,inS=null,bs=false,inLC=false,inBC=false,line=1;
for(let i=0;i<s.length;i++){
  const c=s[i],n=s[i+1];
  if(c==='\n'){line++;inLC=false; if(line>=lo&&line<=hi)console.log(line,'depth',d); continue;}
  if(inLC)continue;
  if(inBC){ if(c==='*'&&n==='/'){inBC=false;i++;} continue; }
  if(inS){ if(bs){bs=false;continue;} if(c==='\\'){bs=true;continue;} if(c===inS){inS=null;} continue; }
  if(c==='/'&&n==='/'){inLC=true;i++;continue;}
  if(c==='/'&&n==='*'){inBC=true;i++;continue;}
  if(c==='\''||c==='"'||c==='`'){inS=c;continue;}
  if(c==='{')d++;
  if(c==='}')d--;
}
