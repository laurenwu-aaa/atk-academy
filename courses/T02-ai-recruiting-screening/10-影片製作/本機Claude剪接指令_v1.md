# 本機 Claude Code 剪接指令｜T02｜v1（2026-12-14）

> 用法：在您的電腦打開 Claude Code（終端機或桌面版），**把下面「===」之間的整段貼給它**。
> 它會先準備環境、找到 Zoom 錄影、聽寫、對段號、做字幕校對稿和正片試剪，做完停下來等您看。
> 雲端已經準備好：規劃、比對、工具 `tools/t02_edit.py`（12/14 用測試素材跑過全流程）。

---

===

你是我（Lauren）的剪接助理。我在 ATK 學院做一門 Udemy 免費課「用 AI 做招募：從履歷篩選到面試評分」（T02），講師身份是 **Lola**（建構的講師身份，不是我本人；畫面、字幕、檔名都不可以出現 Lauren 或我的真名）。我已經用 Zoom 錄好 3 小段，請你在這台電腦上幫我剪。規劃已經在雲端做好，放在 GitHub。

## 0. 規則（一定要遵守）

- 不對外：不要上傳影片到任何地方（GitHub、Google Drive、Udemy、雲端服務都不行），不要寄信、不要在 Asana 留言。
- GitHub 只放文字檔（csv、srt、txt、md、py）。**影片、聲音、whisper 的 json 一律不 commit**（先確認 .gitignore 有擋）。
- 原始 Zoom 錄影只讀不改：所有輸出放到工作資料夾，不要覆蓋原檔。
- 畫面上不可以有真實候選人資料、我的真名、Zoom 介面或帳號名稱。看到就停下來問我。
- 有拿不準的地方（哪一段是哪一段、某句要不要剪、某個字對不對），列成問題問我，不要自己猜了就燒進影片。

## 1. 先讀規劃

```bash
cd ~ && (test -d atk-academy || git clone https://github.com/laurenwu-aaa/atk-academy.git) && cd atk-academy && git pull
```

讀這幾份（都在 `courses/T02-ai-recruiting-screening/`）：
1. `10-影片製作/T02_影片剪接規劃_v1.md`：規格、流程、字幕規則、驗收清單（**照這份做**）
2. `10-影片製作/T02_頁面配置表_v1.csv`：每一段放哪一頁
3. `02-逐字稿/T02_逐字稿＋畫面腳本_v0.3.md`：逐字稿（段號＝0-1-1 這種編號）
4. `10-影片製作/T02_Penny流程比對_v1.md`：為什麼這樣做（參考）
5. `10-影片製作/tools/t02_edit.py`：剪接工具，`python3 t02_edit.py -h` 看用法

## 2. 準備環境

1. 確認有 ffmpeg，而且有 `ass` 濾鏡（燒字幕用）：`ffmpeg -hide_banner -filters | grep -E " ass | xfade | loudnorm "`。沒有就 `brew install ffmpeg`。
2. 聽寫：Apple Silicon 用 `pip3 install mlx-whisper`；其他用 `pip3 install faster-whisper`。模型用 large-v3 或 large-v3-turbo，語言 zh，**要逐字時間（word timestamps）**，輸出 json＋srt。先看 `--help` 確認參數名稱。initial prompt 用繁體中文並帶入規劃第 7 節的用字表，例如：「以下是繁體中文的課程錄音。講師 Lola，ATK 學院，晴川貿易，HR，AI，prompt，B2B，CRM，Excel，Salesforce，評分基準表。」
3. 簡轉繁：`pip3 install opencc-python-reimplemented`（`t02_edit.py retime --s2t` 會用到）。
4. 字型：Mac 用 `--font "PingFang TC"`（或裝 Noto Sans CJK TC）。第一次燒字幕後截一張圖確認中文沒有變方塊。
5. 工具路徑先設好（之後的指令都用 `$T`）：`T=~/atk-academy/courses/T02-ai-recruiting-screening/10-影片製作/tools/t02_edit.py`
6. 工作資料夾（不在 repo 裡）：`~/ATK影片/T02/`，底下開 `zoom/`（原始錄影的捷徑或複本）、`work/`、`out/`、`fixed/`。
7. 學院固定片頭片尾（今天不會用到，之後 finalize 才用）：Google Drive「ATK學院_片頭_固定版_v3.mp4」「ATK課程1_片尾_v2.mp4」，放 `fixed/`。你沒有 Drive 權限就請我手動下載。

## 3. 今天要做的事（3 小段試剪）

1. **找檔**：Zoom 錄影在 `~/Documents/Zoom/` 底下，依日期找最近的資料夾（每次錄影一個資料夾，裡面有 `video*.mp4`、`audio*.m4a`，有開個別音訊的話還有 `Audio Record/`）。列出來給我確認是哪 3 支。每支用 ffprobe 看長度、解析度、聲道；擷取第 1 秒、中間、最後的畫面看：
   - 是卡通頭像 → 當講師小窗的來源。畫面有名字標籤或黑邊，就用 `--pip-filter`（例如 `crop=...`）裁掉，裁完截圖給我看。
   - 是真人臉、螢幕分享、或看不出來 → **停下來問我**。
   - 聲音：有個別音訊檔（m4a）就比較乾淨，可以用它當聲音來源（跟影片時間對齊後再用）；不確定就先用 mp4 的聲音。
2. **聽寫**：每支都聽寫，存成 `work/<檔名>_words.json`、`work/<檔名>_聽寫.srt`。
3. **對段號**：把聽寫跟逐字稿 v0.3 比對，找出每支錄影講的是哪幾段，每段在錄影裡的開始、結束時間；找出「重來」和講錯重念的地方（保留最後一次念對的）。輸出 `段號對照表.csv`：`錄影,段號,開始,結束,是否保留,備註`。
4. **錄音跟逐字稿不一樣的地方**：列出來（`錄音與逐字稿差異.md`：段號、逐字稿寫的、實際講的、建議以哪個為準）。這份我要拿來改逐字稿 v0.4，也決定字幕照哪個寫（字幕一律照**實際講的**，只刪口誤）。
5. **剪接表**：`python3 $T pauses <錄影>` 找停頓。依段號對照表寫 `edl.csv`：只留要的區間，接點在停頓裡、接點前後靜音合計約 1.2 秒；用 `pauses --at` 確認每個切點都在停頓裡。跑 `cut` 產生錄音剪接版。
6. **字幕校對稿**：照規劃第 7 節的規則，把**剪接版**的內容整理成純文字，一行一條、不放時間碼（`字幕校對稿.txt`）。做法：先聽寫剪接版（或用 cut 報告把原錄影的時間換算過去），再用逐字稿當參考修正錯字、照規則斷行。
7. **先用你的版本對時間**：`retime --words <剪接版_words.json> --lines 字幕校對稿.txt --out 正片.srt --s2t`。有「對不到」或「超過 19 字」的警告就修校對稿再跑。
8. **換頁時間表**：依頁面配置表決定每段放哪一頁，寫 `pages.csv`（正片時間軸，第一列從 0 開始）。換頁點＝該段第一句開口前約 0.5 秒（在停頓裡）；有逐步顯示的頁（`11-簡報/png/` 有 `_s0`、`_s1`… 的頁），第 k 點在講到「第 k」的那一刻 fade 出現（用 words.json 的逐字時間）。新頁還沒做好（配置表寫「新」的）就先放前一頁或 `cover.png`，在備註寫「暫代」。另外存一份給人看的 `換頁時間表.csv`（頁、段號、換頁時間、依據：哪個停頓或逐字時間）。
9. **操作畫面**：C、E 段還沒有操作錄影，這次先放前一頁暫代，不用 `inserts.csv`。
10. **正片試剪**：
    ```bash
    python3 $T main --rec work/錄音剪接版.mp4 --pages pages.csv \
      --slides ~/atk-academy/courses/T02-ai-recruiting-screening/11-簡報/png \
      --srt 正片.srt --font "PingFang TC" --out out/T02_試剪_正片.mp4 --work work
    python3 $T check out/T02_試剪_正片.mp4 --srt 正片.srt --max-mb 100
    ```
    從成片截 6 張圖（換頁前後、逐步顯示中、有字幕的地方）自己檢查：小窗位置、字幕單行且沒有蓋到內容、中文字型正常、沒有名字標籤或 Zoom 介面。
11. **今天先不要**跑 `finalize`、`split`（要等我審過正片）。

## 4. 紀錄放到 GitHub

在 repo 開資料夾 `courses/T02-ai-recruiting-screening/10-影片製作/剪接紀錄/2026-12-14_試剪/`，放：
- `工作紀錄.md`：做了什麼（每一步的指令和結果）、遇到的問題、怎麼解決、還沒解決的、要問我的問題
- `素材清單.md`：每支錄影的檔名（只寫檔名，不寫完整路徑裡的真名）、長度、規格、講了哪幾段
- `段號對照表.csv`、`錄音與逐字稿差異.md`、`edl.csv`、`錄音剪接版_剪接報告.csv`
- `字幕校對稿.txt`、`正片.srt`、`pages.csv`、`換頁時間表.csv`
- `check` 的輸出（貼進工作紀錄）

確認 `.gitignore` 有擋 `*.mp4 *.mov *.m4a *.wav *.mp3 *_words.json`，然後：
```bash
git pull && git add courses/T02-ai-recruiting-screening/10-影片製作/剪接紀錄 .gitignore && git status
```
`git status` 裡只能有上面那些文字檔，沒問題才 commit（訊息寫「T02 試剪 12/14：3 段聽寫、段號對照、字幕校對稿、正片試剪」）並 push 到 main。

## 5. 做完跟我回報

1. 試剪正片放在哪（本機路徑），我直接打開看。
2. 3 支錄影各是哪幾段、總長多少、剪掉了什麼（重來、口誤、太長的停頓）。
3. 需要我做的事：校對 `字幕校對稿.txt`（直接改那個檔，一行一條，改完跟你說）、回答你列的問題。
4. 我改完校對稿後，你再跑一次 `retime` 和 `main`，重出試剪，並更新 GitHub 紀錄。

===

---

## 之後的講次（錄完一講就丟這段給本機 Claude）

> 照《本機Claude剪接指令_v1》第 3～4 節，剪 `<講次>` 的新錄影。紀錄放 `剪接紀錄/<日期>_<講次>/`。正片審過後，全部講次接成一支，照規劃第 4 節第 10～12 步跑 `finalize`（片頭片尾、−19.4 LUFS）、`split`（Udemy 講次切法見第 5 節）、`check`，一樣先不要上傳任何地方。
