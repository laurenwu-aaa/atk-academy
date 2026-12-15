import json,os,re,csv,difflib
import opencc
cc=opencc.OpenCC('s2t')
W=os.path.expanduser('~/ATK影片/T02/work')
ORDER=[('011-013',['0-1-1','0-1-2','0-1-3']),('014-015',['0-1-4','0-1-5']),('016-017',['0-1-6','0-1-7']),('018-0110',['0-1-8','0-1-9','0-1-10']),
('111-113',['1-1-1','1-1-2','1-1-3']),('114-115',['1-1-4','1-1-5']),('116-117',['1-1-6','1-1-7']),('118-1110',['1-1-8','1-1-9','1-1-10']),
('video1126770499',['1-2-1','1-2-2','1-2-3']),('video2126770499',['1-2-4']),('video3126770499',['1-2-5','1-2-6']),('video4126770499',['1-2-7','1-2-8']),('video5126770499',['1-2-9','1-2-10']),
('video6126770499',['1-3-1','1-3-2','1-3-3']),('video7126770499',['1-3-4']),('video8126770499',['1-3-5']),('video9126770499',['1-3-6','1-3-7']),('video10126770499',['1-3-8']),('video11126770499',['1-3-9','1-3-10']),
('video12126770499',['2-1-1','2-1-2']),('video13126770499',['2-1-3','2-1-4']),('video14126770499',['2-1-5']),('video15126770499',['2-1-6','2-1-7','2-1-8']),('video16126770499',['2-1-9','2-1-10']),('video17126770499',['2-1-11']),
('video18126770499',['2-2-1','2-2-2']),('video19126770499',['2-2-3','2-2-4']),('video20126770499',['2-2-5','2-2-6']),('video21126770499',['2-2-7','2-2-8']),('video22126770499',['2-2-9','2-2-10']),
('video1376079459',['3-1-1','3-1-2']),('video2376079459',['3-1-3','3-1-4']),('video3376079459',['3-1-5','3-1-6','3-1-7']),('video5376079459',['3-1-8','3-1-9']),('video6376079459',['3-1-10','3-1-11'])]
SCRIPT={r['seg']:r['text'] for r in json.load(open(f'{W}/script_v03.json'))}
JUNK=re.compile(r'請不吝|訂閱|轉發|打賞|明鏡|字幕')
def norm(s): return re.sub(r'[^\w]','',cc.convert(s)).lower()
def words(name):
    p=f'{W}/{name}_v2_words.json'
    if not os.path.exists(p): p=f'{W}/{name}_words.json'
    d=json.load(open(p)); out=[]
    for s in d['segments']:
        t=cc.convert(s['text'])
        if JUNK.search(t): continue
        # drop repetition hallucinations
        n=norm(t)
        if len(n)>12 and len(set(n))<=len(n)*0.25: continue
        for w in s.get('words',[]):
            if w['end']-w['start']<=0 and not norm(w['word']): continue
            out.append(dict(start=w['start'],end=w['end'],word=cc.convert(w['word'])))
    return out
def pauses(name):
    r=list(csv.reader(open(f'{W}/{name}_pauses.csv',encoding='utf-8-sig')))[1:]
    return [(float(a),float(b)) for a,b,*_ in r]
res=[]
for name,segs in ORDER:
    ws=words(name); P=pauses(name)
    # char stream
    chars=[];times=[]
    for w in ws:
        for c in norm(w['word']): chars.append(c); times.append(w['start'])
    sc='';lab=[]
    for s in segs:
        t=norm(SCRIPT[s]); sc+=t; lab+= [s]*len(t)
    sm=difflib.SequenceMatcher(None,sc,''.join(chars),autojunk=False)
    mp={}
    for a,b,n in sm.get_matching_blocks():
        for k in range(n): mp[a+k]=b+k
    starts={}
    idx=0
    for s in segs:
        L=len(norm(SCRIPT[s]))
        cand=[mp[i] for i in range(idx,idx+L) if i in mp]
        starts[s]=times[min(cand)] if cand else None
        idx+=L
    # speech start/end
    sp0=P[0][1] if P and P[0][0]<0.05 else ws[0]['start']
    last=ws[-1]['end']
    res.append(dict(name=name,segs=segs,starts=starts,speech_start=sp0,last_word=last,nwords=len(ws)))
    print(name, f"{sp0:.2f}->{last:.2f}", ' '.join(f"{s}@{starts[s]:.2f}" if starts[s] is not None else f"{s}@?" for s in segs))
json.dump(res,open(f'{W}/plan_all.json','w'),ensure_ascii=False,indent=1)
