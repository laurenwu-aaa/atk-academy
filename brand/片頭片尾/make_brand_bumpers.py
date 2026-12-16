# -*- coding: utf-8 -*-
"""AITokenKing 學院 通用品牌片頭／片尾（每支影片共用）。

用法：python3 make_brand_bumpers.py LOGO.png OUTDIR
產出：
  ATK_片頭_1080p.mp4 / ATK_片尾_1080p.mp4（1920x1080, 30fps 母版）
  ATK_片頭_720p25.mp4 / ATK_片尾_720p25.mp4（1280x720, 25fps，配合現有課程影片直接串接）
  ATK_片頭.wav / ATK_片尾.wav（自製合成輕音樂，無版權疑慮）
需要：Pillow、numpy、ffmpeg
"""
import os, sys, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

LOGO, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

W, H, FPS = 1920, 1080, 30
DUR_IN, DUR_OUT = 7.0, 7.0

# 品牌色（取自 logo：青→紫漸層；封面：深藍字、橘色點綴）
NAVY = (31, 42, 90)
PURPLE = (107, 91, 168)
CYAN = (110, 200, 220)
ORANGE = (230, 126, 34)
GREY = (90, 99, 128)

PF = None
for root in ["/System/Library/AssetsV2"]:
    for dp, _, fs in os.walk(root):
        if "PingFang.ttc" in fs:
            PF = os.path.join(dp, "PingFang.ttc")
            break
AV = "/System/Library/Fonts/Avenir Next.ttc"


def font_pf(size, weight="Semibold"):
    idx = {"Regular": 2, "Medium": 6, "Semibold": 10, "Light": 14}[weight]
    return ImageFont.truetype(PF, size, index=idx)


def font_av(size, style="Demi Bold"):
    for i in range(20):
        try:
            f = ImageFont.truetype(AV, size, index=i)
        except Exception:
            break
        if f.getname()[1] == style:
            return f
    return ImageFont.truetype(AV, size, index=0)


# ---------- 緩動 ----------
def clamp(x):
    return max(0.0, min(1.0, x))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x, s=1.6):
    x = clamp(x)
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def prog(t, t0, d):
    return clamp((t - t0) / d)


# ---------- 背景 ----------
def make_bg():
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    top = np.array([246, 244, 252], float)
    bot = np.array([232, 243, 250], float)
    m = (0.6 * y + 0.4 * x)[..., None]
    arr = top * (1 - m) + bot * m
    return Image.fromarray(arr.astype(np.uint8))


BG = make_bg()


def blob(color, r, alpha):
    s = r * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((r, r, 3 * r, 3 * r), fill=color + (alpha,))
    return im.filter(ImageFilter.GaussianBlur(r * 0.45))


BLOB_C = blob(CYAN, 380, 95)
BLOB_P = blob(PURPLE, 420, 70)


def background(t):
    im = BG.copy().convert("RGBA")
    # 兩團柔光慢慢漂移
    cx = int(W * 0.18 + 60 * math.sin(t * 0.55))
    cy = int(H * 0.25 + 40 * math.cos(t * 0.45))
    im.alpha_composite(BLOB_C, (cx - BLOB_C.width // 2, cy - BLOB_C.height // 2))
    px = int(W * 0.85 + 70 * math.cos(t * 0.5))
    py = int(H * 0.82 + 50 * math.sin(t * 0.4))
    im.alpha_composite(BLOB_P, (px - BLOB_P.width // 2, py - BLOB_P.height // 2))
    return im


LOGO_IM = Image.open(LOGO).convert("RGBA")


def paste_logo(im, h, cx, cy, alpha=1.0, rot=0.0):
    if h < 2 or alpha <= 0:
        return
    w = int(LOGO_IM.width * h / LOGO_IM.height)
    lg = LOGO_IM.resize((w, int(h)), Image.LANCZOS)
    if rot:
        lg = lg.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        a = lg.getchannel("A").point(lambda v: int(v * alpha))
        lg.putalpha(a)
    # 淡淡陰影
    P = 60  # 陰影留邊，避免模糊被裁成直線
    sh = Image.new("RGBA", (lg.width + 2 * P, lg.height + 2 * P), (31, 42, 90, 0))
    a0 = Image.new("L", sh.size, 0)
    a0.paste(lg.getchannel("A").point(lambda v: int(v * 0.16)), (P, P))
    sh.putalpha(a0)
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    im.alpha_composite(sh, (int(cx - lg.width / 2) - P, int(cy - lg.height / 2 + 16) - P))
    im.alpha_composite(lg, (int(cx - lg.width / 2), int(cy - lg.height / 2)))


def text(im, s, fnt, color, cx, y, alpha=1.0, dy=0.0, spacing=0):
    if alpha <= 0:
        return
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if spacing:
        widths = [d.textlength(ch, font=fnt) for ch in s]
        tw = sum(widths) + spacing * (len(s) - 1)
        x = cx - tw / 2
        for ch, wd in zip(s, widths):
            d.text((x, y + dy), ch, font=fnt, fill=color + (int(255 * alpha),))
            x += wd + spacing
    else:
        tw = d.textlength(s, font=fnt)
        d.text((cx - tw / 2, y + dy), s, font=fnt, fill=color + (int(255 * alpha),))
    im.alpha_composite(layer)


def gradient_bar(im, cx, y, full_w, frac, h=6, alpha=1.0):
    w = int(full_w * frac)
    if w < 2 or alpha <= 0:
        return
    xs = np.linspace(0, 1, w)[None, :, None]
    c1, c2 = np.array(CYAN, float), np.array(PURPLE, float)
    rgb = c1 * (1 - xs) + c2 * xs
    rgb = np.repeat(rgb, h, axis=0)
    a = np.full((h, w, 1), 255 * alpha)
    bar = Image.fromarray(np.concatenate([rgb, a], 2).astype(np.uint8))
    im.alpha_composite(bar, (int(cx - w / 2), int(y)))


def sparkles(im, t, t0, cx, cy, r):
    """logo 出場時一圈小光點向外散開"""
    p = prog(t, t0, 1.1)
    if p <= 0 or p >= 1:
        return
    d = ImageDraw.Draw(im)
    for k in range(10):
        ang = k * 2 * math.pi / 10 + 0.3
        rr = r * (0.9 + 0.6 * ease_out(p))
        x, y = cx + rr * math.cos(ang), cy + rr * math.sin(ang)
        a = int(220 * (1 - p))
        s = 7 * (1 - p) + 2
        col = (ORANGE if k % 2 else PURPLE) + (a,)
        d.ellipse((x - s, y - s, x + s, y + s), fill=col)


def fade_white(im, a):
    if a <= 0:
        return im
    wh = Image.new("RGBA", im.size, (255, 255, 255, int(255 * clamp(a))))
    im.alpha_composite(wh)
    return im


# ---------- 片頭 ----------
F_BRAND = font_pf(104, "Semibold")
F_SUB = font_pf(46, "Medium")
F_THANKS = font_av(150, "Demi Bold")
F_ZH = font_pf(64, "Medium")
F_SMALL = font_pf(38, "Medium")


def frame_intro(t):
    im = background(t)
    # logo 彈出（0.25–1.15s），之後微微呼吸
    p = prog(t, 0.25, 0.9)
    sc = ease_back(p) if p < 1 else 1 + 0.012 * math.sin((t - 1.15) * 2.2)
    lh = 430 * sc
    cy_logo = 400 - 30 * ease_out(prog(t, 1.0, 0.8))
    sparkles(im, t, 0.75, W / 2, cy_logo, 260)
    paste_logo(im, lh, W / 2, cy_logo, alpha=clamp(p * 3), rot=(1 - ease_out(p)) * -8)
    # 品牌名
    a = ease_out(prog(t, 1.35, 0.7))
    text(im, "AITokenKing 學院", F_BRAND, NAVY, W / 2, 650, a, dy=(1 - a) * 30)
    # 漸層線
    gradient_bar(im, W / 2, 800, 520, ease_out(prog(t, 1.85, 0.7)))
    # 講師
    a2 = ease_out(prog(t, 2.25, 0.7))
    text(im, "講師  Lola", F_SUB, PURPLE, W / 2, 836, a2, dy=(1 - a2) * 24, spacing=4)
    # 開頭從白淡入、結尾淡出到白
    im = fade_white(im, 1 - prog(t, 0, 0.3))
    im = fade_white(im, prog(t, DUR_IN - 0.7, 0.7))
    return im.convert("RGB")


# ---------- 片尾 ----------
def frame_outro(t):
    im = fade_white(background(t), 0)
    p = prog(t, 0.2, 0.8)
    sc = ease_back(p) if p < 1 else 1 + 0.012 * math.sin((t - 1.0) * 2.2)
    paste_logo(im, 250 * sc, W / 2, 230, alpha=clamp(p * 3))
    a = ease_out(prog(t, 0.7, 0.8))
    text(im, "Thank you", F_THANKS, NAVY, W / 2, 390, a, dy=(1 - a) * 36)
    a = ease_out(prog(t, 1.2, 0.7))
    text(im, "謝謝觀看", F_ZH, PURPLE, W / 2, 590, a, dy=(1 - a) * 26, spacing=18)
    gradient_bar(im, W / 2, 712, 420, ease_out(prog(t, 1.6, 0.7)))
    a = ease_out(prog(t, 1.9, 0.7))
    text(im, "講師  Lola", F_SUB, NAVY, W / 2, 748, a, dy=(1 - a) * 20, spacing=4)
    a = ease_out(prog(t, 2.3, 0.7))
    text(im, "AITokenKing 學院", F_SMALL, GREY, W / 2, 940, a)
    im = fade_white(im, 1 - prog(t, 0, 0.4))
    im = fade_white(im, prog(t, DUR_OUT - 1.0, 1.0))
    return im.convert("RGB")


# ---------- 音樂（numpy 合成：鋼琴感鐘聲琶音＋柔和弦墊＋輕微殘響） ----------
SR = 48000


def note_hz(n):  # MIDI → Hz
    return 440.0 * 2 ** ((n - 69) / 12)


def bell(f, dur, vel=1.0):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * 3.2) * (1 - np.exp(-t * 200))
    s = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 4)
         + 0.12 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 7))
    return vel * env * s


def pad(freqs, dur, atk=1.2, rel=1.5):
    t = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, t / atk) * np.minimum(1, (dur - t) / rel).clip(0)
    s = sum(np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.003 * t) for f in freqs)
    return env * s / len(freqs)


def add(buf, sig, at):
    i = int(at * SR)
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


def reverb(x):
    n = int(SR * 1.6)
    rng = np.random.default_rng(7)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 3.5)
    ir[0] = 0
    wet = np.fft.irfft(np.fft.rfft(x, len(x) + n) * np.fft.rfft(ir, len(x) + n))[: len(x)]
    wet /= np.max(np.abs(wet)) + 1e-9
    return x + 0.25 * wet * np.max(np.abs(x))


def lowpass(x, fc=5000):
    a = math.exp(-2 * math.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):  # 一階低通
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def music(dur, melody, chords, fade_out):
    buf = np.zeros(int(SR * dur))
    for at, n, v in melody:
        add(buf, bell(note_hz(n), 2.5, v), at)
    for at, notes, d in chords:
        add(buf, 0.22 * pad([note_hz(n) for n in notes], d), at)
    buf = reverb(buf)
    buf = lowpass(buf, 6000)
    t = np.arange(len(buf)) / SR
    buf *= np.minimum(1, t / 0.05) * np.clip((dur - t) / fade_out, 0, 1)
    buf = buf / np.max(np.abs(buf)) * 0.5  # 約 -6 dBFS 峰值，壓在人聲之下
    st = np.stack([buf, np.roll(buf, int(SR * 0.012))], 1)  # 微寬聲場
    return st


def write_wav(path, st):
    data = (st * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


# C 大調：Cmaj9 → Am7 → Fmaj7 → G6 的明亮小琶音；片尾慢一點、收在 C
B = 60 / 100  # 100 BPM 一拍
mel_in = [(0.25, 72, .6), (0.25, 79, .35),
          (0.25 + B * 0.5, 76, .5), (0.25 + B, 79, .5), (0.25 + B * 1.5, 83, .45),
          (0.25 + B * 2, 84, .6), (0.25 + B * 3, 81, .45), (0.25 + B * 3.5, 79, .4),
          (0.25 + B * 4, 77, .5), (0.25 + B * 5, 81, .45), (0.25 + B * 5.5, 84, .5),
          (0.25 + B * 6, 86, .55), (0.25 + B * 7, 83, .45), (0.25 + B * 8, 84, .6), (0.25 + B * 8, 91, .3)]
ch_in = [(0.0, [48, 55, 64, 71], 2.6), (2.3, [45, 52, 60, 67], 1.9), (3.9, [41, 48, 57, 64], 3.0)]
B2 = 60 / 84
mel_out = [(0.3, 79, .5), (0.3 + B2, 76, .45), (0.3 + B2 * 2, 77, .45), (0.3 + B2 * 2.5, 74, .4),
           (0.3 + B2 * 3, 72, .5), (0.3 + B2 * 4, 71, .4), (0.3 + B2 * 4.5, 74, .4),
           (0.3 + B2 * 5, 72, .55), (0.3 + B2 * 5, 76, .3), (0.3 + B2 * 5, 84, .25)]
ch_out = [(0.0, [41, 48, 57, 64], 2.4), (2.0, [43, 50, 59, 65], 1.9), (3.6, [48, 55, 64, 71], 3.4)]

write_wav(os.path.join(OUT, "ATK_片頭.wav"), music(DUR_IN, mel_in, ch_in, 1.0))
write_wav(os.path.join(OUT, "ATK_片尾.wav"), music(DUR_OUT, mel_out, ch_out, 1.6))


# ---------- 輸出影片 ----------
def render(name, fn, dur):
    wav = os.path.join(OUT, f"ATK_{name}.wav")
    master = os.path.join(OUT, f"ATK_{name}_1080p.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                          "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
                          "-movflags", "+faststart", master], stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        p.stdin.write(fn(i / FPS).tobytes())
    p.stdin.close()
    p.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", master, "-vf", "scale=1280:720:flags=lanczos,fps=25",
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-movflags", "+faststart",
                    os.path.join(OUT, f"ATK_{name}_720p25.mp4")], check=True)
    # 預覽截圖
    for s in (1.0, 3.5):
        fn(s).save(os.path.join(OUT, f"preview_{name}_{s}s.jpg"), quality=88)


render("片頭", frame_intro, DUR_IN)
render("片尾", frame_outro, DUR_OUT)
print("done")
