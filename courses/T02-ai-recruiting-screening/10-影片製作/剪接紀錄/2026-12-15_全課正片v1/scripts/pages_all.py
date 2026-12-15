import json,csv,re,os
CN='零一二三四五六七八九'
def cnum(n):
    n=int(n)
    if n<10: return CN[n]
    if n<100:
        t,u=divmod(n,10); return ('' if t==1 else CN[t])+'十'+(CN[u] if u else '')
    return '一百' if n==100 else str(n)
plan={r['name']:r for r in json.load(open('plan_all.json'))}
rep=list(csv.DictReader(open('../full/work/錄音剪接版_剪接報告.csv',encoding='utf-8-sig')))
cfg={r['段號']:r for r in csv.DictReader(open(os.path.expanduser('~/atk-academy/courses/T02-ai-recruiting-screening/10-影片製作/T02_頁面配置表_v1.csv'),encoding='utf-8-sig'))}
PNG=os.path.expanduser('~/atk-academy/courses/T02-ai-recruiting-screening/11-簡報/png')
frags=json.load(open('frags.json'))
frags['P1'][2]='3 會整理 表格、報告、面試追問題'; frags['P4'][2]='第 3 課 給主管報告 一頁報告，請主管決定'
frags['P5b'][4]='模板 D 一頁篩選報告 模板 E 使用守則'; frags['P20b'][1]='2 理由出現年齡、家庭、空窗 → 重評'
def srt(p):
    out=[]
    for b in open(p).read().strip().split('\n\n'):
        l=b.split('\n'); a,c=l[1].split(' --> ')
        f=lambda x:int(x[:2])*3600+int(x[3:5])*60+float(x[6:].replace(',','.'))
        out.append((f(a),f(c),l[2]))
    return out
cues=srt('../full/正片.srt')
def grams(s): s=re.sub(r'[^\w]','',s); return {s[i:i+2] for i in range(len(s)-1)}
rows=[];human=[]
cur_img='cover'
segtimes=[]
for r in rep:
    n=os.path.basename(r['錄影'])[:-4]; i=float(r['起']); pos=float(r['在剪接版的開始(秒)'])
    p=plan[n]
    P=[tuple(map(float,x[:2])) for x in list(csv.reader(open(f'{n}_pauses.csv',encoding='utf-8-sig')))[1:]]
    for k,s in enumerate(p['segs']):
        st=p['starts'][s]
        if k==0:
            t=pos+0.1; why='接點靜音'
        else:
            cand=[q for q in P if q[0]<=st+0.1]
            q=max(cand,key=lambda q:q[0])
            tt=max(q[0],q[1]-0.5); t=tt-i+pos; why=f'停頓 {q[0]:.2f}～{q[1]:.2f}（{n}）'
        segtimes.append((s,round(t,2),why,n))
for idx,(s,t,why,n) in enumerate(segtimes):
    c=cfg.get(s,{}); pg=c.get('新版面的畫面',''); state=c.get('簡報狀態','')
    nxt=segtimes[idx+1][1] if idx+1<len(segtimes) else 1e9
    if state=='已有' and os.path.exists(f'{PNG}/{pg}.png'):
        steps=sorted(x for x in os.listdir(PNG) if re.match(rf'{re.escape(pg)}_s\d+\.png$',x))
        steps.sort(key=lambda x:int(re.search(r'_s(\d+)',x)[1]))
        if steps and pg in frags:
            rows.append([t,steps[0],'cut',s]); human.append([steps[0],s,t,why])
            span=[cu for cu in cues if t-0.2<=cu[0]<nxt]
            last=t
            CNK='一二三四五六七八'
            for k,ft in enumerate(frags[pg][:len(steps)-1],1):
                ft=re.split(r'P\d+b?｜',ft)[0]; ft=re.sub(r'<.*','',ft)
                ftn=re.sub(r'(?<![A-Za-z])(\d+)(?![A-Za-z0-9])',lambda m:cnum(m.group(1)),ft)
                g=grams(ftn)
                cand=[(len(g&grams(cu[2]))/max(1,len(grams(cu[2]))),cu) for cu in span if cu[0]>=(last+0.3 if k>1 else last)]
                if not cand: break
                cand=[(sc+(0.6 if re.search('第'+CNK[k-1]+'|規則'+CNK[k-1]+'|^'+CNK[k-1],cu[2]) and re.match(r'(第 )?'+str(k)+r'\b',ft) else 0)+(0.6 if k==len(steps)-1 and re.search('最後一點|最後一個|再來最後',cu[2]) else 0),cu) for sc,cu in cand]
                mx=max(c[0] for c in cand)
                sc,cu=min([c for c in cand if c[0]>=0.6*mx],key=lambda x:x[1][0])
                ft_t=round(max(cu[0]-0.1,last+0.3),2)
                if sc<0.15: ft_t=None
                if ft_t is None: continue
                rows.append([ft_t,steps[k],'fade',f'{s} 講到「{cu[2]}」']); human.append([steps[k],s,ft_t,f'字幕「{cu[2]}」開始']); last=ft_t
        else:
            img=pg+'.png'; rows.append([t,img,'cut',s]); human.append([img,s,t,why])
        cur_img=rows[-1][1]
    else:
        note=f"{s}（暫代：{pg} {'新頁還沒做' if state=='新' else '操作畫面還沒錄'}）"
        lec=c.get('講次',''); lec_of=lambda im: next((r['講次'] for r in cfg.values() if r.get('新版面的畫面')==re.sub(r'(_s\d+)?\.png$','',im)),'')
        img=cur_img if cur_img.endswith('.png') and lec_of(cur_img)==lec else 'cover.png'
        rows.append([t,img,'cut',note]); human.append([img+f'（暫代 {pg}）',s,t,why])
rows[0][0]=0
CP=[tuple(map(float,x[:2])) for x in list(csv.reader(open('../full/work/剪接版_pauses.csv',encoding='utf-8-sig')))[1:]]
for r in rows[1:]:
    if r[2]!='cut': continue
    t=r[0]
    if any(a<=t<=b for a,b in CP): continue
    a,b=min(CP,key=lambda q:min(abs(q[0]-t),abs(q[1]-t)))
    r[0]=round(max(a+0.01,b-0.5),2)
with open('../full/pages.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['start','image','transition','note']); w.writerows(rows)
with open('../full/換頁時間表.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['頁','段號','換頁時間(正片)','依據']); w.writerows(human)
print(len(rows),'rows'); 
for r in rows: print(r)
