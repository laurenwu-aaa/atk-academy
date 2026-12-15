# -*- coding: utf-8 -*-
"""做加長版片頭（32 秒）片尾（40 秒）。用法：python3 make_bumpers.py LOGO OUTDIR"""
import subprocess, sys, os

LOGO, OUT = sys.argv[1], sys.argv[2]
BG = "0xF3F0FA"
NAVY, PURPLE, GREY = "0x1F2A5A", "0x6B5BA8", "0x5A6380"
FONT = "PingFang TC"
X = 0.6  # 場景之間交叉淡化


def esc(s):
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def txt(text, size, color, y, t0=0.0, bold=False, x="(w-tw)/2", fade=0.6):
    a = f"if(lt(t,{t0}),0,min(1,(t-{t0})/{fade}))" if t0 > 0 else "1"
    b = f":borderw=2:bordercolor={color}" if bold else ""
    return (f"drawtext=font='{FONT}':fontsize={size}:fontcolor={color}{b}:text='{esc(text)}'"
            f":x={x}:y={y}:alpha='{a}'")


def scene(path, d, logo_h, logo_y, logo_x="(W-w)/2", texts=(), logo_fade=0.0):
    lg = f"[1:v]scale=-1:{logo_h},format=rgba"
    if logo_fade:
        lg += f",fade=t=in:st=0.3:d={logo_fade}:alpha=1"
    vf = f"{lg}[lg];[0:v][lg]overlay=x={logo_x}:y={logo_y}:shortest=1"
    for t in texts:
        vf += "," + t
    vf += ",format=yuv420p[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={BG}:s=1280x720:r=25:d={d}",
                    "-loop", "1", "-i", LOGO, "-filter_complex", vf, "-map", "[v]", "-t", str(d),
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", "25", path], check=True)


def pad(d, fade_out):
    # 輕柔和弦墊底（A 大三和弦＋低八度），慢慢起伏
    e = (f"0.05*(sin(2*PI*220*t)+0.8*sin(2*PI*277.18*t)+0.7*sin(2*PI*329.63*t)+0.6*sin(2*PI*110*t))"
         f"*(0.75+0.25*sin(2*PI*0.2*t))")
    return (f"aevalsrc='{e}|{e}':s=48000:d={d},lowpass=f=1800,"
            f"afade=t=in:d=1.5,afade=t=out:st={d - fade_out}:d={fade_out}")


def join(scenes, durs, d_total, out, fade_out):
    inputs, fc = [], []
    for s in scenes:
        inputs += ["-i", s]
    prev, off = "[0:v]", durs[0]
    for i in range(1, len(scenes)):
        fc.append(f"{prev}[{i}:v]xfade=transition=fade:duration={X}:offset={off - X:.2f}[x{i}]")
        prev, off = f"[x{i}]", off - X + durs[i]
    fc.append(f"{prev}fade=t=in:st=0:d=0.5:color=white,fade=t=out:st={d_total - 0.8}:d=0.8:color=white[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-f", "lavfi", "-i", pad(d_total, fade_out),
                    "-filter_complex", ";".join(fc), "-map", "[v]", "-map", f"{len(scenes)}:a",
                    "-t", str(d_total), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", "25",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out], check=True)


W = os.path.join(OUT, "make")
os.makedirs(W, exist_ok=True)
SMALL = dict(logo_h=110, logo_y=40, logo_x="W-w-60")

# ---------- 片頭 32 秒 ----------
i1 = (os.path.join(W, "i1.mp4"), 8)
scene(i1[0], i1[1], 300, 90, logo_fade=0.8, texts=[
    txt("ATK 學院｜Udemy 免費課", 30, PURPLE, 420, 1.3),
    txt("用 AI 做招募", 60, NAVY, 470, 1.8, bold=True),
    txt("從履歷篩選到面試評分　講師 Lola", 32, NAVY, 560, 2.3)])
i2 = (os.path.join(W, "i2.mp4"), 14)
scene(i2[0], i2[1], **SMALL, texts=[
    txt("這門課你會學到", 46, NAVY, 110, 0.3, bold=True, x="110"),
    txt("第 1 課｜打分數", 34, PURPLE, 230, 1.5, bold=True, x="110"),
    txt("把職缺拆成 100 分，每一分都寫得出履歷證據", 30, NAVY, 280, 1.5, x="110"),
    txt("第 2 課｜教 AI 照你的規則打分", 34, PURPLE, 370, 4.5, bold=True, x="110"),
    txt("逐項給分附原文、先去識別、抓出 AI 打錯的分數", 30, NAVY, 420, 4.5, x="110"),
    txt("第 3 課｜一頁報告給主管", 34, PURPLE, 510, 7.5, bold=True, x="110"),
    txt("AI 起草、HR 核對、主管五分鐘做決定", 30, NAVY, 560, 7.5, x="110")])
i3 = (os.path.join(W, "i3.mp4"), 11.2)
scene(i3[0], i3[1], **SMALL, texts=[
    txt("全課貫穿案例", 34, PURPLE, 170, 0.3, bold=True),
    txt("晴川貿易（虛構公司）", 52, NAVY, 230, 0.6, bold=True),
    txt("四十二人的出口貿易公司", 32, NAVY, 330, 1.8),
    txt("要從八十七份履歷中，招一位業務開發專員", 32, NAVY, 380, 2.6),
    txt("AI 幫你看得更快，但由人來決定", 38, PURPLE, 500, 5.0, bold=True),
    txt("而且決定得更公平", 38, PURPLE, 560, 5.8, bold=True)])
join([i1[0], i2[0], i3[0]], [i1[1], i2[1], i3[1]], 32, os.path.join(OUT, "T02_片頭_加長.mp4"), 2.5)

# ---------- 片尾 40 秒 ----------
o1 = (os.path.join(W, "o1.mp4"), 22)
scene(o1[0], o1[1], **SMALL, texts=[
    txt("今天就能做的三件事", 46, NAVY, 110, 0.3, bold=True, x="110"),
    txt("一、填一張評分基準表", 36, PURPLE, 240, 1.5, bold=True, x="110"),
    txt("必備 80 分＋加分 20 分，每一項寫出 1～5 分的履歷證據", 28, NAVY, 295, 1.5, x="110"),
    txt("二、用評分 prompt 跑三份履歷", 36, PURPLE, 385, 6.0, bold=True, x="110"),
    txt("逐一抽查 AI 引用的履歷原文，確認真的寫在履歷上", 28, NAVY, 440, 6.0, x="110"),
    txt("三、把 AI 使用守則交給法務看", 36, PURPLE, 530, 10.5, bold=True, x="110"),
    txt("哪些資料不能給 AI、不能進評分，先確認再開始用", 28, NAVY, 585, 10.5, x="110")])
o2 = (os.path.join(W, "o2.mp4"), 18.6)
scene(o2[0], o2[1], 260, 100, texts=[
    txt("謝謝收看", 56, NAVY, 400, 0.3, bold=True),
    txt("ATK 學院｜講師 Lola", 30, PURPLE, 490, 1.0),
    txt("課程中的案例、履歷與分數皆為虛構示意", 22, GREY, 580, 2.0),
    txt("本課程所用的所有素材均由 AI 生成。", 22, GREY, 615, 2.0)])
join([o1[0], o2[0]], [o1[1], o2[1]], 40, os.path.join(OUT, "T02_片尾_加長.mp4"), 4)
print("ok")
