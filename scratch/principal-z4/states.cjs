const fs=require('fs');const {execSync}=require('child_process');
const lines=fs.readFileSync(process.argv[2],'utf8').split('\n');
const tmp='scratch/principal-z4/tmp_chk.js';
function parses(code){fs.writeFileSync(tmp,code);try{execSync('node --check '+tmp,{stdio:'pipe'});return true;}catch(e){return false;}}
let prev='i';
for(let n=2;n<=lines.length;n++){
  let st='';
  for(let k=0;k<=4;k++){ if(parses(lines.slice(0,n).join('\n')+'\n'+'}'.repeat(k)+'\n;') ){ st=k; break; } }
  if(st==='') st='X';
  if(st!==prev){ console.log('transition at line',n,'state',st,'prev',prev,'::',lines[n-2].trim().slice(0,100)); prev=st; }
}
console.log('end state',prev);
