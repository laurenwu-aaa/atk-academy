"""T02 剪接工具 v1（照 ATK 學院標準：Penny 課程 1 樣本）

所有輸出都是 1280x720、25 fps、H.264、AAC 48 kHz 立體聲。
畫面＝簡報全螢幕＋右下角講師小窗（288x162，x=972、y=538）＋底部單行字幕。

子指令（依製作順序）：
  pauses    列出錄影裡的停頓（找剪接點、換頁點用；不要只看字幕時間）
  cut       依剪接表（EDL）把 Zoom 錄影剪好、接起來 → 錄音剪接版
  retime    講師校對完的字幕（每行只有文字）→ 依聽寫的逐字時間重新對時間 → srt
  main      錄音剪接版＋換頁時間表＋操作畫面插入表＋字幕 → 正片
  finalize  片頭＋正片＋片尾，三段響度統一，超過上限就兩段式壓縮
  split     完整版切成 Udemy 講次，並產生每講的 .vtt
  check     驗收：規格、字幕單行、黑畫面、響度、檔案大小

CSV 格式見《T02_影片剪接規劃_v1》第 6 節。時間可寫 秒數、mm:ss.mmm 或 hh:mm:ss,mmm。
"""
import argparse, csv, difflib, json, math, os, re, subprocess, sys

W, H, FPS = 1280, 720, 25
PIP = (972, 538, 288, 162)          # 講師小窗 x, y, w, h
INSERT_BOX = (24, 24, 924, 520)     # 操作畫面放的位置（避開小窗與字幕帶）
SUB_MAX = 19                        # 每行字幕上限（全形字）
AFADE = 0.04                        # 接點音訊淡入淡出
VENC = ["-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2)]
AENC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


# ---------- 共用 ----------
def run(cmd, quiet=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("指令失敗：\n" + " ".join(map(str, cmd)) + "\n" + r.stderr[-3000:])
    return r


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries",
             "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels,nb_frames",
             "-of", "json", path])
    return json.loads(r.stdout)


def dur(path):
    return float(probe(path)["format"]["duration"])


def has_video(path):
    return any(s["codec_type"] == "video" for s in probe(path)["streams"])


def t(s):
    """'83.5'、'1:23.5'、'00:01:23,500' → 秒"""
    s = str(s).strip().replace(",", ".")
    if not s:
        return None
    parts = s.split(":")
    v = 0.0
    for p in parts:
        v = v * 60 + float(p)
    return v


def ts(sec, sep=","):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def read_csv(path):
    with open(path, encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]


def read_srt(path):
    cues = []
    blocks = re.split(r"\n\s*\n", open(path, encoding="utf-8-sig").read().strip())
    for b in blocks:
        lines = b.strip().splitlines()
        if len(lines) < 2:
            continue
        i = 1 if "-->" in lines[1] else 0
        a, z = [t(x) for x in lines[i].split("-->")]
        cues.append([a, z, "\n".join(lines[i + 1:]).strip()])
    return cues


def write_srt(cues, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, (a, z, x) in enumerate(cues, 1):
            f.write(f"{i}\n{ts(a)} --> {ts(z)}\n{x}\n\n")


def write_vtt(cues, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for a, z, x in cues:
            f.write(f"{ts(a, '.')} --> {ts(z, '.')}\n{x}\n\n")


def measure_lufs(path, ss=None, to=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats"]
    if ss is not None:
        cmd += ["-ss", f"{ss:.3f}"]
    if to is not None:
        cmd += ["-to", f"{to:.3f}"]
    cmd += ["-i", path, "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        sys.exit("量不到響度：" + path)
    return json.loads(m.group(0))


def loudnorm_filter(path, target, tp=-1.5, lra=11):
    """兩段式 loudnorm：先量，再用量到的值精準調整。"""
    m = measure_lufs(path)
    return (f"loudnorm=I={target}:TP={tp}:LRA={lra}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


# ---------- pauses ----------
def cmd_pauses(a):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.src, "-vn", "-af",
                        f"silencedetect=noise={a.noise}dB:d={a.min}", "-f", "null", "-"], capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    total = dur(a.src)
    rows = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else total
        rows.append((s, e, e - s))
    out = a.out or os.path.splitext(a.src)[0] + "_pauses.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["停頓開始", "停頓結束", "長度", "停頓開始(時間碼)", "建議換頁點(開口前0.5秒)"])
        for s, e, d in rows:
            w.writerow([f"{s:.3f}", f"{e:.3f}", f"{d:.3f}", ts(s), f"{max(s, e - 0.5):.3f}"])
    print(f"{len(rows)} 個停頓（≥{a.min}s、<{a.noise}dB）→ {out}")
    if a.at:
        for x in a.at.split(","):
            x = t(x)
            inside = [r for r in rows if r[0] <= x <= r[1]]
            print(f"  {x:.3f}s：{'在停頓裡 ✓' if inside else '不在停頓裡 ✗（可能切到字）'}")


# ---------- cut ----------
def cmd_cut(a):
    rows = read_csv(a.edl)
    os.makedirs(a.work, exist_ok=True)
    clips, report, pos = [], [], 0.0
    for i, r in enumerate(rows, 1):
        src = os.path.join(a.base, r["src"]) if a.base and not os.path.isabs(r["src"]) else r["src"]
        if not os.path.exists(src):
            sys.exit(f"第 {i} 列找不到錄影：{src}")
        i_, o_ = t(r["in"]), t(r["out"])
        d = o_ - i_
        n = round(d * FPS)
        d = n / FPS
        clip = os.path.join(a.work, f"cut_{i:03d}.mp4")
        af = f"afade=t=in:st=0:d={AFADE},apad=whole_dur={d:.3f},afade=t=out:st={d - AFADE:.3f}:d={AFADE}"
        if has_video(src):
            vin, vf = ["-ss", f"{i_:.3f}", "-i", src], (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease,"
                                                         f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps={FPS},setsar=1[v]")
            amap = "0:a:0"
            cmd = ["ffmpeg", "-y", "-v", "error", *vin, "-t", f"{d:.3f}", "-filter_complex", vf, "-map", "[v]",
                   "-map", amap, "-af", af, "-frames:v", str(n)]
        else:  # 只有聲音：給黑畫面（之後 main 用 --pip none）
            cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{i_:.3f}", "-t", f"{d:.3f}", "-i", src, "-f", "lavfi",
                   "-i", f"color=c=black:s={W}x{H}:r={FPS}", "-map", "1:v", "-map", "0:a:0", "-af", af,
                   "-frames:v", str(n)]
        run(cmd + VENC + ["-preset", "veryfast", "-crf", "16"] + AENC + [clip])
        clips.append(clip)
        report.append([i, r["src"], f"{i_:.3f}", f"{o_:.3f}", f"{d:.3f}", f"{pos:.3f}", ts(pos), r.get("note", "")])
        pos += d
    lst = os.path.join(a.work, "cut_list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(c)}'\n" for c in clips)
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", a.out])
    rep = os.path.splitext(a.out)[0] + "_剪接報告.csv"
    with open(rep, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["列", "錄影", "起", "迄", "長度", "在剪接版的開始(秒)", "時間碼", "備註"])
        w.writerows(report)
    if not a.keep:
        for c in clips + [lst]:
            os.remove(c)
    print(f"完成：{a.out}（{len(rows)} 段，共 {pos:.2f} 秒）\n報告：{rep}")


# ---------- retime ----------
PUNCT = set("，。、！？；：「」『』（）,.!?;:\"'()… 　\t-—")


def norm_chars(s):
    return [c.lower() for c in s if c not in PUNCT and not c.isspace()]


def cmd_retime(a):
    """依聽寫（whisper 的逐字時間 json）幫講師改好的字幕行重新對時間。"""
    data = json.load(open(a.words, encoding="utf-8"))
    segs = data["segments"] if isinstance(data, dict) else data
    conv = None
    if a.s2t:  # whisper 常把中文聽寫成簡體：逐字轉繁體（用 s2t，不用 s2twp，字數才不會變）
        try:
            import opencc
        except ImportError:
            sys.exit("要用 --s2t 請先安裝：pip install opencc-python-reimplemented")
        conv = opencc.OpenCC("s2t")
    chars, times = [], []
    for sg in segs:
        for wd in sg.get("words", []):
            cs = norm_chars(conv.convert(wd["word"]) if conv else wd["word"])
            if not cs:
                continue
            ws, we = float(wd["start"]), float(wd["end"])
            for k, c in enumerate(cs):
                chars.append(c)
                times.append((ws + (we - ws) * k / len(cs), ws + (we - ws) * (k + 1) / len(cs)))
    if not chars:
        sys.exit("json 裡沒有逐字時間（whisper 要加 --word_timestamps True）")
    lines = [ln.strip() for ln in open(a.lines, encoding="utf-8-sig") if ln.strip()]
    lchars, owner = [], []
    for li, ln in enumerate(lines):
        for c in norm_chars(ln):
            lchars.append(c)
            owner.append(li)
    sm = difflib.SequenceMatcher(None, lchars, chars, autojunk=False)
    hit = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            hit[blk.a + k] = blk.b + k
    cues, unmatched = [], []
    for li, ln in enumerate(lines):
        idx = [hit[i] for i, o in enumerate(owner) if o == li and i in hit]
        n_line = sum(1 for o in owner if o == li)
        if idx:
            cues.append([times[min(idx)][0], times[max(idx)][1], ln])
            if len(idx) < 0.6 * n_line:
                unmatched.append((li + 1, ln, f"只對到 {len(idx)}/{n_line} 字"))
        else:
            cues.append([None, None, ln])
            unmatched.append((li + 1, ln, "完全對不到"))
    # 對不到的行：夾在前後兩行中間
    for i, c in enumerate(cues):
        if c[0] is None:
            prev = next((cues[j][1] for j in range(i - 1, -1, -1) if cues[j][1] is not None), 0.0)
            nxt = next((cues[j][0] for j in range(i + 1, len(cues)) if cues[j][0] is not None), prev + 2)
            c[0], c[1] = prev, max(nxt, prev + 0.5)
    # 一次只出現一行：不可重疊；短暫空隙（<0.3s）補起來避免字幕閃爍
    off = t(a.offset) if a.offset else 0.0
    for i in range(len(cues)):
        if i + 1 < len(cues):
            gap = cues[i + 1][0] - cues[i][1]
            if gap < 0:
                cues[i][1] = cues[i + 1][0]
            elif gap < 0.3:
                cues[i][1] = cues[i + 1][0]
        cues[i][0] += off
        cues[i][1] += off
    write_srt(cues, a.out)
    print(f"完成：{a.out}（{len(cues)} 行）")
    for no, ln, why in unmatched:
        print(f"  ⚠ 第 {no} 行 {why}：{ln}")
    long_ = [(i + 1, c[2]) for i, c in enumerate(cues) if len(c[2]) > SUB_MAX]
    for no, ln in long_:
        print(f"  ⚠ 第 {no} 行超過 {SUB_MAX} 字：{ln}")


# ---------- main（正片） ----------
def ass_from_srt(cues, path, font, size):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{font},{size},&H005A2A1F,&H005A2A1F,&H00FAF0F3,&H00FAF0F3,0,0,0,0,100,100,1,0,3,9,0,2,324,324,26,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def at(x):
        cs = int(round(x * 100))
        h, cs = divmod(cs, 360000)
        m, cs = divmod(cs, 6000)
        s, cs = divmod(cs, 100)
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(head)
        for a_, z, x in cues:
            f.write(f"Dialogue: 0,{at(a_)},{at(z)},Sub,,0,0,0,,{x.replace(chr(10), ' ')}\n")


def build_bg(pages, slides_dir, total, work):
    """換頁時間表 → 25 fps 簡報背景影片（先做成背景檔，長片合成才不會吃光記憶體）。"""
    rows = sorted(pages, key=lambda r: t(r["start"]))
    clips, prev_img = [], None
    starts = [round(t(r["start"]) * FPS) for r in rows] + [round(total * FPS)]
    if starts[0] != 0:
        sys.exit("換頁時間表第一列必須從 0 開始")
    for i, r in enumerate(rows):
        img = os.path.join(slides_dir, r["image"]) if slides_dir else r["image"]
        if not os.path.exists(img):
            sys.exit(f"找不到簡報圖：{img}")
        n = starts[i + 1] - starts[i]
        if n <= 0:
            continue
        clip = os.path.join(work, f"bg_{i:03d}.mp4")
        fit = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:white,setsar=1,fps={FPS},format=yuv420p"
        fade = (r.get("transition") or "cut").strip() == "fade" and prev_img and n > 10
        if fade:
            fc = f"[0:v]{fit}[p];[1:v]{fit}[c];[p][c]xfade=transition=fade:duration=0.3:offset=0[v]"
            cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", "0.4", "-i", prev_img, "-loop", "1",
                   "-t", f"{n / FPS + 1:.3f}", "-i", img, "-filter_complex", fc, "-map", "[v]"]
        else:
            cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", img, "-vf", fit]
        run(cmd + ["-frames:v", str(n), "-an"] + VENC + ["-preset", "veryfast", "-tune", "stillimage", "-crf", "16", clip])
        clips.append(clip)
        prev_img = img
    lst = os.path.join(work, "bg_list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(c)}'\n" for c in clips)
    out = os.path.join(work, "bg.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    for c in clips:
        os.remove(c)
    os.remove(lst)
    return out


def cmd_main(a):
    os.makedirs(a.work, exist_ok=True)
    total = dur(a.rec)
    bg = build_bg(read_csv(a.pages), a.slides, total, a.work)
    inputs = ["-i", bg, "-i", a.rec]
    fc, cur, k = [], "[0:v]", 2
    # 操作畫面插入：底色＋縮小放左上，右側留給講師小窗
    for j, r in enumerate(read_csv(a.inserts) if a.inserts else []):
        s, e = t(r["start"]), t(r["end"])
        src = os.path.join(a.base, r["src"]) if a.base and not os.path.isabs(r["src"]) else r["src"]
        inputs += ["-ss", f"{t(r.get('src_in') or 0):.3f}", "-t", f"{e - s:.3f}", "-i", src]
        x, y, bw, bh = INSERT_BOX
        fc.append(f"{cur}drawbox=x=0:y=0:w={W}:h={H}:color=0xEEF3FA:t=fill:enable='between(t,{s:.3f},{e:.3f})'[d{j}]")
        fc.append(f"[{k}:v]scale={bw}:{bh}:force_original_aspect_ratio=decrease,fps={FPS},setsar=1,"
                  f"tpad=stop_mode=clone:stop_duration={e - s:.3f},setpts=PTS-STARTPTS+{s:.3f}/TB[i{j}]")
        fc.append(f"[d{j}][i{j}]overlay=x={x}:y={y}:eof_action=pass:enable='between(t,{s:.3f},{e:.3f})'[o{j}]")
        cur, k = f"[o{j}]", k + 1
    if a.pip != "none":
        x, y, pw, ph = PIP
        pre = (a.pip_filter + ",") if a.pip_filter else ""
        fc.append(f"[1:v]{pre}scale={pw}:{ph}:force_original_aspect_ratio=decrease,pad={pw}:{ph}:(ow-iw)/2:(oh-ih)/2:white,setsar=1[pip]")
        fc.append(f"{cur}[pip]overlay=x={x}:y={y}[vp]")
        cur = "[vp]"
    if a.srt:
        ass = os.path.join(a.work, "subs.ass")
        ass_from_srt(read_srt(a.srt), ass, a.font, a.font_size)
        fc.append(f"{cur}ass='{ass}'[vs]")
        cur = "[vs]"
    fc.append(f"{cur}format=yuv420p[v]")
    af = loudnorm_filter(a.rec, a.lufs)
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "1:a:0",
         "-af", f"{af},aresample=48000", "-t", f"{total:.3f}"] + VENC + ["-preset", "medium", "-crf", str(a.crf)]
        + AENC + ["-movflags", "+faststart", a.out])
    if not a.keep:
        os.remove(bg)
    print(f"完成正片：{a.out}（{total:.2f} 秒）— 請先給講師審閱，通過後才跑 finalize")


# ---------- finalize ----------
def norm_part(src, target, out):
    af = loudnorm_filter(src, target)
    vf = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps={FPS},setsar=1,format=yuv420p"
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", vf, "-af", f"{af},aresample=48000"] + VENC
        + ["-preset", "medium", "-crf", "16"] + AENC + [out])
    return out


def cmd_finalize(a):
    os.makedirs(a.work, exist_ok=True)
    target = a.lufs if a.lufs is not None else float(measure_lufs(a.main)["input_i"])
    parts = []
    if a.intro:
        parts.append(norm_part(a.intro, target, os.path.join(a.work, "p_intro.mp4")))
    parts.append(a.main)  # 正片已在 main 步驟統一響度
    if a.outro:
        parts.append(norm_part(a.outro, target, os.path.join(a.work, "p_outro.mp4")))
    x = a.xfade
    inputs, fc, durs = [], [], [dur(p) for p in parts]
    for p in parts:
        inputs += ["-i", p]
    vprev, aprev, off = "[0:v]", "[0:a]", durs[0]
    shift = 0.0  # 正片在完整版裡的開始時間
    for i in range(1, len(parts)):
        off_x = off - x
        fc.append(f"{vprev}[{i}:v]xfade=transition=fade:duration={x}:offset={off_x:.3f}[v{i}]")
        fc.append(f"{aprev}[{i}:a]acrossfade=d={x}[a{i}]")
        if parts[i] == a.main:
            shift = off_x
        vprev, aprev, off = f"[v{i}]", f"[a{i}]", off_x + durs[i]
    full = os.path.join(a.work, "full_hq.mp4")
    if len(parts) == 1:
        full = a.main
    else:
        run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", vprev, "-map", aprev]
            + VENC + ["-preset", "medium", "-crf", str(a.crf)] + AENC + ["-movflags", "+faststart", full])
    size_mb = os.path.getsize(full) / 1e6
    total = dur(full)
    if size_mb > a.max_mb:
        kbps = int((a.max_mb * 0.95 * 8e3) / total) - 192
        print(f"高畫質版 {size_mb:.1f} MB > {a.max_mb} MB → 兩段式壓縮到約 {kbps} kbps")
        pl = os.path.join(a.work, "x264pass")
        base = ["ffmpeg", "-y", "-v", "error", "-i", full, "-c:v", "libx264", "-profile:v", "high", "-preset", "slow",
                "-b:v", f"{kbps}k", "-pix_fmt", "yuv420p", "-r", str(FPS), "-passlogfile", pl]
        run(base + ["-pass", "1", "-an", "-f", "mp4", os.devnull])
        run(base + ["-pass", "2"] + AENC + ["-movflags", "+faststart", a.out])
        print(f"高畫質原檔另存：{full}（請保留，不要刪）")
    else:
        if full != a.out:
            os.replace(full, a.out)
    if a.srt:
        cues = [[s + shift, e + shift, x_] for s, e, x_ in read_srt(a.srt)]
        write_srt(cues, os.path.splitext(a.out)[0] + ".srt")
    info = {"target_lufs": target, "main_starts_at": round(shift, 3), "duration": round(dur(a.out), 3),
            "size_mb": round(os.path.getsize(a.out) / 1e6, 1)}
    json.dump(info, open(os.path.splitext(a.out)[0] + "_info.json", "w"), ensure_ascii=False, indent=1)
    print(f"完成完整版：{a.out}｜{info}")


# ---------- split ----------
def cmd_split(a):
    rows = read_csv(a.cuts)
    cues = read_srt(a.srt) if a.srt else []
    os.makedirs(a.outdir, exist_ok=True)
    total = dur(a.src)
    used = 0
    for i, r in enumerate(rows):
        s = t(r["start"])
        e = t(r["end"]) if (r.get("end") or "").strip() else total
        fs, fe = round(s * FPS), round(e * FPS)
        d = (fe - fs) / FPS
        name = r["file"].strip()
        out = os.path.join(a.outdir, name if name.endswith(".mp4") else name + ".mp4")
        fades = []
        if i > 0:
            fades.append(f"afade=t=in:st=0:d={AFADE}")
        fades.append(f"apad=whole_dur={d:.3f}")
        if i < len(rows) - 1:
            fades.append(f"afade=t=out:st={d - AFADE:.3f}:d={AFADE}")
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{fs / FPS:.3f}", "-i", a.src, "-map", "0:v:0", "-map", "0:a:0",
             "-frames:v", str(fe - fs), "-t", f"{d:.3f}", "-af", ",".join(fades)] + VENC
            + ["-preset", "slow", "-crf", "18"] + AENC + ["-movflags", "+faststart", out])
        part = [[max(c[0], s) - s, min(c[1], e) - s, c[2]] for c in cues if s <= c[0] < e]
        used += len(part)
        if cues:
            write_vtt(part, os.path.splitext(out)[0] + ".vtt")
        print(f"{name}：{ts(s)} → {ts(e)}（{d:.2f} 秒，字幕 {len(part)} 行）")
    if cues:
        print(f"字幕總行數 {len(cues)}，分到各講 {used} 行（{'一致 ✓' if used == len(cues) else '不一致 ✗'}）")


# ---------- check ----------
def cmd_check(a):
    ok = True
    for f in a.files:
        p = probe(f)
        v = next(s for s in p["streams"] if s["codec_type"] == "video")
        au = [s for s in p["streams"] if s["codec_type"] == "audio"]
        size = int(p["format"]["size"]) / 1e6
        spec = (v["width"], v["height"], v["r_frame_rate"], v["codec_name"]) == (W, H, f"{FPS}/1", "h264") and au \
            and au[0]["codec_name"] == "aac" and au[0]["sample_rate"] == "48000" and au[0]["channels"] == 2
        lufs = measure_lufs(f)["input_i"]
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-vf", "blackdetect=d=0.1:pix_th=0.10",
                            "-an", "-f", "null", "-"], capture_output=True, text=True)
        blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)
        print(f"■ {os.path.basename(f)}｜{float(p['format']['duration']):.2f} 秒｜{size:.1f} MB｜"
              f"{v['width']}x{v['height']} {v['r_frame_rate']} {v['codec_name']}｜"
              f"{au[0]['codec_name'] if au else '無聲音'} {au[0].get('sample_rate') if au else ''}Hz {au[0].get('channels') if au else ''}ch｜"
              f"{lufs} LUFS｜規格{'✓' if spec else '✗'}")
        for b in blacks:
            print(f"   黑畫面 {float(b[0]):.2f}–{float(b[1]):.2f} 秒（確認是不是片頭片尾本身的淡入淡出）")
        if size > a.max_mb:
            print(f"   ✗ 超過 {a.max_mb} MB")
            ok = False
        ok = ok and bool(spec)
    if a.srt:
        cues = read_srt(a.srt)
        multi = [i + 1 for i, c in enumerate(cues) if "\n" in c[2]]
        long_ = [(i + 1, c[2]) for i, c in enumerate(cues) if len(c[2]) > SUB_MAX]
        over = [i + 1 for i in range(len(cues) - 1) if cues[i][1] > cues[i + 1][0] + 1e-3]
        print(f"■ 字幕 {os.path.basename(a.srt)}：{len(cues)} 行｜兩行以上 {len(multi)}｜超過 {SUB_MAX} 字 {len(long_)}｜時間重疊 {len(over)}")
        for no, x in long_[:20]:
            print(f"   超長 #{no}：{x}")
        if multi or over:
            ok = False
    print("驗收結果：" + ("通過 ✓" if ok else "有問題 ✗，見上方"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    p = sp.add_parser("pauses"); p.add_argument("src"); p.add_argument("--out")
    p.add_argument("--noise", type=float, default=-35); p.add_argument("--min", type=float, default=0.35)
    p.add_argument("--at", help="檢查這些時間點是否在停頓裡，逗號分隔"); p.set_defaults(f=cmd_pauses)

    p = sp.add_parser("cut"); p.add_argument("--edl", required=True); p.add_argument("--base", default="")
    p.add_argument("--out", required=True); p.add_argument("--work", default="work"); p.add_argument("--keep", action="store_true")
    p.set_defaults(f=cmd_cut)

    p = sp.add_parser("retime"); p.add_argument("--words", required=True, help="whisper 的 json（含逐字時間）")
    p.add_argument("--lines", required=True, help="講師校對完的字幕文字，一行一條"); p.add_argument("--out", required=True)
    p.add_argument("--offset", help="所有時間加上這個值（例如聽寫的是剪接版以外的檔）")
    p.add_argument("--s2t", action="store_true", help="聽寫是簡體字時，先轉成繁體再對"); p.set_defaults(f=cmd_retime)

    p = sp.add_parser("main"); p.add_argument("--rec", required=True, help="cut 產出的錄音剪接版")
    p.add_argument("--pages", required=True); p.add_argument("--slides", default="")
    p.add_argument("--inserts"); p.add_argument("--base", default=""); p.add_argument("--srt")
    p.add_argument("--pip", choices=["rec", "none"], default="rec")
    p.add_argument("--pip-filter", default="", help="小窗前處理，例如 crop=ih*16/9:ih（裁掉 Zoom 畫面邊框）")
    p.add_argument("--font", default="Noto Sans CJK TC"); p.add_argument("--font-size", type=int, default=30)
    p.add_argument("--lufs", type=float, default=-19.4); p.add_argument("--crf", type=int, default=18)
    p.add_argument("--out", required=True); p.add_argument("--work", default="work"); p.add_argument("--keep", action="store_true")
    p.set_defaults(f=cmd_main)

    p = sp.add_parser("finalize"); p.add_argument("--main", required=True); p.add_argument("--intro"); p.add_argument("--outro")
    p.add_argument("--srt", help="正片時間軸的字幕，會換算成完整版時間軸"); p.add_argument("--xfade", type=float, default=0.5)
    p.add_argument("--lufs", type=float, help="預設＝正片量到的響度"); p.add_argument("--crf", type=int, default=18)
    p.add_argument("--max-mb", type=float, default=100); p.add_argument("--out", required=True); p.add_argument("--work", default="work")
    p.set_defaults(f=cmd_finalize)

    p = sp.add_parser("split"); p.add_argument("--src", required=True); p.add_argument("--cuts", required=True)
    p.add_argument("--srt"); p.add_argument("--outdir", required=True); p.set_defaults(f=cmd_split)

    p = sp.add_parser("check"); p.add_argument("files", nargs="+"); p.add_argument("--srt")
    p.add_argument("--max-mb", type=float, default=100); p.set_defaults(f=cmd_check)

    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
