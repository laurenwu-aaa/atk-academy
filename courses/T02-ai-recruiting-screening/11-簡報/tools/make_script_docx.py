"""產生「逐字稿＋簡報對照」Word 檔。用法：python3 make_script_docx.py"""
import os,re
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT
HERE=os.path.dirname(os.path.abspath(__file__)); C=os.path.join(HERE,'..','..')
SCRIPT=os.path.join(C,'02-逐字稿','T02_逐字稿＋畫面腳本_v0.2.md'); PNG=os.path.join(HERE,'..','png')
OUT=os.path.join(HERE,'..','T02_逐字稿＋簡報對照_v0.2.docx')
NAVY=RGBColor(0x1F,0x4E,0x79); ORANGE=RGBColor(0xF2,0x8C,0x28); GREY=RGBColor(0x6B,0x76,0x84)
LAY={'A':'純簡報','B':'簡報＋虛擬人物（右下）','V':'虛擬人物全螢幕','C':'操作畫面','E':'操作畫面＋虛擬人物（右下）'}
def font(run,size=None,bold=None,color=None):
    run.font.name='Microsoft JhengHei'; run._element.rPr.rFonts.set(qn('w:eastAsia'),'Microsoft JhengHei')
    if size: run.font.size=Pt(size)
    if bold is not None: run.bold=bold
    if color: run.font.color.rgb=color
def para(cell_or_doc,text,size=11,bold=False,color=None,space=4):
    p=cell_or_doc.add_paragraph(); r=p.add_run(text); font(r,size,bold,color); p.paragraph_format.space_after=Pt(space); return p
lect=[]; cur=None
for line in open(SCRIPT,encoding='utf-8'):
    if line.startswith('## 長度統計'): break
    m=re.match(r'^### (\S+) (.*)',line)
    if m: cur={'id':m.group(1),'title':m.group(2).strip(),'segs':[]}; lect.append(cur); continue
    c=[x.strip() for x in line.split('|')]
    if cur and len(c)>5 and re.match(r'^[0-9B]-',c[1]): cur['segs'].append(c[1:5])
doc=Document()
for s in doc.sections: s.left_margin=s.right_margin=Cm(1.8); s.top_margin=s.bottom_margin=Cm(1.6)
st=doc.styles['Normal']; st.font.name='Microsoft JhengHei'; st.element.rPr.rFonts.set(qn('w:eastAsia'),'Microsoft JhengHei'); st.font.size=Pt(11)
para(doc,'用 AI 做招募：從履歷篩選到面試評分',20,True,NAVY,2)
para(doc,'逐字稿＋簡報對照｜v0.2｜Udemy 30 分鐘免費課｜講師 Lola',12,False,GREY,2)
para(doc,'念速每分鐘約 230 字。案例、履歷與分數皆為虛構示意。左欄是該段畫面要出現的簡報頁；簡報有逐步顯示的頁面，講到「第一、第二…」時對應的那一點會出現。',10,False,GREY,12)
total=0
for L in lect:
    chars=sum(len(s[3]) for s in L['segs']); total+=chars; sec=round(chars/230*60)
    h=para(doc,f"{L['id']}　{L['title']}",15,True,NAVY,2)
    para(doc,f"逐字稿約 {chars} 字，估計 {sec//60}:{sec%60:02d}",10,False,GREY,6)
    t=doc.add_table(rows=0,cols=2); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for sid,lay,mat,text in L['segs']:
        row=t.add_row().cells; row[0].width=Cm(6.6); row[1].width=Cm(10.8)
        m=re.match(r'^P(\d+[a-z]?)',mat); img=os.path.join(PNG,f'P{m.group(1)}.png') if m else None
        c0=row[0]; c0.paragraphs[0].text=''
        if img and os.path.exists(img):
            c0.paragraphs[0].add_run().add_picture(img,width=Cm(6.2))
            para(c0,mat,9,True,NAVY,0)
        else:
            para(c0,LAY.get(lay,lay),10,True,GREY,0)
            if mat and mat!='—': para(c0,mat,9,False,GREY,0)
        c1=row[1]; p=c1.paragraphs[0]; r=p.add_run(f'{sid}　'); font(r,10,True,ORANGE); r=p.add_run(LAY.get(lay,lay)); font(r,9,False,GREY)
        para(c1,text,11.5,False,None,2)
    para(doc,'',6)
sec=round(total/230*60); para(doc,f'全課逐字稿約 {total} 字，估計 {sec//60}:{sec%60:02d}（不含操作畫面等待時間）',10,True,NAVY)
doc.save(OUT); print(OUT,len(lect),'lectures',total,'chars')
