const { chromium } = require('playwright'); const fs=require('fs');
const b64=f=>fs.readFileSync(f).toString('base64');
const LOGO='data:image/png;base64,'+b64('../assets/ATK_logo_紫字.png'), IMG='data:image/jpeg;base64,'+b64('../assets/ai_images/P5_晴川貿易.jpg');
const html=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>*{margin:0;box-sizing:border-box}
body{width:1920px;height:1080px;background:#F4F6FA url(${IMG}) right center/cover no-repeat;font-family:'Noto Sans CJK TC';color:#1E2A38;position:relative;overflow:hidden}
.bar{position:absolute;left:0;top:0;width:24px;height:100%;background:#1F4E79}
.tag{position:absolute;left:110px;top:80px;font-size:28px;color:#1F4E79;font-weight:700}.tag span{background:#F28C28;color:#fff;border-radius:8px;padding:2px 14px;margin-right:14px}
h1{position:absolute;left:110px;top:136px;font-size:64px;font-weight:900;color:#1F4E79}
.note{display:inline-block;font-size:26px;background:#fff;color:#B5473A;border:2px solid #B5473A;border-radius:8px;padding:2px 12px;margin-left:16px;vertical-align:middle}
.facts{position:absolute;left:110px;top:330px;display:flex;flex-direction:column;gap:34px}
.f{font-size:40px;background:#fffffff0;border-radius:18px;padding:22px 34px;border-left:12px solid #1F4E79;width:700px}
.f b{color:#F28C28;font-size:64px;margin-right:12px}
.logo{position:absolute;right:48px;top:36px;height:150px}.pg{position:absolute;left:110px;bottom:40px;font-size:22px;color:#8893a0}
</style></head><body><div class="bar"></div><img class="logo" src="${LOGO}">
<div class="tag"><span>0-1</span>HR 正確使用 AI</div><h1>案例：晴川貿易<span class="note">虛構示意</span></h1>
<div class="facts"><div class="f"><b>42</b>人的五金出口公司</div><div class="f">招一位「業務開發專員」</div><div class="f">一週收到 <b>87</b> 份履歷</div></div>
<div class="pg">P5｜用 AI 做招募｜講師 Lola｜插圖：AI 生成</div></body></html>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});await p.setContent(html);await p.waitForTimeout(400);await p.screenshot({path:'P5_AI插圖示意.png'});await b.close();})();
