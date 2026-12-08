import json,sys,time,urllib.request
B='https://api.aitokenking.com.tw/api/v1'
H={'Authorization':'Bearer proxy-injected','Content-Type':'application/json'}
def req(url,data=None):
    r=urllib.request.Request(url,data=json.dumps(data).encode() if data else None,headers=H,method='POST' if data else 'GET')
    return json.load(urllib.request.urlopen(r,timeout=120))
def gen(model,text,out,ratio='16:9',res='2k'):
    s=req(B+'/image-generations',{'model':model,'text':text,'count':1,'resolution':res,'ratio':ratio,'imageUrls':[]})
    print('submit',s,flush=True); tid=s['data']['taskId']
    for i in range(60):
        time.sleep(10); p=req(B+'/image-generations/'+tid); st=p.get('data',{}).get('status')
        if st!='pending' and st!='processing' and st!='running':
            print(json.dumps(p)[:800]); break
    d=p['data']; urls=d.get('images') or []
    if isinstance(urls,str): urls=json.loads(urls)
    if isinstance(urls,list) and urls:
        u=urls[0] if isinstance(urls[0],str) else urls[0].get('url')
        urllib.request.urlretrieve(u,out); print('saved',out)
if __name__=='__main__': gen(sys.argv[1],sys.argv[2],sys.argv[3])
