import json,sys,os,re,glob
import opencc
cc=opencc.OpenCC('s2twp')
W=os.path.expanduser('~/ATK影片/T02/work')
script=json.load(open(f'{W}/script_v03.json'))
def norm(s): return re.sub(r'[^\w]','',cc.convert(s)).lower()
def grams(s,n=2): s=norm(s); return {s[i:i+n] for i in range(len(s)-n+1)}
SG=[(r['seg'],grams(r['text'])) for r in script]
def best(text):
    g=grams(text)
    if not g: return None,0
    sc=[(len(g&sg)/len(g),seg) for seg,sg in SG]
    sc.sort(reverse=True); return sc[0][1],sc[0][0]
names=sys.argv[1:] or sorted(os.path.basename(p)[:-11] for p in glob.glob(f'{W}/*_words.json'))
for n in names:
    if n.startswith('錄音剪接版'): continue
    d=json.load(open(f'{W}/{n}_words.json'))
    print(f'=== {n}')
    for s in d['segments']:
        seg,sc=best(s['text'])
        print(f"{s['start']:6.2f}-{s['end']:6.2f} [{seg} {sc:.2f}] {cc.convert(s['text'])[:60]}")
