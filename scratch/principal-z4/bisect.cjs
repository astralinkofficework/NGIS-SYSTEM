const fs=require('fs');const lines=fs.readFileSync(process.argv[2],'utf8').split('\n');
const {execSync}=require('child_process');
for(let n=2;n<=lines.length;n++){
  const code='(function(){\n'+lines.slice(0,n).join('\n')+'\n});';
  fs.writeFileSync('scratch/principal-z4/tmp_chk.js',code);
  try{execSync('node --check scratch/principal-z4/tmp_chk.js',{stdio:'pipe'});}
  catch(e){ const msg=String(e.stderr||'').split('\n').slice(0,4).join(' | '); console.log('first fail at line',n, '::', lines[n-1].trim().slice(0,90),'::',msg.replace(/C:[^ ]*tmp_chk.js/g,'').slice(0,160)); break; }
}
