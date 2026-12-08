# 本 Fork 說明

這是 [Huanshere/VideoLingo](https://github.com/Huanshere/VideoLingo) 的個人 fork，**非官方版本**。目標是用本機的 Ollama 模型，免費把英文（以及日文、韓文）影片翻成**繁體中文（台灣用語）**雙語字幕。

授權沿用原專案的 Apache License 2.0（見根目錄 `LICENSE`）。

## 文件

| 文件 | 內容 |
|---|---|
| [setup.md](setup.md) | 本機安裝與設定：硬體需求、Ollama 連線、`config.yaml` 重點設定、GUI 與 HTTP API |
| [background.md](background.md) | 為什麼選 VideoLingo：免費方案比較與備援方案 |

## 和官方版本的差異

### 程式修改

功能放在 fork 專屬的新檔案，官方檔案只加幾行接點，降低日後合併官方更新時的衝突。

| 檔案 | 修改 |
|---|---|
| `core/utils/llm_hooks.py`（新增） | **混合思考**：只在翻譯兩步（`translate_faithfulness`、`translate_expressiveness`）保留模型思考，其他步驟送 `reasoning_effort="none"`；可用 `exp.reasoning_effort_translate`、`exp.reasoning_effort_other` 個別控制。<br>`exp.temperature` 控制取樣溫度。<br>每次 LLM 呼叫（含重試與快取命中）記錄到 `output/log/llm_calls.jsonl`（耗時、token、推理長度、成敗）。<br>伺服器拒絕 `reasoning_effort` 時自動改為不送 |
| `core/utils/ask_gpt.py`（官方） | 只加 3 處接點：import `llm_hooks`、`@llm_hooks.log_attempt` 裝飾器、送出請求前加參數並改用 `llm_hooks.create`；檔案結尾註明修改 |

### 設定（`config.yaml`）

| 設定 | 官方預設 | 本 fork |
|---|---|---|
| `api` | 雲端 API | 本機 Ollama（`http://localhost:11434/v1`） |
| `max_workers`、`summary_length` | 4、8000 | 1、2000（本機模型建議值） |
| `target_language` | 简体中文 | 繁體中文（台灣用語） |
| `translation_style` | 空白 | 人稱性別不明時用「你／你們」；比喻與慣用語保留原意、不補劇情 |
| `demucs` | false | true |
| 字幕樣式 | 中文黃字＋半透明底框、英文白字 | 中文白字、英文淡青綠 `#B8F0E0`，無底框，外框皆為 2 |

## 開發中

分支 `feat/experiment-setup` 收錄尚未併入 main 的工作：

- 實驗與評估工具（模型比較、盲評、自動指標）
- 一鍵處理工具 `run_e2e.py`：從下載到燒錄字幕一次跑完
- 時間軸校正 `fix_timing.py`：改善預告片等配樂多的影片字幕提早出現、停留過長的問題
- 實驗結論與紀錄
