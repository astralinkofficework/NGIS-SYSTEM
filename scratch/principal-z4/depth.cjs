const fs=require('fs');
const src=fs.readFileSync(process.argv[2],'utf8').split(/\r?\n/);
let d=0;
for(let i=0;i<src.length;i++){
  const l=src[i];let q=null,esc=false,code='';
  for(let j=0;j<l.length;j++){const c=l[j];if(q){code+=' ';if(esc){esc=false;continue;}if(c==='\\'){esc=true;continue;}if(c===q)q=null;continue;}if(c==='"'||c==="'"||c==='`'){q=c;code+=' ';continue;}if(c==='/'&&l[j+1]==='/')break;if(c==='/'&&l[j+1]==='*'){const e=l.indexOf('*/',j+2);if(e<0)break;j=e+1;continue;}code+=c;if(c==='{')d++;if(c==='}')d--;}
  console.log(String(i+1).padStart(4),String(d).padStart(3),l.trim().slice(0,90));
}
