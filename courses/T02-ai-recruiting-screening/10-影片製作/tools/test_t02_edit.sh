#!/usr/bin/env bash
# 用假素材跑一次 t02_edit.py 全流程（pauses → cut → retime → main → finalize → split → check）
# 用法：bash test_t02_edit.sh [輸出資料夾]   （需要 ffmpeg；簡報圖用 ../../11-簡報/png）
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; T="$HERE/t02_edit.py"; SL="$HERE/../../11-簡報/png"
S="${1:-$(mktemp -d)}"; mkdir -p "$S/rec"; cd "$S"
for n in 1 2; do
  ffmpeg -v error -y -f lavfi -i testsrc2=s=1920x1080:r=30:d=40 \
    -f lavfi -i "anoisesrc=d=40:a=0.3,volume='if(lt(mod(t,8),6),1,0)':eval=frame" \
    -c:v libx264 -preset ultrafast -c:a aac -ar 32000 -ac 1 -shortest rec/zoom_$n.mp4
done
ffmpeg -v error -y -f lavfi -i color=c=0x332266:s=1280x720:r=25:d=7 -f lavfi -i "sine=f=440:d=7,volume=2" -c:v libx264 -c:a aac -shortest intro.mp4
ffmpeg -v error -y -f lavfi -i color=c=0x223366:s=1280x720:r=25:d=7 -f lavfi -i "sine=f=330:d=7,volume=0.2" -c:v libx264 -c:a aac -shortest outro.mp4
python3 "$T" pauses rec/zoom_1.mp4 --at 6.5,3
printf 'src,in,out,note\nrec/zoom_1.mp4,0,6.6,0-1-4\nrec/zoom_1.mp4,15.6,22.6,0-1-5\nrec/zoom_2.mp4,0,30.6,1-1\n' > edl.csv
python3 "$T" cut --edl edl.csv --out rec_cut.mp4 --work w
python3 - <<'PY'
import json,re
txt="這也是AI最能幫上你忙的地方我講三個優點第一它不會累第一份跟第八十七份用的都是同一套規則第二它非常會找證據"
w=[];t=0.5
for tok in re.findall(r"AI|.",txt):
    w.append({"word":tok,"start":round(t,3),"end":round(t+0.22,3)});t+=0.25
json.dump({"segments":[{"words":w}]},open("words.json","w"),ensure_ascii=False)
open("lines.txt","w").write("這也是 AI 最能幫上你忙的地方\n我講三個優點\n第一 它不會累\n第一份跟第八十七份\n用的都是同一套規則\n第二 它非常會找證據\n")
PY
printf 'start,image,transition,note\n0,P1_s0.png,cut,\n2.0,P1_s1.png,fade,\n4.0,P1_s2.png,fade,\n5.5,P1_s3.png,fade,\n6.6,P2.png,cut,\n13.6,P8.png,cut,\n' > pages.csv
printf 'start,end,src,src_in,note\n25,35,rec/zoom_2.mp4,0,操作畫面\n' > inserts.csv
python3 "$T" retime --words words.json --lines lines.txt --out subs.srt
python3 "$T" main --rec rec_cut.mp4 --pages pages.csv --slides "$SL" --inserts inserts.csv --srt subs.srt --out main.mp4 --work w
python3 "$T" finalize --main main.mp4 --intro intro.mp4 --outro outro.mp4 --srt subs.srt --out full.mp4 --work w
printf 'no,start,end,file\n1,0,20.1,01_test\n2,20.1,,02_test\n' > cuts.csv
python3 "$T" split --src full.mp4 --cuts cuts.csv --srt full.srt --outdir lectures
python3 "$T" check full.mp4 lectures/*.mp4 --srt full.srt
echo "測試輸出在：$S"
