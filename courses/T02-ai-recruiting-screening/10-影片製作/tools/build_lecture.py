"""T02 後製：把一講的「分段錄音＋簡報圖＋操作錄影＋虛擬人物」合成 1080p 成片與字幕。

用法：
  python3 build_lecture.py --script ../../02-逐字稿/T02_逐字稿＋畫面腳本_v0.2.md \
      --lecture 1-1 --assets <素材資料夾> --out <輸出資料夾>

素材資料夾結構（檔名＝段號，見《影片製作規劃》第 4 節）：
  audio/1-1-1.wav ...      每一段一個錄音檔（Lauren 本人聲音）——必要
  slides/P6.png ...        簡報頁，1920x1080 PNG——A、B 畫面用
  screen/1-1-6.mp4 ...     操作錄影（不必含聲音）——C、E 畫面用
  avatar/1-1.mp4           虛擬人物影片（用整講錄音驅動，例如 HeyGen audio-to-video）——V、B、E 用
  avatar.png               沒有虛擬人物影片時的備用靜態角色圖

輸出：<lecture>.mp4（H.264／AAC 立體聲／1920x1080／30fps／-16 LUFS）、<lecture>.vtt、<lecture>.srt、<lecture>_report.txt
"""
import argparse, json, os, re, subprocess, sys

W, H, FPS = 1920, 1080, 30
PIP_W = 480  # 子母畫面中虛擬人物寬度


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg 失敗：\n" + " ".join(cmd) + "\n" + r.stderr[-2000:])
    return r


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path])
    return float(json.loads(r.stdout)["format"]["duration"])


def parse_segments(script, lecture):
    """回傳 [(段號, 畫面代號, 素材欄, 逐字稿)]"""
    segs, cur = [], None
    for line in open(script, encoding="utf-8"):
        m = re.match(r"### (\d-\d) ", line)
        if m:
            cur = m.group(1)
        elif line.startswith("### 加碼"):
            cur = "B"
        elif line.startswith("## "):
            cur = None
        if cur == lecture:
            m = re.match(r"\| ((?:\d-\d-\d+)|(?:B-\d+)) \|", line)
            if m:
                c = [x.strip() for x in line.strip().strip("|").split("|")]
                segs.append((c[0], c[1], c[2], c[3]))
    if not segs:
        sys.exit(f"逐字稿中找不到講次 {lecture}")
    return segs


def slide_for(material, assets, last):
    m = re.search(r"P(\d+[a-z]?)", material)
    if m:
        p = os.path.join(assets, "slides", f"P{m.group(1)}.png")
        if os.path.exists(p):
            return p
    return last


ORD = "一二三四五六七八九"
XF = 0.4  # 逐步顯示的淡入秒數


def step_images(slide):
    """回傳 P1_s0.png…P1_sN.png（逐步顯示）；沒有就回傳 []。"""
    if not slide:
        return []
    base = slide[:-4]
    out, k = [], 0
    while os.path.exists(f"{base}_s{k}.png"):
        out.append(f"{base}_s{k}.png")
        k += 1
    return out if len(out) > 1 else []


def step_times(text, n_frag, d):
    """依逐字稿裡「第一、第二…」（或「一，二，」）出現的位置，決定每一點何時出現；找不到就平均分配。回傳每一張的開始秒數。"""
    for pat in ("第{}", "{}，"):
        pos, start = [], 0
        for i in range(n_frag):
            j = text.find(pat.format(ORD[i]), start) if i < len(ORD) else -1
            if j < 0:
                break
            pos.append(j)
            start = j + 1
        if len(pos) == n_frag:
            return [0.0] + [d * j / max(len(text), 1) for j in pos]
    return [d * k / (n_frag + 1) for k in range(n_frag + 1)]


def build(args):
    segs = parse_segments(args.script, args.lecture)
    os.makedirs(args.out, exist_ok=True)
    tmp = os.path.join(args.out, f"_tmp_{args.lecture}")
    os.makedirs(tmp, exist_ok=True)
    avatar_mp4 = os.path.join(args.assets, "avatar", f"{args.lecture}.mp4")
    avatar_png = os.path.join(args.assets, "avatar.png")
    has_avatar_video = os.path.exists(avatar_mp4)
    report, clips, cues, t0, last_slide = [], [], [], 0.0, None

    for sid, layout, material, text in segs:
        audio = os.path.join(args.assets, "audio", f"{sid}.wav")
        if not os.path.exists(audio):
            sys.exit(f"缺少錄音：{audio}")
        d = duration(audio)
        slide = slide_for(material, args.assets, last_slide)
        last_slide = slide or last_slide
        screen = os.path.join(args.assets, "screen", f"{sid}.mp4")

        # 背景來源
        if layout in ("C", "E"):
            if not os.path.exists(screen):
                sys.exit(f"{sid} 是 {layout} 畫面，缺少操作錄影：{screen}")
            bg = ["-i", screen]
            bgf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:white,"
                   f"fps={FPS},tpad=stop_mode=clone:stop_duration={d:.3f},trim=duration={d:.3f},setpts=PTS-STARTPTS[bg]")
        elif layout in ("A", "B"):
            if not slide:
                sys.exit(f"{sid} 是 {layout} 畫面，找不到簡報頁（素材欄：{material}）")
            steps = step_images(slide)
            if steps:
                st = step_times(text, len(steps) - 1, d)
                bg, parts = [], []
                for k, img in enumerate(steps):
                    seg_len = (st[k + 1] if k + 1 < len(st) else d) - st[k] + XF
                    bg += ["-loop", "1", "-t", f"{seg_len:.3f}", "-i", img]
                    parts.append(f"[{k}:v]scale={W}:{H},fps={FPS},setsar=1,format=yuv420p[s{k}]")
                chain, prev = [], "s0"
                for k in range(1, len(steps)):
                    off = max(st[k] - XF / 2, 0.01)
                    chain.append(f"[{prev}][s{k}]xfade=transition=fade:duration={XF}:offset={off:.3f}[x{k}]")
                    prev = f"x{k}"
                bgf = ";".join(parts + chain) + f";[{prev}]trim=duration={d:.3f},setpts=PTS-STARTPTS[bg]"
            else:
                bg = ["-loop", "1", "-t", f"{d:.3f}", "-i", slide]
                bgf = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:white,fps={FPS},setsar=1[bg]"
        else:  # V
            bg = ["-f", "lavfi", "-t", f"{d:.3f}", "-i", f"color=c=0xF4F6FA:s={W}x{H}:r={FPS}"]
            bgf = "[0:v]null[bg]"

        # 虛擬人物來源（用整講影片時依累計時間切段，口型才會對上錄音）
        if layout in ("V", "B", "E"):
            if has_avatar_video:
                av = ["-ss", f"{t0:.3f}", "-t", f"{d:.3f}", "-i", avatar_mp4]
            elif os.path.exists(avatar_png):
                av = ["-loop", "1", "-t", f"{d:.3f}", "-i", avatar_png]
            else:
                sys.exit("V／B／E 畫面需要 avatar/<講次>.mp4 或 avatar.png")
            nb = bg.count("-i")
            if layout == "V":
                avf = f"[{nb}:v]scale=-2:{H - 120},fps={FPS},setsar=1[av];[bg][av]overlay=(W-w)/2:H-h[v]"
            else:
                avf = f"[{nb}:v]scale={PIP_W}:-2,fps={FPS},setsar=1[av];[bg][av]overlay=W-w-40:H-h-40[v]"
            inputs, fc = bg + av + ["-i", audio], f"{bgf};{avf}"
            ai = nb + 1
        else:
            nb = bg.count("-i")
            inputs, fc = bg + ["-i", audio], f"{bgf};[bg]null[v]"
            ai = nb

        clip = os.path.join(tmp, f"{sid}.mp4")
        run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc, "-map", "[v]", "-map", f"{ai}:a",
             "-t", f"{d:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
             "-r", str(FPS), "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k", clip])
        clips.append(clip)
        cues.extend(split_cues(text, t0, d))
        report.append(f"{sid}\t{layout}\t{t0:7.2f}s\t{d:6.2f}s\t{os.path.basename(slide) if layout in ('A','B') and slide else ''}")
        t0 += d

    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(c)}'\n" for c in clips)
    joined = os.path.join(tmp, "joined.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    final = os.path.join(args.out, f"{args.lecture}.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-i", joined, "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
         "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k", "-movflags", "+faststart", final])
    write_subs(cues, os.path.join(args.out, args.lecture))
    with open(os.path.join(args.out, f"{args.lecture}_report.txt"), "w", encoding="utf-8") as f:
        f.write(f"講次 {args.lecture}｜總長 {t0:.1f} 秒（{int(t0//60)}:{int(t0%60):02d}）\n段號\t畫面\t開始\t長度\t簡報\n")
        f.write("\n".join(report) + "\n")
    if not args.keep_tmp:
        for c in clips + [lst, joined]:
            os.remove(c)
        os.rmdir(tmp)
    print(f"完成：{final}（{int(t0//60)}:{int(t0%60):02d}）")


def split_cues(text, start, dur, maxlen=18):
    """把一段逐字稿切成字幕行（逗號、句號處斷句，每行最多 maxlen 字），依字數比例分配時間。"""
    text = text.replace("⚠️", "").strip()
    parts, buf = [], ""
    for ch in text:
        buf += ch
        if ch in "，。！？；：" or len(buf) >= maxlen:
            parts.append(buf.strip("，、 "))
            buf = ""
    if buf.strip():
        parts.append(buf.strip("，、 "))
    parts = [p for p in parts if p]
    total = sum(len(p) for p in parts) or 1
    cues, t = [], start
    for p in parts:
        d = dur * len(p) / total
        cues.append((t, t + d, p.rstrip("。")))
        t += d
    return cues


def ts(sec, sep):
    h, m = int(sec // 3600), int(sec % 3600 // 60)
    s = sec % 60
    return f"{h:02d}:{m:02d}:{int(s):02d}{sep}{int(round((s - int(s)) * 1000)):03d}".replace(f"{sep}1000", f"{sep}999")


def write_subs(cues, base):
    with open(base + ".vtt", "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for a, b, t in cues:
            f.write(f"{ts(a, '.')} --> {ts(b, '.')}\n{t}\n\n")
    with open(base + ".srt", "w", encoding="utf-8") as f:
        for i, (a, b, t) in enumerate(cues, 1):
            f.write(f"{i}\n{ts(a, ',')} --> {ts(b, ',')}\n{t}\n\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--lecture", required=True, help="講次，例如 1-1；加碼講座用 B")
    ap.add_argument("--assets", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--keep-tmp", action="store_true")
    build(ap.parse_args())
