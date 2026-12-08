const { chromium } = require('playwright');
const fs=require('fs');const LOGO='data:image/png;base64,'+fs.readFileSync('../assets/ATK_logo_紫字.png').toString('base64');
const P = {
  A:{name:'① 深海藍＋暖橘', main:'#1F4E79', acc:'#F28C28', bg:'#F4F6FA', card:'#DCE6F2'},
  B:{name:'② 青綠＋珊瑚',   main:'#0F6E6E', acc:'#FF7A59', bg:'#F5F8F7', card:'#D8EDEA'},
  C:{name:'③ 靛藍＋金黃',   main:'#3D3A8C', acc:'#F5B700', bg:'#F6F5FB', card:'#E3E1F3'},
};
const icon = {
 battery:(m,a)=>`<svg viewBox="0 0 120 120"><rect x="18" y="38" width="76" height="44" rx="8" fill="none" stroke="${m}" stroke-width="7"/><rect x="96" y="50" width="8" height="20" rx="3" fill="${m}"/><rect x="27" y="47" width="18" height="26" rx="3" fill="${a}"/><rect x="49" y="47" width="18" height="26" rx="3" fill="${a}"/><rect x="71" y="47" width="15" height="26" rx="3" fill="${a}"/></svg>`,
 search:(m,a)=>`<svg viewBox="0 0 120 120"><rect x="20" y="14" width="62" height="82" rx="6" fill="#fff" stroke="${m}" stroke-width="5"/><line x1="32" y1="32" x2="70" y2="32" stroke="${m}" stroke-width="4" opacity=".35"/><rect x="30" y="44" width="42" height="9" rx="3" fill="${a}"/><line x1="32" y1="64" x2="66" y2="64" stroke="${m}" stroke-width="4" opacity=".35"/><circle cx="76" cy="74" r="20" fill="none" stroke="${m}" stroke-width="7"/><line x1="90" y1="88" x2="106" y2="104" stroke="${m}" stroke-width="9" stroke-linecap="round"/></svg>`,
 table:(m,a)=>`<svg viewBox="0 0 120 120"><rect x="16" y="20" width="88" height="80" rx="8" fill="#fff" stroke="${m}" stroke-width="5"/><rect x="16" y="20" width="88" height="20" rx="8" fill="${m}"/><line x1="16" y1="60" x2="104" y2="60" stroke="${m}" stroke-width="3" opacity=".4"/><line x1="16" y1="80" x2="104" y2="80" stroke="${m}" stroke-width="3" opacity=".4"/><line x1="52" y1="40" x2="52" y2="100" stroke="${m}" stroke-width="3" opacity=".4"/><circle cx="80" cy="70" r="7" fill="${a}"/></svg>`,
};
const html = p => `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{margin:0;box-sizing:border-box} body{width:1920px;height:1080px;background:${p.bg};font-family:'Noto Sans CJK TC',sans-serif;color:#1E2A38;position:relative;overflow:hidden}
.bar{position:absolute;left:0;top:0;width:24px;height:100%;background:${p.main}}
.tag{position:absolute;left:110px;top:80px;font-size:28px;color:${p.main};font-weight:700;letter-spacing:2px}
.tag span{display:inline-block;background:${p.acc};color:#fff;border-radius:8px;padding:2px 14px;margin-right:14px}
h1{position:absolute;left:110px;top:136px;font-size:64px;font-weight:900;color:${p.main}}
.cards{position:absolute;left:110px;top:300px;width:1180px;display:flex;flex-direction:column;gap:30px}
.c{display:flex;align-items:center;gap:34px;background:#fff;border-radius:22px;padding:26px 36px;box-shadow:0 6px 20px rgba(30,42,56,.08);border-left:12px solid ${p.main}}
.c svg{width:120px;height:120px;flex:none;background:${p.card};border-radius:20px}
.n{font-size:64px;font-weight:900;color:${p.acc};width:60px}
.t{font-size:44px;font-weight:700;color:${p.main}} .d{font-size:32px;margin-top:6px}
.av{position:absolute;right:40px;bottom:40px;width:480px;height:680px;border:4px dashed ${p.main};border-radius:28px;opacity:.55;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;padding-bottom:40px;font-size:28px;color:${p.main}}
.av svg{width:300px;margin-bottom:24px}
.pal{position:absolute;right:40px;top:40px;display:flex;gap:10px;font-size:20px;align-items:center;color:#556}
.sw{width:44px;height:44px;border-radius:8px;border:1px solid #0002}
.logo{position:absolute;right:48px;top:36px;height:150px}
.pg{position:absolute;left:110px;bottom:40px;font-size:22px;color:#8893a0}
</style></head><body><div class="bar"></div>
<img class="logo" src="${LOGO}">
<div class="tag"><span>0-1</span>HR 正確使用 AI</div>
<h1>AI 能幫你做的三件事</h1>
<div class="cards">
 <div class="c">${icon.battery(p.main,p.acc)}<div class="n">1</div><div><div class="t">不會累</div><div class="d">第 1 份和第 87 份，用同一套規則</div></div></div>
 <div class="c">${icon.search(p.main,p.acc)}<div class="n">2</div><div><div class="t">會找證據</div><div class="d">把履歷裡對應的那一句挑出來</div></div></div>
 <div class="c">${icon.table(p.main,p.acc)}<div class="n">3</div><div><div class="t">會整理</div><div class="d">表格、報告、面試追問題</div></div></div>
</div>
<div class="av"><svg viewBox="0 0 100 110"><circle cx="50" cy="32" r="22" fill="${p.main}" opacity=".35"/><path d="M8 108 Q10 62 50 60 Q90 62 92 108Z" fill="${p.main}" opacity=".35"/></svg>虛擬人物位置（子母畫面）</div>
<div class="pg">P1｜用 AI 做招募｜講師 Lola</div>
</body></html>`;
(async()=>{const b=await chromium.launch();const pg=await b.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:1});
for(const k of ['A']){await pg.setContent(html(P[k]));await pg.waitForTimeout(300);await pg.screenshot({path:`P1_定稿示意.png`});}
await b.close();})();
