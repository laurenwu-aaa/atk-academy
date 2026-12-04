"""逐字稿長度統計：python3 count_script.py <逐字稿.md> [--write]
以每分鐘 230 字估；--write 會把統計表寫回逐字稿的「長度統計」段。"""
import re, sys
RATE = 230
TARGET = {'0-1': 240, '1-1': 300, '1-2': 300, '1-3': 240, '2-1': 300,
          '2-2': 240, '3-1': 270, '3-2': 60, 'B': 45}

def parse(path):
    cur, data = None, {}
    for line in open(path, encoding='utf-8'):
        m = re.match(r'### (\d-\d) ', line) or (re.match(r'### 加碼', line) and ['', 'B'])
        if m:
            cur = m[1]; data[cur] = [0, 0]; continue
        if line.startswith('## '):
            cur = None
        if cur:
            seg = re.match(r'\| ((\d-\d-\d+)|(B-\d+)) \|', line)
            if seg:
                cells = [c.strip() for c in line.strip().strip('|').split('|')]
                data[cur][0] += len(re.sub(r'\s', '', cells[3])); data[cur][1] += 1
    return data

def table(data):
    out = ["| 講次 | 段數 | 字數 | 估計長度 | 目標 | 比例 | ±20% |", "|---|---|---|---|---|---|---|"]
    tot = tt = tc = ts = 0
    for k, (chars, segs) in data.items():
        sec = chars / RATE * 60; t = TARGET.get(k, sec); r = sec / t
        tot += sec; tt += t; tc += chars; ts += segs
        out.append(f"| {k} | {segs} | {chars} | {int(sec//60)}:{int(sec%60):02d} | {int(t//60)}:{int(t%60):02d} | {r:.2f} | {'符合' if 0.8 <= r <= 1.2 else '不符合'} |")
    out.append(f"| 合計 | {ts} | {tc} | {int(tot//60)}:{int(tot%60):02d} | {int(tt//60)}:{int(tt%60):02d} | {tot/tt:.2f} | |")
    return "\n".join(out)

if __name__ == '__main__':
    p = sys.argv[1]; t = table(parse(p)); print(t)
    if '--write' in sys.argv:
        s = open(p, encoding='utf-8').read()
        s = re.sub(r'（由 `10-影片製作/tools/count_script.py` 產生，見下方）|\| 講次 \| 段數 \|.*?\n\| 合計 \|[^\n]*', '（由 `10-影片製作/tools/count_script.py` 產生）\n\n' + t, s, count=1, flags=re.S)
        open(p, 'w', encoding='utf-8').write(s)
