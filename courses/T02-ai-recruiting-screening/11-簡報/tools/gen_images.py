"""用 ATK（Seedream 5.0）批次生成簡報插圖。用法：python3 gen_images.py [名稱...]"""
import json,sys,os,time,urllib.request,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(__file__)); from atk_image import req,B
OUT=os.path.join(os.path.dirname(__file__),'..','assets','ai_images')
STYLE=("Flat vector illustration, clean modern corporate style, soft shadows. Color palette strictly: deep navy blue #1F4E79, warm orange #F28C28, "
       "light blue-gray #F4F6FA background, white, a little light blue. No text, no letters, no numbers, no logos, no watermark. "
       "Simple faceless characters with no facial features. ")
LEFT="Composition: all subjects on the right half, the left half is empty plain background. "
CENTER="Composition: subject centered with plain background, generous margins. "
IMGS={
 'cover':(LEFT+"An HR professional and a friendly small AI robot assistant reviewing floating resume cards, each card has a score badge and a check mark, a clipboard with a bar chart.",'16:9'),
 'P3':(LEFT+"An office worker at a laptop copy-pasting a resume document that has a photo into a chat window, a big red warning sign and a red cross, privacy alert mood.",'16:9'),
 'P4':(LEFT+"A winding path with three milestone flags: a ruler, a small robot holding a magnifying glass, and a one-page report.",'16:9'),
 'P6':(CENTER+"A job advertisement web page on a large monitor with a magnifying glass and a question mark sticker.",'4:3'),
 'P9b':(CENTER+"An HR person and a manager at a small meeting table dividing a pile of 100 gold coins into several stacks, a small timer on the table.",'4:3'),
 'P16':(LEFT+"A large shield protecting a resume document, a person holding a magnifying glass checking one highlighted line.",'16:9'),
 'P18':(CENTER+"A resume document with several black redaction bars covering personal information, a privacy shield icon beside it.",'4:3'),
 'P21':(LEFT+"A laptop with a padlock on the screen, a company badge ID card, and a checklist with three items, secure IT mood.",'16:9'),
 'P22':(LEFT+"A manager reading a single-page report at a desk with a coffee cup and a small clock, calm and efficient.",'16:9'),
 'P22b':(CENTER+"An HR person presenting a one-page report to a manager in a small meeting, three speech bubbles with question marks above the manager.",'4:3'),
 'P23':(LEFT+"An HR person carefully checking a report line by line with a pen, check marks along the lines, then signing at the bottom.",'16:9'),
 'P23b':(LEFT+"A circular loop of three steps with arrows: a scored resume, an interview between two faceless people, and a gear adjusting a ruler.",'16:9'),
 'P24':(LEFT+"A confident person holding a checklist with three items ticked, standing in front of a bright window with morning sunrise, motivated mood.",'16:9'),
 'P25':(LEFT+"Two cards side by side: an online course video player, and a calendar with a meeting booking, a friendly handshake icon.",'16:9'),
}
def one(name):
    out=os.path.join(OUT,name+'.jpg')
    if os.path.exists(out): return name,'exists'
    text,ratio=IMGS[name]; text=STYLE+text
    for attempt in range(2):
        try:
            s=req(B+'/image-generations',{'model':'seedream-5.0','text':text,'count':1,'resolution':'2k','ratio':ratio,'imageUrls':[]})
            tid=s['data']['taskId']
            for i in range(60):
                time.sleep(10); p=req(B+'/image-generations/'+tid); st=p['data'].get('status')
                if st=='success':
                    u=json.loads(p['data']['images'])[0]; urllib.request.urlretrieve(u,out); return name,'ok'
                if st not in ('pending','processing','running',None): break
        except Exception as e: err=str(e)
    return name,'fail'
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); names=sys.argv[1:] or list(IMGS)
    with cf.ThreadPoolExecutor(5) as ex:
        for r in ex.map(one,names): print(*r,flush=True)
