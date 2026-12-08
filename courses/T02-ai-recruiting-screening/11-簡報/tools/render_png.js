// 用法：node render_png.js <preview.html> <png 輸出資料夾>
// 每頁輸出 <id>.png（全部顯示）；有逐步顯示（fragment）的頁面另外輸出 <id>_s0.png…<id>_sN.png（第 k 張＝前 k 個已出現），給影片合成用。
const { chromium } = require('playwright'); const path=require('path'); const fs=require('fs');
(async()=>{const [src,out]=process.argv.slice(2); fs.mkdirSync(out,{recursive:true});
for(const f of fs.readdirSync(out)) if(/_s\d+\.png$/.test(f)) fs.unlinkSync(path.join(out,f));
const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1920,height:1080}});
await p.goto('file://'+path.resolve(src)); await p.waitForTimeout(800);
const ids=await p.$$eval('section',s=>s.map(x=>x.id)); let steps=0;
for(const id of ids){const el=await p.$('#'+id);
  const n=await p.$eval('#'+id,s=>s.querySelectorAll('.fragment').length);
  const show=k=>p.$eval('#'+id,(s,k)=>s.querySelectorAll('.fragment').forEach((f,i)=>f.classList.toggle('visible',i<k)),k);
  for(let k=0;k<=n&&n>0;k++){await show(k); await el.screenshot({path:path.join(out,`${id}_s${k}.png`)}); steps++;}
  await show(n); await el.screenshot({path:path.join(out,id+'.png')});}
await b.close(); console.log(ids.length,'slides,',steps,'step images');})();
