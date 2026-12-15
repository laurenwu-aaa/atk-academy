# -*- coding: utf-8 -*-
import json,csv,re,os
import opencc
cc=opencc.OpenCC('s2t')
plan={r['name']:r for r in json.load(open('plan_all.json'))}
from plan_all_lib import words
rep=list(csv.DictReader(open('../full/work/錄音剪接版_剪接報告.csv',encoding='utf-8-sig')))
FIX=[('核準','核准'),('爲','為'),('在這邊省的','在這邊篩的'),('直缺','職缺'),('直學','職缺'),('職學','職缺'),('秦川','晴川'),('第一刻','第一課'),('去世別','去識別'),('模反','模板'),('履地','履歷'),('面世','面試'),('逐航','逐行'),('述航','逐行'),('刪選','篩選'),('投地','投遞'),('平感覺','憑感覺'),('面試史','面試時'),('全眾','權重'),('參長','參展'),('五精','五金'),('武精','五金'),('經驗家','經驗加'),('CIM','CRM'),('門師','門市'),('口役','口譯'),('穿口','窗口'),('批發視窗','批發窗口'),('初塞','初篩'),('空穿起','空窗期'),('田徑計算表','填進計算表'),('經理寫到','經歷寫到'),('營收站','營收佔'),('佔幣','佔比'),('一次類推','以此類推'),('集聚','級距'),('打D','打低'),('隻有','只有'),('英文加','英文佳'),('AＢ','A'),('第05','C05'),('有AI推論','由 AI 推論'),('再講同一種','在講同一種'),('對話師','對話式'),('眼睛其實已經開始滑','眼睛已經開始花'),('一樣使用','一樣適用'),('prom ','prompt '),('prom還','prompt 還'),('prom。','prompt。'),('BtoB','B2B'),('專案','項目'),('除於','除以'),('乘於','乘以'),('A加','A+'),('B加','B+'),('C加','C+'),('Hello','Hello'),('誒','欸'),('瞭','了'),('裡面','裡面'),('竟然不建議','既然不建議'),('直升寫','職稱寫'),('資訊','資訊'),('復刻','複核'),('姓別','性別'),('喔','喔'),('沒有規則的用','沒有規則地用')]
CN='零一二三四五六七八九'
def cnum(n):
    n=int(n)
    if n<10: return CN[n]
    if n<100: t,u=divmod(n,10); return ('' if t==1 else CN[t])+'十'+(CN[u] if u else '')
    if n==100: return '一百'
    return str(n)
LIANG='年位題項個份種段家條分'
def nums(s):
    # keep codes like C01 M1 A1 3C B2B, 2-1
    def rep(m):
        pre=s[max(0,m.start()-1):m.start()]; post=s[m.end():m.end()+1]
        if re.match(r'[A-Za-z]',pre) or re.match(r'[A-Za-z]',post): return m.group(0)
        v=m.group(0); c=cnum(v)
        if v=='2' and post and post in LIANG: c='兩'
        return c
    return re.sub(r'\d+',rep,s)
def space(s):
    s=re.sub(r'([一-鿿])([A-Za-z0-9+])',r'\1 \2',s)
    s=re.sub(r'([A-Za-z0-9+])([一-鿿])',r'\1 \2',s)
    return re.sub(r' +',' ',s).strip()
def clean(t):
    t=t.replace('\ufffd',' ').replace('M1BtoB','M1 B2B').replace('M1B2B','M1 B2B')
    for a,b in FIX: t=t.replace(a,b)
    t=re.sub(r'(?<!但)其實','',t)
    t=re.sub(r'[，。,.!！：:；;「」\"\']','',t)
    t=t.replace('?','？')
    t=nums(t)
    return space(t)
allw=[];lines=[]
PUN=re.compile(r'[，。,.!！？?：；]$')
CONN=('所以','那','然後','因為','但','而','如果','還有','再來','第','像是','例如','就是','也','不過','可是','另外','最後','當','我們','你')
AFTER=('的時候','的話','之後','以後','呢','嗎','了')
def L(s): return len(s)
def clean2(t):
    t=re.sub(r'(?<=[A-Za-z0-9+])[，。,](?=[A-Za-z0-9])',' ',t)
    return clean(t)
import jieba,logging
jieba.setLogLevel(logging.WARNING)
for wd in ['晴川','評分基準表','評分計算表','去識別','灰色地帶','提示注入','一頁報告','B2B','prompt','再來','這個','加分條件','必備條件','最後是']: jieba.add_word(wd)
def split_phrase(ws):
    raw=''.join(w['word'] for w in ws)
    bset=set();p=0
    for tok in jieba.cut(raw): p+=len(tok); bset.add(p)
    txt=clean2(''.join(w['word'] for w in ws))
    if L(txt)<=19: return [txt]
    best=None
    for k in range(1,len(ws)):
        a=clean2(''.join(w['word'] for w in ws[:k])); b=clean2(''.join(w['word'] for w in ws[k:]))
        if L(a)<4 or L(b)<4: continue
        off=len(''.join(w['word'] for w in ws[:k]))
        if off not in bset: continue
        gap=ws[k]['start']-ws[k-1]['end']
        sc=gap*10 - abs(L(a)-L(b))*0.15
        if b.startswith(CONN) and not re.match(r'^那[一二三四五六七八九兩]',b): sc+=2
        if a.endswith(AFTER): sc+=1.5
        if re.match(r'^(M\d|C\d\d|規則|再來|這個|加分|第[一二三四五六]|我們)',b): sc+=2.5
        if re.search(r'(這個|再來|還有|以及|跟|和|的|是|M\d|規則[一二三四五六七八])$',a): sc-=4
        if PUN.search(ws[k-1]['word']): sc+=3
        if re.search(r'[A-Za-z0-9]$',ws[k-1]['word'].strip()) and re.match(r'[A-Za-z0-9]',ws[k]['word'].strip()): sc-=10
        if best is None or sc>best[0]: best=(sc,k)
    if best is None: return [txt]
    k=best[1]
    return split_phrase(ws[:k])+split_phrase(ws[k:])
for r in rep:
    n=os.path.basename(r['錄影'])[:-4]; i=float(r['起']); o=float(r['迄']); pos=float(r['在剪接版的開始(秒)'])
    ws=[w for w in words(n) if w['start']>=i-0.05 and w['end']<=o+0.05]
    for w in ws: allw.append(dict(word=nums(w['word']) if not re.search(r'[A-Za-z]',w['word']) else w['word'],start=round(w['start']-i+pos,3),end=round(w['end']-i+pos,3)))
    # phrases: break at gap>=0.25 or punctuation
    ph=[];cur=[]
    for k,w in enumerate(ws):
        cur.append(w); nxt=ws[k+1] if k+1<len(ws) else None
        gap=(nxt['start']-w['end']) if nxt else 9
        if nxt is None or gap>=0.25 or PUN.search(w['word']):
            ph.append(cur); cur=[]
    # merge tiny phrases forward when short gap
    merged=[]
    for p in ph:
        t=clean2(''.join(w['word'] for w in p))
        if merged:
            prev=merged[-1]; pt=clean2(''.join(w['word'] for w in prev))
            g=p[0]['start']-prev[-1]['end']
            if (L(pt)<5 and not re.match(r'^第[一二三四五六七八]',pt) or L(t)<3) and L(pt)+L(t)<=17 and g<0.8 and not pt.endswith('？') or (pt.endswith('、') and L(pt)+L(t)<=19):
                merged[-1]=prev+p; continue
        merged.append(p)
    for p in merged:
        for x in split_phrase(p):
            if L(x): lines.append(x)
json.dump({'segments':[{'start':allw[0]['start'],'end':allw[-1]['end'],'text':'','words':allw}]},open('../full/work/錄音剪接版_words.json','w'),ensure_ascii=False)
out=[]
carry=''
for l in lines:
    l=(carry+' '+l).strip() if carry and not l.startswith(carry) else l
    carry=''
    m=re.search(r'(第[一二三四五六七八]課?|規則[一二三四五六七八]|再來最後一點|最後)$',l)
    if m and L(l)>L(m.group(1)):
        carry=m.group(1); l=l[:m.start()].strip()
    out.append(l)
if carry: out.append(carry)
out2=[]
for l in out:
    if L(l)<=19: out2.append(l); continue
    m=re.match(r'^(第[一二三四五六七八]課?|規則[一二三四五六七八])\s*(.*)$',l)
    if m: out2+= [m.group(1),m.group(2)]
    else: out2.append(l)
out=out2
open('../full/字幕校對稿.txt','w').write('\n'.join(x for x in out if x)+'\n')
print(len([x for x in out if x]),'lines; max',max(L(x) for x in out if x))
