# 背景：為什麼選 VideoLingo

## 1. 要解決的問題

用瀏覽器擴充功能看外語影片時，如果字幕來源是 YouTube 自動字幕，會遇到斷句破碎：一句完整的話被切成好幾段，翻譯引擎看不到完整上下文，譯文割裂、語序生硬。

VideoLingo 的做法直接對應這個問題：**不用 YouTube 的字幕，重新辨識語音**，再用 NLP 加 LLM 依語意重新斷句，最後才翻譯。

## 2. 免費方案比較（2026-12 調查）

| 方案 | 是否真的免費 | 限制或問題 |
|---|---|---|
| 沉浸式翻譯 AI 字幕 | 否 | Pro 會員限定，每月 50 部 |
| 雪球雙語 | 否 | 免費版每天 20 分鐘 |
| LocalSub | 否 | 免費版每天 5 部影片；未說明是否會合併破碎字幕 |
| Buttercup | 不確定 | 依賴第三方 API，穩定性與額度未知 |
| **本機流程（VideoLingo＋Ollama）** | **是** | 沒有額度限制，但要先處理影片，無法邊看邊翻 |

結論：想要「邊看邊翻又完全免費」目前沒有符合條件的方案；要完全免費且沒有額度限制，只能全部在自己電腦上跑。

## 3. VideoLingo 的處理流程

1. **下載影片**：內建 yt-dlp，也可以用本機影片檔。
2. **語音辨識**：Qwen3-ASR 加 ForcedAligner，產生帶時間的逐字結果，完全不依賴 YouTube 字幕。
3. **語意斷句**：NLP 加 LLM 依語意切句，不是依時間或字數硬切。
4. **摘要與術語表**：讓整支影片的譯名一致。
5. **三步翻譯**：直譯、反思、意譯。
6. **輸出**：雙語字幕檔，可外掛播放（mpv、VLC）或燒錄進影片。

## 4. 備援方案

| 方案 | 適用情境 | 注意 |
|---|---|---|
| [pyvideotrans](https://github.com/jianchang512/pyvideotrans) | VideoLingo 裝不起來、或要處理不支援的語言（例如韓文） | 有 Windows 預打包版；斷句主要依賴辨識本身，品質不如 VideoLingo 的語意重切；用本機 LLM 時建議把每批翻譯行數設小 |
| 自寫腳本 | 需要完全掌控流程 | 不受輸入語言清單限制，但要自己維護 |
| VideoCaptioner | — | 免費辨識引擎看起來是雲端服務，翻譯也需要 API 金鑰，不列為首選 |

## 5. 參考資料

- VideoLingo：https://github.com/Huanshere/VideoLingo
- VideoLingo HTTP API 說明：https://github.com/Huanshere/VideoLingo/blob/main/docs/api.md
- WhisperX：https://github.com/m-bain/whisperx
- pyvideotrans 使用本機 LLM：https://en.pyvideotrans.com/llmbetter
- PyTorch 與 RTX 50 系列（Blackwell 自 2.7.0 起支援）：https://discuss.pytorch.org/t/rtx-5050-sm-120-support-timeline-when-in-stable-pytorch/224288
- 沉浸式翻譯 AI 字幕：https://immersivetranslate.com/blog/ai_caption_machine_translation_no_more/
