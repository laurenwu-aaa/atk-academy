"""產生假素材，測試後製流程（不需要真的錄音）。
python3 make_test_assets.py --script <逐字稿.md> --lecture 1-3 --out <素材資料夾> [--sec 3]
每段產生 N 秒測試音、對應簡報頁（灰底標題圖）、C/E 段的測試操作錄影、靜態角色圖與一支測試用虛擬人物影片。"""
import argparse, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from build_lecture import parse_segments
from PIL import Image, ImageDraw, ImageFont
FONT = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"

def card(path, title, size=(1920, 1080), bg="#FFFFFF", fg="#1F4E79"):
    im = Image.new("RGB", size, bg); d = ImageDraw.Draw(im)
    d.text((120, 440), title, font=ImageFont.truetype(FONT, 72), fill=fg)
    d.text((120, 960), "測試素材｜T02", font=ImageFont.truetype(FONT, 32), fill="#888888")
    im.save(path)

ap = argparse.ArgumentParser()
ap.add_argument("--script", required=True); ap.add_argument("--lecture", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--sec", type=float, default=3)
a = ap.parse_args()
for sub in ("audio", "slides", "screen", "avatar"):
    os.makedirs(os.path.join(a.out, sub), exist_ok=True)
segs = parse_segments(a.script, a.lecture)
for i, (sid, layout, mat, _) in enumerate(segs):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=frequency={300+40*i}:duration={a.sec}",
                    "-ac", "1", "-ar", "48000", os.path.join(a.out, "audio", f"{sid}.wav")], check=True)
    m = re.search(r"P(\d+[a-z]?)：?([^｜]*)", mat)
    if m:
        card(os.path.join(a.out, "slides", f"P{m.group(1)}.png"), f"P{m.group(1)} {m.group(2).strip()}")
    if layout in ("C", "E"):  # 故意比錄音短，測試補最後一格
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s=1280x720:r=30:d={a.sec/2}",
                        os.path.join(a.out, "screen", f"{sid}.mp4")], check=True)
card(os.path.join(a.out, "avatar.png"), "虛擬人物", size=(600, 800), bg="#D9E2F3")
total = a.sec * len(segs)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc=s=720x960:r=30:d={total}",
                os.path.join(a.out, "avatar", f"{a.lecture}.mp4")], check=True)
print(f"測試素材完成：{a.out}（{len(segs)} 段）")
