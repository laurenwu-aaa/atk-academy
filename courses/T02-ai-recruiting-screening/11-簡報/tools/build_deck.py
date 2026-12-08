"""T02 簡報產生器：寫出 Slides 格式（project/deck.json、deck.css、slides/*.html），並可用 Playwright 匯出 1920×1080 PNG。
用法：python3 build_deck.py --out <dir> [--assets-map map.json]
  不給 map 時，圖片指向本機檔案（給本機預覽與匯出 PNG）；給 map（{"logo":"/_blob/..","P5":"/_blob/.."}）時寫成線上簡報用的網址。"""
import json,os,re,sys,argparse,datetime,html
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
SCRIPT=os.path.join(ROOT,'..','02-逐字稿','T02_逐字稿＋畫面腳本_v0.2.md')
M,ACC,BG,CARD,INK='#1F4E79','#F28C28','#F4F6FA','#DCE6F2','#1E2A38'
G={'A+':'#2E7D5B','A':'#2E7D5B','B+':'#2F6DB5','B':'#2F6DB5','C+':'#B07D00','C':'#B5473A'}
COURSE='用 AI 做招募'

def notes():
    d={}
    for line in open(SCRIPT,encoding='utf-8'):
        c=[x.strip() for x in line.split('|')]
        if len(c)>5 and re.match(r'^[0-9B]-',c[1]):
            m=re.match(r'^P(\d+[a-z]?)',c[3])
            if m: d.setdefault('P'+m.group(1),[]).append(c[4])
    return d

# ---------- 圖示 ----------
def svg(body,label,size=112): return f'<svg aria-label="{label}" width="{size}" height="{size}" viewBox="0 0 120 120">{body}</svg>'
I={
'battery':lambda m=M,a=ACC:svg(f'<rect x="18" y="38" width="76" height="44" rx="8" fill="none" stroke="{m}" stroke-width="7"/><rect x="96" y="50" width="8" height="20" rx="3" fill="{m}"/><rect x="27" y="47" width="18" height="26" rx="3" fill="{a}"/><rect x="49" y="47" width="18" height="26" rx="3" fill="{a}"/><rect x="71" y="47" width="15" height="26" rx="3" fill="{a}"/>','電池'),
'search':lambda m=M,a=ACC:svg(f'<rect x="20" y="14" width="62" height="82" rx="6" fill="#fff" stroke="{m}" stroke-width="5"/><line x1="32" y1="32" x2="70" y2="32" stroke="{m}" stroke-width="4" opacity=".35"/><rect x="30" y="44" width="42" height="9" rx="3" fill="{a}"/><line x1="32" y1="64" x2="66" y2="64" stroke="{m}" stroke-width="4" opacity=".35"/><circle cx="76" cy="74" r="20" fill="none" stroke="{m}" stroke-width="7"/><line x1="90" y1="88" x2="106" y2="104" stroke="{m}" stroke-width="9" stroke-linecap="round"/>','放大鏡'),
'table':lambda m=M,a=ACC:svg(f'<rect x="16" y="20" width="88" height="80" rx="8" fill="#fff" stroke="{m}" stroke-width="5"/><rect x="16" y="20" width="88" height="20" rx="8" fill="{m}"/><line x1="16" y1="60" x2="104" y2="60" stroke="{m}" stroke-width="3" opacity=".4"/><line x1="16" y1="80" x2="104" y2="80" stroke="{m}" stroke-width="3" opacity=".4"/><line x1="52" y1="40" x2="52" y2="100" stroke="{m}" stroke-width="3" opacity=".4"/><circle cx="80" cy="70" r="7" fill="{a}"/>','表格'),
'ruler':lambda m=M,a=ACC:svg(f'<rect x="10" y="44" width="100" height="32" rx="5" fill="#fff" stroke="{m}" stroke-width="5"/>'+''.join(f'<line x1="{x}" y1="44" x2="{x}" y2="{58 if i%2 else 64}" stroke="{m}" stroke-width="4"/>' for i,x in enumerate(range(24,100,12)))+f'<circle cx="96" cy="30" r="8" fill="{a}"/>','量尺'),
'warn':lambda m='#8893A0',a=ACC:svg(f'<path d="M60 14 L108 100 H12 Z" fill="none" stroke="{m}" stroke-width="7" stroke-linejoin="round"/><line x1="60" y1="46" x2="60" y2="72" stroke="{m}" stroke-width="8" stroke-linecap="round"/><circle cx="60" cy="86" r="5" fill="{m}"/>','警示'),
'pen':lambda m='#8893A0',a=ACC:svg(f'<path d="M30 90 L36 70 L84 22 L98 36 L50 84 Z" fill="none" stroke="{m}" stroke-width="6" stroke-linejoin="round"/><path d="M20 104 C40 96 60 108 100 98" fill="none" stroke="{m}" stroke-width="5" stroke-linecap="round"/>','簽名筆'),
'ruler_g':lambda:I['ruler']('#8893A0','#8893A0'),
'check':lambda m=M,a=ACC:svg(f'<rect x="16" y="16" width="88" height="88" rx="16" fill="#fff" stroke="{m}" stroke-width="6"/><path d="M36 62 L54 80 L86 42" fill="none" stroke="{a}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>','勾選'),
'q':lambda m=M,a=ACC:svg(f'<circle cx="60" cy="60" r="44" fill="#fff" stroke="{m}" stroke-width="6"/><path d="M44 48 C44 30 76 30 76 48 C76 60 60 60 60 72" fill="none" stroke="{a}" stroke-width="9" stroke-linecap="round"/><circle cx="60" cy="88" r="5" fill="{a}"/>','問號'),
'doc':lambda m=M,a=ACC:svg(f'<path d="M28 12 H74 L94 32 V108 H28 Z" fill="#fff" stroke="{m}" stroke-width="5" stroke-linejoin="round"/><path d="M74 12 V32 H94" fill="none" stroke="{m}" stroke-width="5"/><line x1="40" y1="52" x2="82" y2="52" stroke="{m}" stroke-width="4" opacity=".4"/><line x1="40" y1="68" x2="82" y2="68" stroke="{m}" stroke-width="4" opacity=".4"/><rect x="40" y="80" width="30" height="9" rx="3" fill="{a}"/>','文件'),
'xls':lambda m='#2E7D5B',a=ACC:svg(f'<rect x="22" y="12" width="76" height="96" rx="8" fill="#fff" stroke="{m}" stroke-width="5"/><rect x="34" y="30" width="52" height="40" fill="none" stroke="{m}" stroke-width="3"/><line x1="34" y1="44" x2="86" y2="44" stroke="{m}" stroke-width="3"/><line x1="34" y1="57" x2="86" y2="57" stroke="{m}" stroke-width="3"/><line x1="56" y1="30" x2="56" y2="70" stroke="{m}" stroke-width="3"/><text x="60" y="94" font-size="18" font-weight="700" fill="{m}" text-anchor="middle" font-family="sans-serif">=SUM</text>','試算表'),
'bot':lambda m=M,a=ACC:svg(f'<rect x="24" y="36" width="72" height="56" rx="14" fill="#fff" stroke="{m}" stroke-width="6"/><circle cx="46" cy="62" r="7" fill="{a}"/><circle cx="74" cy="62" r="7" fill="{a}"/><line x1="60" y1="20" x2="60" y2="36" stroke="{m}" stroke-width="6"/><circle cx="60" cy="16" r="6" fill="{m}"/><line x1="46" y1="80" x2="74" y2="80" stroke="{m}" stroke-width="5" stroke-linecap="round"/>','AI'),
'shield':lambda m=M,a=ACC:svg(f'<path d="M60 10 L100 26 V58 C100 84 82 102 60 110 C38 102 20 84 20 58 V26 Z" fill="#fff" stroke="{m}" stroke-width="6"/><path d="M42 60 L56 74 L80 46" fill="none" stroke="{a}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>','盾牌'),
'report':lambda m=M,a=ACC:svg(f'<rect x="26" y="10" width="68" height="100" rx="6" fill="#fff" stroke="{m}" stroke-width="5"/>'+''.join(f'<rect x="36" y="{y}" width="48" height="9" rx="3" fill="{a if i==2 else m}" opacity="{1 if i==2 else .3}"/>' for i,y in enumerate(range(22,100,14))),'一頁報告'),
'loop':lambda m=M,a=ACC:svg(f'<path d="M92 60 A32 32 0 1 1 60 28" fill="none" stroke="{m}" stroke-width="8" stroke-linecap="round"/><path d="M56 14 L72 28 L56 42" fill="none" stroke="{a}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>','循環'),
'lock':lambda m=M,a=ACC:svg(f'<rect x="24" y="52" width="72" height="56" rx="10" fill="#fff" stroke="{m}" stroke-width="6"/><path d="M40 52 V38 C40 14 80 14 80 38 V52" fill="none" stroke="{m}" stroke-width="6"/><circle cx="60" cy="78" r="8" fill="{a}"/>','鎖'),
'person':lambda m=M,a=ACC:svg(f'<circle cx="60" cy="40" r="22" fill="{m}" opacity=".35"/><path d="M18 108 Q20 66 60 64 Q100 66 102 108Z" fill="{m}" opacity=".35"/>','人物'),
'tag':lambda m='#8893A0',a=ACC:svg(f'<path d="M14 54 L54 14 H100 V60 L60 100 Z" fill="#fff" stroke="{m}" stroke-width="6" stroke-linejoin="round"/><circle cx="82" cy="32" r="8" fill="{m}"/><line x1="8" y1="104" x2="112" y2="16" stroke="#B5473A" stroke-width="8" stroke-linecap="round"/>','標籤'),
'chat':lambda m=M,a=ACC:svg(f'<path d="M14 20 H106 V82 H52 L30 102 V82 H14 Z" fill="#fff" stroke="{m}" stroke-width="6" stroke-linejoin="round"/><line x1="30" y1="42" x2="90" y2="42" stroke="{m}" stroke-width="5" opacity=".4"/><line x1="30" y1="60" x2="74" y2="60" stroke="{a}" stroke-width="5"/>','對話'),
}

# ---------- 組件 ----------
def e(s): return s  # 內容是我們自己寫的，保留 <b> 等標記
def head(lec,lt,title,note=''):
    n=f'<span class="flag">{note}</span>' if note else ''
    return f'<p class="tag"><span class="lec">{lec}</span>{lt}</p>\n<h2>{title}{n}</h2>'
def cards(items,grey=False):
    out=[]
    for i,(ic,t,d) in enumerate(items,1):
        out.append(f'<div class="card{" grey" if grey else ""}"><div class="ic">{I[ic]()}</div><p class="num">{i}</p><div class="tx"><h3>{t}</h3><p class="d">{d}</p></div></div>')
    return '<div class="cards">'+''.join(out)+'</div>'
def bullets(items,cls='pts'):
    return f'<div class="{cls}">'+''.join(f'<div class="pt"><p class="n">{i}</p><p>{t}</p></div>' for i,t in enumerate(items,1))+'</div>'
def statement(t): return f'<p class="stmt">{t}</p>'
def chip(g): return f'<span class="chip" style="background:{G[g]}">{g}</span>'

LEC={'0-1':'HR 正確使用 AI','1-1':'100 分怎麼分','1-2':'每一項怎麼給分','1-3':'80 分與等級','2-2':'去識別與抓錯','3-1':'一頁篩選報告','3-2':'結語','B':'加碼講座'}
S=[]  # (id, layout, lecture, body, img)
def add(i,lay,lec,body,img=None,cls=''): S.append((i,lay,lec,body,img,cls))

add('cover','A','',f'''<p class="eyebrow">ATK 學院｜Udemy 免費課</p>
<h1>用 AI 做招募</h1>
<p class="sub">從履歷篩選到面試評分</p>
<div class="kw"><span>百分制評分</span><span>AI 打分附證據</span><span>一頁報告給主管</span></div>
<p class="by">講師 Lola</p>''','cover','cover')

add('P1','B','0-1',head('0-1',LEC['0-1'],'AI 能幫你做的三件事')+cards([('battery','不會累','第 1 份和第 87 份，用同一套規則'),('search','會找證據','把履歷裡對應的那一句挑出來'),('table','會整理','表格、報告、面試追問題')]))
add('P2','B','0-1',head('0-1',LEC['0-1'],'AI 不能替你做的三件事')+cards([('ruler_g','決定標準','什麼人適合，只有你和主管知道'),('warn','保證正確','會看錯，也會「補」上沒寫的經歷'),('pen','替你負責','誰進面試，責任在人，不在 AI')],grey=True))
add('P3','A','0-1',head('0-1',LEC['0-1'],'個人帳號貼履歷 <span class="x">✕</span>')+'''<div class="leak"><p class="lk-h">整份履歷貼進個人 AI 帳號</p><p class="lk">姓名・電話・照片・出生年</p></div>'''+statement('問題不在用 AI，<br>而在<b>沒有規則</b>地用。'),'P3','hero')
add('P4','A','0-1',head('0-1',LEC['0-1'],'這門課的三步')+'<div class="steps">'+''.join(f'<div class="step"><div class="ic">{I[ic]()}</div><div><p class="st-l">{l}</p><h3>{t}</h3><p class="d">{d}</p></div></div>' for ic,l,t,d in [('ruler','第 1 課','打分數','一百分制，寫清楚每一分怎麼給'),('bot','第 2 課','教 AI 打分','每一分附履歷原文，並產生追問題'),('report','第 3 課','給主管報告','一頁報告，請主管決定')])+'</div>','P4','hero')
add('P5','A','0-1',head('0-1',LEC['0-1'],'案例：晴川貿易','虛構示意')+'<div class="facts"><p class="f"><b>42</b> 人的五金出口公司</p><p class="f">招一位「業務開發專員」</p><p class="f">一週收到 <b>87</b> 份履歷</p></div>','P5_晴川貿易','hero')
add('P5b','A','0-1',head('0-1',LEC['0-1'],'你會帶走的五份模板')+'<div class="files">'+''.join(f'<div class="file"><div class="ic">{I[ic]()}</div><p class="fl">{l}</p><h3>{t}</h3></div>' for ic,l,t in [('ruler','模板 A','百分制評分基準表'),('xls','Excel','評分計算表'),('bot','模板 B','AI 評分 prompt'),('shield','模板 C','去識別與檢查表'),('report','模板 D','一頁篩選報告')])+'</div><p class="note">每一講結束，用你自己公司的職缺做一次。</p>')

add('P6','B','1-1',head('1-1',LEC['1-1'],'晴川的職缺說明')+'<div class="row"><div class="jd"><p class="jd-h">業務開發專員｜晴川貿易（虛構）</p><ul><li>一年以上 B2B 業務經驗</li><li>英文書信流暢</li><li>熟悉 CRM</li><li>有五金或貿易經驗佳</li><li>會日文或西班牙文佳</li><li>有參展經驗佳</li></ul></div><img class="side" src="@@P6@@" alt="職缺頁面與放大鏡插圖"></div>'+'<p class="kick">這段文字，沒辦法直接拿來打分。</p>')
add('P7','B','1-1',head('1-1',LEC['1-1'],'必備 80＋加分 20＝100')+f'<div class="stack"><div class="sk m" style="flex:80"><p class="big">80</p><p>必備條件</p></div><div class="sk n" style="flex:20"><p class="big">20</p><p>加分</p></div></div><div class="two"><div><h3>必備</h3><p class="d">做好這份工作一定要有</p></div><div><h3>加分</h3><p class="d">有很好，沒有也可以</p></div></div><p class="note">比例可依職缺調整，例如 70／30。</p>')
W=[('M1','B2B 業務／客戶開發經驗',25,'m'),('M2','英文書信',20,'m'),('M3','客戶名單與跟進管理',15,'m'),('M4','主動開發的成果',20,'m'),('N1','五金／貿易產業經驗',5,'n'),('N2','第二外語',5,'n'),('N3','參展經驗',5,'n'),('N4','用過 AI 或自動化工具',5,'n')]
add('P8','B','1-1',head('1-1',LEC['1-1'],'晴川的評分項目與權重')+'<div class="bars">'+''.join(f'<div class="br"><p class="bk {c}">{k}</p><p class="bl">{l}</p><div class="bt"><div class="bf {c}" style="width:{w*16}px"></div></div><p class="bv">{w}</p></div>' for k,l,w,c in W)+'</div>')
add('P9','B','1-1',head('1-1',LEC['1-1'],'權重怎麼分')+'<div class="quote"><p>這一項做不好，<br>這份工作會不會失敗？</p></div><p class="d2">會失敗的，給得最重：「開發過企業客戶」給 25 分。</p><div class="ba"><p class="bef">熟悉 CRM</p><p class="arr">→</p><p class="aft">客戶名單與跟進管理</p></div><p class="note">要的是能力，不是會不會某一套軟體。</p>')
add('P9b','B','1-1',head('1-1',LEC['1-1'],'跟主管一起分 100 分')+'<div class="row"><img class="side l" src="@@P9b@@" alt="HR 與主管分配 100 枚硬幣插圖"><div class="col">'+bullets(['把 100 分交給主管，<b>3 分鐘</b>分完','主管會邊分邊說出真正在意的事','英文 30、開發 10？<br>這可能其實是<b>業務助理</b>的職缺'])+'</div></div>')
add('P10','B','1-1',head('1-1',LEC['1-1'],'找不到證據的條件，不放這裡')+'<div class="cols2"><div class="cc ok"><h3>✓ 履歷上看得到</h3><p>B2B 經驗年資</p><p>英文書信產出</p><p>開發成果數字</p><p class="to">→ 放進評分表</p></div><div class="cc no"><h3>？ 履歷上看不到</h3><p>抗壓性高</p><p>積極主動</p><p>團隊合作</p><p class="to">→ 留給面試</p></div></div>')
add('P10b','B','1-1',head('1-1',LEC['1-1'],'加分條件的陷阱')+f'<div class="row"><div class="lbls"><div class="lb">{I["tag"]()}<p>名校畢業</p></div><div class="lb">{I["tag"]()}<p>待過大公司</p></div><p class="d">聽起來像能力，其實只是<b>標籤</b>。</p></div><div class="col ask"><p class="q">問自己：<br>跟工作內容<b>直接相關</b>嗎？</p><p class="d">晴川的加分條件：<br>產業經驗・第二外語・參展・AI／自動化工具</p></div></div>')
add('P11','B','1-2',head('1-2',LEC['1-2'],'形容詞 vs 履歷證據')+'<div class="vs"><div class="v bad"><p class="vl">✕ 形容詞</p><p class="vt">「經驗豐富」</p><p class="d">每個人讀法都不一樣</p></div><p class="arr">→</p><div class="v good"><p class="vl">✓ 履歷證據</p><p class="vt">「兩年以上，自己獨立負責企業客戶」</p><p class="d">你、主管、AI 都落在同一格</p></div></div>')
add('P12','B','1-2',head('1-2',LEC['1-2'],'換算公式')+'<div class="formula"><p>得分 ＝ 給分 ÷ 5 × 權重</p></div><div class="ex"><p class="exl">例：M1 權重 25，給 4 分</p><p class="exv">4 ÷ 5 × 25 ＝ <b>20</b> 分</p></div><p class="note">不用自己算：評分計算表輸入 1～5 分，總分和等級自動跑出來。</p>')
add('P13','B','1-2',head('1-2',LEC['1-2'],'寫完描述，做兩個檢查')+cards([('check','兩個人看同一份','會不會給同一個分數？'),('check','拿最好的同事來測','他當年的履歷，會不會被打低？')])+'<p class="note">會被打低，是描述寫錯了，不是那位同事有問題。</p>')
GR=[('A+','95～100','幾乎完全符合'),('A','90～94','高度符合'),('B+','85～89','符合，有一兩項較弱'),('B','80～84','達到標準'),('C+','70～79','接近標準'),('C','69 以下','未達標準')]
add('P14','A','1-3',head('1-3',LEC['1-3'],'等級級距')+'<div class="ladder">'+''.join(f'<div class="rung{" th" if g=="B" else ""}">{chip(g)}<p class="rs">{s}</p><p class="rd">{d}</p>{"<p class=thl>建議門檻 80 分</p>" if g=="B" else ""}</div>' for g,s,d in GR)+'</div>')
ACT=[('A+','優先面試'),('A','優先面試'),('B+','面試，追問較弱的一兩項'),('B','安排面試'),('C+','灰色帶：HR 看過證據再決定'),('C','不建議面試，但由人確認')]
add('P15','A','1-3',head('1-3',LEC['1-3'],'每個等級的下一步')+'<div class="ladder act">'+''.join(f'<div class="rung">{chip(g)}<p class="ra">{a}</p></div>' for g,a in ACT)+'</div><p class="note">C 不能讓 AI 直接淘汰。</p>')
add('P15b','A','1-3',head('1-3',LEC['1-3'],'為什麼要用等級')+'<div class="bubbles"><div class="bub g"><p class="bw">只看分數</p><p class="bt2">「77 分和 81 分，差在哪？」</p></div><div class="bub b"><p class="bw">用等級</p><p class="bt2">「這位是 '+chip('B')+'，那位是 '+chip('C+')+'」</p></div></div>'+statement('HR 和主管講<b>同一種語言</b>，五分鐘就能對齊。'))
add('P16','A','1-3',head('1-3',LEC['1-3'],'保護規則')+'<div class="rule"><p>任何一項必備條件<br>只拿 <b class="one">1</b> 分</p><p class="arr2">↓</p><p>不論總分，<br><b>由人看過證據</b></p></div><p class="note">1 分＝履歷上找不到；找不到，可能是 AI 看漏了。</p>','P16','hero')
add('P16b','A','1-3',head('1-3',LEC['1-3'],'C 也要人看一眼')+'<div class="cols2"><div class="cc no"><h3>AI 的 1 分，可能只是沒看懂</h3><p>C03 職稱寫「展覽口譯」</p><p>→ 有些 AI 直接把 M1 打成 1 分</p></div><div class="cc ok"><h3>我們的做法</h3><p>C 的人不用每份細看</p><p>但<b>每一個 1 分</b>都看一眼證據</p></div></div>')
add('P17','B','1-3',head('1-3',LEC['1-3'],'門檻怎麼調')+'<div class="slider"><div class="sl"><p class="sv">75</p><p class="sd">很難招、投遞少</p></div><div class="sl on"><p class="sv">80</p><p class="sd">建議值（B）</p></div><div class="sl"><p class="sv">B+</p><p class="sd">投遞多，先面 85 以上</p></div></div><p class="d2">改法：計算表「等級」工作表，改最低分。</p><p class="note">門檻要在<b>開始篩選前</b>跟主管講好，不要看完履歷才改。</p>')
add('P17b','B','1-3',head('1-3',LEC['1-3'],'用過去的錄取者校正')+'<p class="d2">找 2～3 位最近錄取、表現不錯的同事，用他們當初的履歷打一次分。</p><div class="ppl">'+''.join(f'<div class="pp">{I["person"]()}<p class="pn">同事 {n}</p>{chip(g)}</div>' for n,g in [('甲','B+'),('乙','B'),('丙','C+')])+'</div><div class="two"><div><h3>都在 B 以上</h3><p class="d">門檻合理</p></div><div><h3>有人只拿 C+</h3><p class="d">先修那一項的描述，再談門檻</p></div></div>')
add('P18','B','2-2',head('2-2',LEC['2-2'],'去識別六步')+'<div class="row"><div class="col">'+'<div class="six">'+''.join(f'<p><span class="n6">{i}</span>{t}</p>' for i,t in enumerate(['姓名 → 代號','刪照片','刪出生年','刪性別','刪婚姻家庭','刪聯絡方式、學校名稱'],1))+'</div><p class="d">自傳裡提到這些的句子也要處理；代號對照表只留在公司內部。</p></div><img class="side" src="@@P18@@" alt="遮蔽個資的履歷插圖"></div>')
add('P19','B','2-2',head('2-2',LEC['2-2'],'錯法一：被關鍵字騙')+'<div class="row"><div class="cv"><p class="cv-h">C02 履歷片段（虛構示意）</p><p class="cv-l">技能</p><p class="hl">B2B・CRM・English</p><p class="cv-l">經歷</p><p class="rb">3C 門市銷售人員（2 年）</p></div><div class="col"><div class="sc"><p class="scl">沒有規則二</p><p class="scv">M1 <b>4</b> 分</p></div><div class="sc on"><p class="scl">有規則二：技能欄不算證據</p><p class="scv">M1 <b>1</b> 分</p></div><p class="d">總分 23，'+chip('C')+'</p></div></div>')
add('P20','B','2-2',head('2-2',LEC['2-2'],'錯法二：被職稱騙')+'<div class="vs"><div class="v bad"><p class="vl">職稱</p><p class="vt">「展覽口譯」</p><p class="d">看起來不像業務</p></div><p class="arr">≠</p><div class="v good"><p class="vl">做的事</p><p class="vt">協助 B2B 洽談、<br>把展會名片轉成 9 家固定客戶</p><p class="d">C03（虛構示意）</p></div></div><p class="kick">抓法：每一個 1 分，都看一眼證據。</p>')
add('P20b','B','2-2',head('2-2',LEC['2-2'],'每一批也要整體檢查')+cards([('table','比例差很多嗎？','B 以上比例和過去人工篩選差很多 → 隨機抽 5 份重看'),('search','理由裡有不該出現的字？','出現年齡、家庭、空窗 → 那一份重評')]))
add('P21','A','2-2',head('2-2',LEC['2-2'],'貼履歷前，先問三題')+bullets(['這個工具在公司的<b>核准清單</b>裡嗎？','用的是<b>企業帳號</b>，還是個人帳號？','對話紀錄<b>保存多久</b>、誰能刪除？'])+'<p class="note">答不出來，就先不要貼。細節請跟 IT 和法務確認。</p>','P21','hero')
add('P21b','A','2-2',head('2-2',LEC['2-2'],'打錯分，要改哪裡？')+'<div class="tree"><div class="tr"><p class="tq">只有一份沒照規則<br>（例如沒附引號）</p><p class="arr">→</p><p class="ta">重跑那一份</p></div><div class="tr"><p class="tq">很多份在同一項打不準</p><p class="arr">→</p><p class="ta">修評分描述（模板 A）</p></div></div>'+statement('先修<b>標準</b>，再修 prompt。'))
SIX=['摘要','篩選數字','建議面試名單','灰色帶說明','AI 使用說明','請主管決定的事']
add('P22','A','3-1',head('3-1',LEC['3-1'],'一頁報告，固定六段')+'<div class="six6">'+''.join(f'<p class="s6"><span class="n6">{i}</span>{t}</p>' for i,t in enumerate(SIX,1))+'</div><p class="note">主管通常只有五分鐘：一頁、看得出重點、知道要決定什麼。</p>','P22','hero')
add('P22b','B','3-1',head('3-1',LEC['3-1'],'主管最常問的三個問題')+'<div class="qa">'+''.join(f'<div class="qr"><p class="qq">「{q}」</p><p class="qn">→ 第 {n} 段</p><p class="qs">{s}</p></div>' for q,n,s in [('分數低，為什麼要面試？','4','灰色帶說明'),('AI 評的可靠嗎？','5','AI 使用說明'),('其他 80 幾份呢？','2','篩選數字')])+'</div><p class="note">三題都先寫在報告裡，會議就會很快。</p>')
add('P23','A','3-1',head('3-1',LEC['3-1'],'交出去之前')+'<div class="facts"><p class="f">HR <b>逐行</b>核對數字和引號</p></div>'+statement('這是 <b>HR 的報告</b>，<br>不是 AI 的報告。')+'<p class="note">AI 幫你寫得更快，但署名的人是你。</p>','P23','hero')
add('P23b','A','3-1',head('3-1',LEC['3-1'],'面試後，回頭校正')+bullets(['A 的人，面試表現真的比較好嗎？','C+ 拉進來的人，表現如何？','某一項分數高的人都不理想？→ 修那一項的描述'])+'<p class="note">每招一次人，評分基準就更準一點。</p>','P23b','hero')
add('P24','A','3-2',head('3-2',LEC['3-2'],'今天就能做的三件事')+'<div class="todo">'+''.join(f'<div class="td">{I["check"]()}<p>{t}</p></div>' for t in ['挑一個正在招的職缺，填好評分基準表，請主管確認','用評分 prompt 跑三份履歷，抽查引號','把招募 AI 使用守則（模板 E）交給法務看'])+'</div>','P24','hero')
add('P25','A','B',head('加碼',LEC['B'],'想在公司導入？')+'<div class="offers"><div class="of"><p class="ol">完整版課程</p><h3>面試評分・結構化面試・評分校準</h3><p class="d">陸續推出</p></div><div class="of"><p class="ol">預約</p><h3>「AI 導入討論會議」</h3><p class="d">釐清工具、資料和權限怎麼管</p></div></div><p class="note">相關連結放在這一講的說明裡。</p>','P25','hero')

CSS=f'''section{{background:{BG};padding:96px 128px 160px 152px;font-family:"Noto Sans TC","Noto Sans CJK TC",sans-serif;color:{INK};position:relative;overflow:hidden;box-sizing:border-box}}
section .bar{{position:absolute;left:0;top:0;width:24px;height:1080px;background:{M}}}
section .hero-img{{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover}}
section .logo{{position:absolute;right:48px;top:36px;width:137px;height:150px;object-fit:contain}}
section .ft{{position:absolute;left:152px;bottom:64px;width:1200px;font-size:24px;color:#7A8594;margin:0}}
section .tag{{font-size:28px;font-weight:700;color:{M};margin:0 0 8px}}
section .tag .lec{{background:{ACC};color:#fff;border-radius:8px;padding:2px 14px;margin-right:14px}}
section h2{{font-size:64px;font-weight:900;color:{M};margin:0 0 48px;line-height:1.2}}
section h2 .flag{{font-size:28px;font-weight:700;color:#B5473A;border:3px solid #B5473A;background:#fff;border-radius:8px;padding:2px 12px;margin-left:20px;vertical-align:middle}}
section h2 .x{{color:#C62828}}
section h3{{font-size:40px;font-weight:700;color:{M};margin:0}}
section p{{margin:0}}
section .d{{font-size:32px;line-height:1.45;margin-top:6px}}
section .d2{{font-size:34px;line-height:1.5;margin-bottom:28px}}
section .note{{font-size:30px;color:#4A5868;margin-top:36px;line-height:1.5}}
section .kick{{font-size:40px;font-weight:700;color:{ACC};margin-top:40px}}
section b{{color:{ACC}}}
section .body{{position:relative}}
section.b .body{{width:1200px}}
section.hero .body{{width:820px}}
section .chip{{display:inline-block;color:#fff;font-weight:900;font-size:36px;border-radius:10px;padding:0 16px;min-width:84px;text-align:center}}
.cards{{display:flex;flex-direction:column;gap:28px}}
.card{{display:flex;align-items:center;gap:32px;background:#fff;border-radius:22px;padding:24px 36px;border-left:12px solid {M};box-shadow:0 6px 20px rgba(30,42,56,.08)}}
.card .ic{{width:120px;height:120px;background:{CARD};border-radius:20px;display:flex;align-items:center;justify-content:center;flex:none}}
.card .num{{font-size:64px;font-weight:900;color:{ACC};width:56px}}
.card.grey{{border-left-color:#8893A0}} .card.grey .ic{{background:#E6E9EE}} .card.grey .num{{color:#8893A0}} .card.grey h3{{color:#4A5868}}
.leak{{background:#fff;border:4px solid #C62828;border-radius:20px;padding:28px 36px;margin-bottom:48px}}
.leak .lk-h{{font-size:32px;color:#4A5868}} .leak .lk{{font-size:44px;font-weight:700;color:#C62828;margin-top:8px}}
.stmt{{font-size:52px;font-weight:900;color:{M};line-height:1.35;margin-top:24px}}
.steps{{display:flex;flex-direction:column;gap:24px}}
.step{{display:flex;gap:28px;align-items:center;background:#fffffff2;border-radius:20px;padding:20px 32px;border-left:12px solid {ACC}}}
.step .ic{{flex:none}} .st-l{{font-size:26px;color:{ACC};font-weight:700}}
.facts{{display:flex;flex-direction:column;gap:30px}}
.facts .f{{font-size:42px;background:#fffffff2;border-radius:18px;padding:22px 34px;border-left:12px solid {M}}}
.facts .f b{{font-size:64px;font-weight:900;margin-right:8px}}
.files{{display:flex;gap:28px;margin-top:24px}}
.file{{flex:1;background:#fff;border-radius:22px;padding:36px 24px;display:flex;flex-direction:column;align-items:center;text-align:center;gap:14px;border-top:10px solid {M}}}
.file .fl{{font-size:26px;color:{ACC};font-weight:700}} .file h3{{font-size:34px}}
.row{{display:flex;gap:40px;align-items:center}}
.col{{flex:1;display:flex;flex-direction:column;gap:20px}}
.side{{width:440px;height:330px;object-fit:cover;border-radius:22px;flex:none}}
.jd{{flex:1;background:#fff;border-radius:20px;padding:28px 36px;border:3px solid {CARD}}}
.jd .jd-h{{font-size:30px;font-weight:700;color:{M};margin-bottom:10px}}
.jd ul{{margin:0;padding-left:36px}} .jd li{{font-size:32px;line-height:1.6}}
.stack{{display:flex;height:180px;border-radius:20px;overflow:hidden;margin-bottom:36px}}
.sk{{display:flex;flex-direction:column;justify-content:center;padding:0 32px;color:#fff;font-size:30px}}
.sk .big{{font-size:72px;font-weight:900;line-height:1}} .sk.m{{background:{M}}} .sk.n{{background:{ACC}}}
.two{{display:flex;gap:28px}} .two>div{{flex:1;background:#fff;border-radius:18px;padding:24px 32px}}
.bars{{display:flex;flex-direction:column;gap:14px}}
.br{{display:flex;align-items:center;gap:20px}}
.bk{{width:76px;font-size:30px;font-weight:900;color:#fff;border-radius:8px;text-align:center}} .bk.m{{background:{M}}} .bk.n{{background:{ACC}}}
.bl{{width:440px;font-size:30px}} .bt{{width:420px}} .bf{{height:40px;border-radius:8px}} .bf.m{{background:{M}}} .bf.n{{background:{ACC}}}
.bv{{font-size:34px;font-weight:900;color:{M};width:60px}}
.quote{{background:#fff;border-left:12px solid {ACC};border-radius:20px;padding:28px 40px;margin-bottom:24px}}
.quote p{{font-size:48px;font-weight:900;color:{M};line-height:1.35}}
.ba{{display:flex;align-items:center;gap:24px;margin-top:12px}}
.bef{{font-size:36px;color:#8893A0;text-decoration:line-through;background:#fff;border-radius:14px;padding:14px 26px}}
.aft{{font-size:36px;font-weight:700;color:#fff;background:{M};border-radius:14px;padding:14px 26px}}
.arr{{font-size:56px;font-weight:900;color:{ACC}}}
.pts{{display:flex;flex-direction:column;gap:22px}}
.pt{{display:flex;gap:24px;align-items:center;background:#fffffff2;border-radius:18px;padding:20px 30px}}
.pt .n{{font-size:48px;font-weight:900;color:{ACC};width:44px;flex:none}} .pt p{{font-size:36px;line-height:1.4}}
.cols2{{display:flex;gap:32px}}
.cc{{flex:1;background:#fff;border-radius:22px;padding:32px 40px;display:flex;flex-direction:column;gap:14px}}
.cc p{{font-size:34px}} .cc.ok{{border-top:12px solid {M}}} .cc.no{{border-top:12px solid {ACC}}} .cc.no h3{{color:#9A5A12}}
.cc .to{{font-weight:700;color:{ACC};margin-top:10px}}
.lbls{{flex:1;display:flex;flex-direction:column;gap:18px}}
.lb{{display:flex;align-items:center;gap:20px;background:#fff;border-radius:18px;padding:14px 24px}} .lb p{{font-size:38px;color:#8893A0;text-decoration:line-through}}
.ask .q{{font-size:44px;font-weight:900;color:{M};line-height:1.35}}
.vs{{display:flex;align-items:center;gap:28px}}
.v{{flex:1;border-radius:22px;padding:32px 36px;background:#fff}}
.v.bad{{border:4px solid #C9D0D8}} .v.good{{border:4px solid {M}}}
.vl{{font-size:28px;font-weight:700;color:#8893A0}} .v.good .vl{{color:{M}}}
.vt{{font-size:40px;font-weight:700;line-height:1.35;margin-top:10px}} .v.bad .vt{{color:#8893A0}}
.formula{{background:{M};border-radius:22px;padding:36px 44px;margin-bottom:32px}} .formula p{{font-size:60px;font-weight:900;color:#fff}}
.ex{{background:#fff;border-radius:20px;padding:26px 40px;border-left:12px solid {ACC}}}
.exl{{font-size:32px;color:#4A5868}} .exv{{font-size:48px;font-weight:700;margin-top:8px}}
.ladder{{display:flex;flex-direction:column;gap:12px;width:1300px}}
.rung{{display:flex;align-items:center;gap:32px;background:#fff;border-radius:16px;padding:12px 28px}}
.rung.th{{outline:5px solid {ACC}}}
.rs{{font-size:38px;font-weight:900;color:{M};width:220px}} .rd{{font-size:34px;flex:1}} .ra{{font-size:36px}}
.thl{{font-size:28px;font-weight:700;color:#fff;background:{ACC};border-radius:10px;padding:4px 16px}}
.bubbles{{display:flex;gap:40px;margin-bottom:24px}}
.bub{{flex:1;border-radius:28px;padding:32px 40px;background:#fff}} .bub.g{{border:4px solid #C9D0D8}} .bub.b{{border:4px solid {M}}}
.bw{{font-size:28px;color:#8893A0;font-weight:700}} .bt2{{font-size:44px;font-weight:700;margin-top:12px;line-height:1.5}}
.rule{{background:#fffffff2;border-radius:24px;padding:32px 44px;border-left:12px solid {M}}}
.rule p{{font-size:44px;font-weight:700;line-height:1.35}} .rule .one{{display:inline-block;color:#fff;background:#C62828;border-radius:50%;width:72px;text-align:center}}
.arr2{{color:{ACC}}}
.slider{{display:flex;gap:20px;margin-bottom:28px}}
.sl{{flex:1;background:#fff;border-radius:20px;padding:24px;text-align:center;border:4px solid {CARD}}} .sl.on{{border-color:{ACC}}}
.sv{{font-size:72px;font-weight:900;color:{M}}} .sd{{font-size:28px}}
.ppl{{display:flex;gap:28px;margin-bottom:28px}}
.pp{{flex:1;background:#fff;border-radius:20px;padding:20px;display:flex;flex-direction:column;align-items:center;gap:10px}} .pn{{font-size:30px}}
.six{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
.six p,.six6 p{{font-size:34px;background:#fff;border-radius:14px;padding:14px 20px}}
.n6{{display:inline-block;width:48px;height:48px;line-height:48px;text-align:center;border-radius:50%;background:{M};color:#fff;font-weight:900;margin-right:14px;font-size:28px}}
.six6{{display:flex;flex-direction:column;gap:14px}}
.cv{{flex:1;background:#fff;border-radius:18px;padding:28px 36px;border:3px dashed #9AA6B4}}
.cv-h{{font-size:26px;color:#7A8594;margin-bottom:12px}} .cv-l{{font-size:28px;font-weight:700;color:{M};margin-top:12px}}
.hl{{font-size:36px;background:#FFE7A8;display:inline-block;padding:4px 12px;margin-top:6px}}
.rb{{font-size:36px;border:4px solid #C62828;display:inline-block;padding:4px 12px;margin-top:6px}}
.sc{{background:#fff;border-radius:16px;padding:18px 28px;border:4px solid #C9D0D8}} .sc.on{{border-color:{M}}}
.scl{{font-size:28px;color:#4A5868}} .scv{{font-size:44px;font-weight:700}}
.tree{{display:flex;flex-direction:column;gap:24px;margin-bottom:12px;width:1300px}}
.tr{{display:flex;align-items:center;gap:28px}}
.tq{{flex:1;font-size:36px;background:#fff;border-radius:18px;padding:22px 30px;line-height:1.35}}
.ta{{flex:1;font-size:38px;font-weight:700;color:#fff;background:{M};border-radius:18px;padding:22px 30px}}
.qa{{display:flex;flex-direction:column;gap:18px}}
.qr{{display:flex;align-items:center;gap:24px;background:#fff;border-radius:18px;padding:18px 30px}}
.qq{{flex:1;font-size:36px;font-weight:700}} .qn{{font-size:34px;font-weight:900;color:{ACC};width:150px}} .qs{{font-size:32px;color:{M};width:240px}}
.todo{{display:flex;flex-direction:column;gap:24px}}
.td{{display:flex;align-items:center;gap:28px;background:#fffffff2;border-radius:20px;padding:20px 30px}} .td p{{font-size:38px;line-height:1.4}}
.offers{{display:flex;flex-direction:column;gap:24px}}
.of{{background:#fffffff2;border-radius:22px;padding:28px 36px;border-left:12px solid {M}}} .ol{{font-size:28px;color:{ACC};font-weight:700}}

/* 動畫：進場（標題、插圖、清單依序浮現）＋逐步顯示（fragment，講到哪一點才出現） */
@keyframes rise{{from{{opacity:0;transform:translateY(28px)}}}}
@keyframes fadein{{from{{opacity:0}}}}
@keyframes pop{{from{{opacity:0;transform:scale(.85)}}}}
section .tag{{animation:rise .5s ease-out both}}
section h2,section.cover h1{{animation:rise .6s ease-out .1s both}}
section .hero-img{{animation:fadein .9s ease-out both}}
section .side{{animation:pop .6s ease-out .3s both}}
section .ladder .rung,section .bars .br,section .six p,section .ppl .pp,section .stack .sk{{animation:rise .5s ease-out both}}
section .ladder .rung:nth-child(1),section .bars .br:nth-child(1),section .six p:nth-child(1),section .ppl .pp:nth-child(1),section .stack .sk:nth-child(1){{animation-delay:0.35s}}
section .ladder .rung:nth-child(2),section .bars .br:nth-child(2),section .six p:nth-child(2),section .ppl .pp:nth-child(2),section .stack .sk:nth-child(2){{animation-delay:0.45s}}
section .ladder .rung:nth-child(3),section .bars .br:nth-child(3),section .six p:nth-child(3),section .ppl .pp:nth-child(3),section .stack .sk:nth-child(3){{animation-delay:0.55s}}
section .ladder .rung:nth-child(4),section .bars .br:nth-child(4),section .six p:nth-child(4),section .ppl .pp:nth-child(4),section .stack .sk:nth-child(4){{animation-delay:0.65s}}
section .ladder .rung:nth-child(5),section .bars .br:nth-child(5),section .six p:nth-child(5),section .ppl .pp:nth-child(5),section .stack .sk:nth-child(5){{animation-delay:0.75s}}
section .ladder .rung:nth-child(6),section .bars .br:nth-child(6),section .six p:nth-child(6),section .ppl .pp:nth-child(6),section .stack .sk:nth-child(6){{animation-delay:0.85s}}
section .ladder .rung:nth-child(7),section .bars .br:nth-child(7),section .six p:nth-child(7),section .ppl .pp:nth-child(7),section .stack .sk:nth-child(7){{animation-delay:0.95s}}
section .ladder .rung:nth-child(8),section .bars .br:nth-child(8),section .six p:nth-child(8),section .ppl .pp:nth-child(8),section .stack .sk:nth-child(8){{animation-delay:1.05s}}
section.cover .sub,section.cover .kw,section.cover .by{{animation:rise .6s ease-out .4s both}}
section .fragment{{opacity:0;transform:translateY(28px);transition:opacity .5s ease-out,transform .5s ease-out}}
section .fragment.visible{{opacity:1;transform:none}}
section.cover{{padding:180px 128px 160px 152px}}
.cover .eyebrow{{font-size:34px;font-weight:700;color:{ACC}}}
.cover h1{{font-size:120px;font-weight:900;color:{M};margin:16px 0 8px;line-height:1.1}}
.cover .sub{{font-size:56px;font-weight:700;color:{INK}}}
.cover .kw{{display:flex;gap:16px;margin-top:48px}} .cover .kw span{{font-size:32px;font-weight:700;color:#fff;background:{M};border-radius:12px;padding:8px 20px}}
.cover .by{{font-size:36px;color:#4A5868;margin-top:64px}}
'''

FRAG={'P1':['card'],'P2':['card grey'],'P3':['stmt'],'P4':['step'],'P5':['f'],'P5b':['file'],'P9':['ba'],'P9b':['pt'],
 'P10':['cc ok','cc no'],'P10b':['col ask'],'P11':['v good'],'P12':['ex'],'P13':['card'],'P15b':['bub b','stmt'],'P17':['sl','sl on'],
 'P19':['sc on'],'P20':['v good','kick'],'P20b':['card'],'P21':['pt'],'P21b':['tr','stmt'],'P22':['s6'],'P22b':['qr'],
 'P23':['stmt'],'P23b':['pt'],'P24':['td'],'P25':['of']}
def build(out,amap=None):
    N=notes()
    loc=lambda k: os.path.relpath(os.path.join(ROOT,'assets','ai_images',k+'.jpg'),out) if not amap else amap[k]
    logo=amap['logo'] if amap else os.path.relpath(os.path.join(ROOT,'assets','ATK_logo_紫字.png'),out)
    os.makedirs(os.path.join(out,'project','slides'),exist_ok=True)
    order=[]
    for i,(sid,lay,lec,body,img,cls) in enumerate(S,1):
        order.append(sid)
        body=re.sub(r'@@(\w+)@@',lambda m:loc(m.group(1)),body)
        for c in FRAG.get(sid,[]): body=body.replace(f'class="{c}"',f'class="{c} fragment"')
        classes=' '.join(x for x in [ 'b' if lay=='B' else 'a', cls] if x)
        hero=f'<img class="hero-img" src="{loc(img)}" alt="AI 生成插圖">\n' if img else ''
        bar='' if sid=='cover' else '<div class="bar"></div>\n'
        ft='' if sid=='cover' else f'<p class="ft">{sid}｜{COURSE}｜講師 Lola</p>\n'
        nt=' '.join(N.get(sid,[]))[:3900]
        aside=f'<aside>{html.escape(nt)}</aside>\n' if nt else ''
        h=f'<section id="{sid}" class="{classes}" data-transition="fade">\n{hero}{bar}<img class="logo" src="{logo}" alt="ATK 學院 AI Token King 標誌">\n<div class="body">\n{body}\n</div>\n{ft}{aside}</section>\n'
        open(os.path.join(out,'project','slides',sid+'.html'),'w',encoding='utf-8').write(h)
    open(os.path.join(out,'project','deck.css'),'w',encoding='utf-8').write(CSS)
    deck={"v":5,"createdOnFiles":{"v":1,"at":datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')},"lists":"css","format":{"v":1,"shared":["project/deck.css"]},
          "title":"T02 用 AI 做招募｜30 分鐘免費課簡報","order":order,"cover":"cover",
          "sections":{"s0":{"description":"開場：HR 正確使用 AI","start":"cover"},"s1":{"description":"第 1 課：打分數","start":"P6"},"s2":{"description":"第 2 課：去識別與抓出 AI 打錯分","start":"P18"},"s3":{"description":"第 3 課：一頁報告給主管","start":"P22"},"s4":{"description":"結語與加碼","start":"P24"}},
          "faces":{"noto-sans-tc":{"family":"Noto Sans TC","href":"https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;700;900&display=swap"}},"designSystems":[]}
    open(os.path.join(out,'project','deck.json'),'w',encoding='utf-8').write(json.dumps(deck,ensure_ascii=False,indent=1))
    # 本機預覽頁
    secs=''.join(open(os.path.join(out,'project','slides',s+'.html'),encoding='utf-8').read() for s in order)
    open(os.path.join(out,'preview.html'),'w',encoding='utf-8').write(f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>body{{margin:0}}section{{width:1920px;height:1080px}}aside{{display:none}}*{{animation:none!important;transition:none!important}}{CSS}</style></head><body>{secs}</body></html>')
    return order
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--out',required=True); ap.add_argument('--assets-map')
    a=ap.parse_args(); amap=json.load(open(a.assets_map)) if a.assets_map else None
    print(len(build(a.out,amap)),'slides')
