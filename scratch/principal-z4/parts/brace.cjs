const fs=require('fs');
const s=fs.readFileSync(process.argv[2],'utf8');
let d=0,inS=null,bs=false,inLC=false,inBC=false,line=1;
const lines=s.split('\n');
let stack=[];
for(let i=0;i<s.length;i++){
  const c=s[i],n=s[i+1];
  if(c==='\n'){line++;inLC=false;continue;}
  if(inLC)continue;
  if(inBC){ if(c==='*'&&n==='/'){inBC=false;i++;} continue; }
  if(inS){ if(bs){bs=false;continue;} if(c==='\\'){bs=true;continue;} if(c===inS){inS=null;} continue; }
  if(c==='/'&&n==='/'){inLC=true;i++;continue;}
  if(c==='/'&&n==='*'){inBC=true;i++;continue;}
  if(c==='\''||c==='"'||c==='`'){inS=c;continue;}
  if(c==='{'){d++;stack.push(line);}
  if(c==='}'){d--;stack.pop();}
}
console.log('final depth',d,'unclosed at lines',stack.slice(-8).join(', '));
