// 用法：node render_png.js <preview.html> <png 輸出資料夾>
const { chromium } = require('playwright'); const path=require('path'); const fs=require('fs');
(async()=>{const [src,out]=process.argv.slice(2); fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1920,height:1080}});
await p.goto('file://'+path.resolve(src)); await p.waitForTimeout(800);
const ids=await p.$$eval('section',s=>s.map(x=>x.id));
for(const id of ids){const el=await p.$('#'+id); await el.screenshot({path:path.join(out,id+'.png')});}
await b.close(); console.log(ids.length,'png');})();
