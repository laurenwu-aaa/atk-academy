# Claude Code 可以串接哪些工具來做影片後製｜v0.2（2026-12-04）

> 結論先講：**最穩的組合是「Claude Code＋ffmpeg 腳本合成」＋「HeyGen API 產生虛擬人物」＋「Udemy 直接上傳 .vtt 字幕」**。這三樣在這個雲端環境就能做（HeyGen 需要你提供 API key）。剪映、Premiere 這類桌面軟體，Claude Code 不能直接操作畫面，但可以幫你準備好匯入用的字幕與剪輯清單。

---

## 1. 已確認可用（這個雲端 session 實測過）

| 工具 | 能做什麼 | 狀態 |
|---|---|---|
| **ffmpeg** | 剪接、疊圖（子母畫面）、音量統一、轉檔、字幕封裝 | 已安裝並實測（`tools/build_lecture.py`）|
| **Python（Pillow、openpyxl、python-pptx）**| 產生簡報頁圖片、Excel 計算表、PowerPoint 簡報 | 已安裝；計算表已產出並驗算 |
| **LibreOffice（無畫面模式）**| 把 PPTX 簡報轉成 PNG／PDF、驗算 Excel 公式 | 已安裝；已用來驗算計算表 |
| **GitHub** | 存放所有稿件與工具，版本紀錄 | 已使用（本分支）|
| **Google Drive／Sheets 連接器** | 把模板轉成 Google 試算表、從 Drive 取檔 | 已連接（尚未用於本課）|

## 2. 需要你提供帳號或 API key 才能串

| 工具 | 用途 | 怎麼接 | 備註 |
|---|---|---|---|
| **HeyGen API** | 用你的錄音產生口型同步的虛擬人物影片 | 官方 API 支援「audio to video」：上傳音檔（MP3／WAV，單檔 ≤32MB）或給公開網址，一次最多 30 分鐘，完成後下載影片。我可以用你存在環境裡的 API key 自動送出與下載 | 需付費方案；key 透過安全表單存入環境，我看不到內容 |
| **D-ID、Synthesia** | 同上（替代 HeyGen）| 都有 API；未實測 | — |
| **Canva** | 封面圖、簡報設計 | 這個 session 列有 Canva 連接器，但需要你在 claude.ai 連接器設定中授權 | 授權後我才能用 |

## 3. 只能在你的電腦上用（Claude Code 本機版或遠端連線你的資料夾）

| 工具 | Claude Code 能做 | 限制 |
|---|---|---|
| **剪映／CapCut** | 我產生 `.srt` 字幕、剪輯清單，你匯入 | 沒有官方 API，無法由我直接操作 |
| **DaVinci Resolve** | 外部 Python 腳本控制時間軸、匯入素材、輸出 | 外部腳本控制需要付費版 Studio；免費版 21.1 起移除了大部分腳本功能（依第三方報導，未在官方文件確認）|
| **Adobe Premiere Pro** | 社群有 MCP／腳本工具 | 非官方、需在本機安裝 |
| **OBS Studio** | 透過內建 WebSocket 控制錄影開始／停止、切換場景 | 需在你的電腦上執行 |
| **VTube Studio** | 虛擬人物方案②，可用 API 控制角色 | 需在你的電腦上執行 |

> 本機做法：在你的 Mac 上用 Claude Code（桌面 app 或終端機），或在這個雲端 session 透過 Remote Control 連到你電腦上的一個資料夾。影片檔很大，在本機處理比上傳到雲端快。

## 4. 不建議

| 工具 | 原因 |
|---|---|
| AI 合成聲音（ElevenLabs 等）代替你講課 | Udemy 不接受完全由 AI 生成的課，也要求揭露；本課用你本人聲音較安全 |
| 把大影片檔放進 GitHub | 檔案太大、不適合版本控管；GitHub 只放稿件與腳本 |

## 5. 檔案怎麼在你和我之間傳

| 方式 | 適合 |
|---|---|
| Google Drive（已連接）| 錄音、簡報、成片 |
| 你的電腦資料夾（Remote Control）| 大量影片檔，處理最快 |
| GitHub | 只放稿件、模板、腳本 |

## 6. 建議下一步

1. 選虛擬人物方案（建議 HeyGen）；如果選 HeyGen，我會請你用安全表單提供 API key。
2. 決定檔案傳遞方式（建議 Google Drive 資料夾「T02_素材」）。
3. 12/9～12/10 我先用你試錄的 1 段跑一次完整流程，產出樣片給你看。

---

## 來源

- HeyGen audio to video：https://developers.heygen.com/docs/audio-to-video
- DaVinci Resolve 免費版腳本變更（Puget Systems）：https://www.pugetsystems.com/?p=49790
- Blackmagic 論壇（外部腳本需 Studio）：https://forum.blackmagicdesign.com/viewtopic.php?p=438043
- Udemy Course Quality Checklist：Use of AI：https://support.udemy.com/hc/en-us/articles/30999984483607-Course-Quality-Checklist-Use-of-AI
- Udemy GenAI 原則：https://teach.udemy.com/genai-principles/
- Udemy 社群（AI 揭露規定說明）：https://community.udemy.com/en/discussion/161910/ai-policy-clarification-course-quality-standards-and-new-disclosure-requirements
- Udemy Test Video：https://teach.udemy.com/recording/check-your-quality-with-test-video/
