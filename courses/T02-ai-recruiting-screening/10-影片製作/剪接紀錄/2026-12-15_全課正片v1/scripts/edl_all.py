import json,csv,subprocess
plan=json.load(open('plan_all.json'))
END_OVERRIDE={'video10126770499':29.45,'video14126770499':28.40}
def dur(p): return float(subprocess.run(['/opt/homebrew/opt/ffmpeg-full/bin/ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout)
rows=[]
for r in plan:
    n=r['name']; src=f'zoom/{n}.mp4'; D=dur('../'+src)
    end=END_OVERRIDE.get(n,r['last_word'])
    # end of speech: first pause starting at/after the last word end-0.2
    P=[tuple(map(float,x[:2])) for x in list(csv.reader(open(f'{n}_pauses.csv',encoding='utf-8-sig')))[1:]]
    pe=[p for p in P if p[0]>=end-0.3]
    sp_end=pe[0][0] if pe else end
    i=max(0,r['speech_start']-0.6); o=min(D,sp_end+0.6)
    r['in'],r['out'],r['speech_end']=round(i,2),round(o,2),sp_end
    rows.append([src,f'{i:.2f}',f'{o:.2f}',f"{r['segs'][0]}～{r['segs'][-1]}"])
    print(n,f'{i:.2f}',f'{o:.2f}',f'speech {r["speech_start"]:.2f}-{sp_end:.2f} dur {D:.2f}')
with open('../full/edl.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['src','in','out','note']); w.writerows(rows)
json.dump(plan,open('plan_all.json','w'),ensure_ascii=False,indent=1)
