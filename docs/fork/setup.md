# 本機安裝與設定

在 Windows 上用 VideoLingo 加本機 Ollama 產生雙語字幕，完全不用雲端服務，也就沒有費用與額度限制。

## 1. 硬體需求與注意事項

以實際使用的機器為例：NVIDIA RTX 5060 Ti（16 GB 顯示記憶體）、約 32 GB 系統記憶體。

- **16 GB 顯示記憶體足夠**，但要**依序**使用 GPU：語音辨識（Qwen3-ASR、Demucs）跑完再載入翻譯模型，不要同時載入；必要時先用 `ollama stop <模型名稱>` 卸載翻譯模型。
- **RTX 50 系列（Blackwell，計算能力 `sm_120`）需要 CUDA 12.8 以上建置的 PyTorch**（PyTorch 2.7.0 起支援）。安裝後在 VideoLingo 的 Python 環境確認：

  ```powershell
  .venv\Scripts\python.exe -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_arch_list())"
  ```

  結果要是 `True`，且清單含 `sm_120`。實測一鍵安裝會裝到 PyTorch 2.8.0+cu128，符合需求。
- 翻譯模型與桌面程式共用顯示卡：閒置時系統約占 2 GB。模型若被擠到 CPU（`ollama ps` 的 PROCESSOR 欄出現 CPU），速度會大幅下降。

## 2. 安裝

1. 安裝 [Ollama](https://ollama.com)，下載翻譯模型。目前使用 `hf.co/unsloth/gemma-4-31B-it-GGUF:UD-IQ3_XXS`（約 12 GB，可完整放進 16 GB 顯示卡）。
2. 取得本專案，執行 `OneKeyStart.bat`：自動安裝 uv、Python 3.12、相依套件與 FFmpeg，並開啟網頁介面。
3. 語音辨識預設使用本機 **Qwen3-ASR 1.7B＋Qwen3-ForcedAligner 0.6B**（`whisper.backend: 'qwen'`），第一次執行時自動下載。WhisperX 是選用，安裝器不會安裝。
4. 開啟 Demucs 時，第一次會下載 `htdemucs` 模型；燒錄字幕時，第一次會下載繁中字型 Noto Sans TC。

## 3. `config.yaml` 重點設定

```yaml
api:
  key: 'ollama'                          # 任意非空字串
  base_url: 'http://localhost:11434/v1'
  model: '<ollama list 看到的模型名稱>'
  llm_support_json: false
max_workers: 1                           # 本機 LLM 建議 1
summary_length: 2000                     # 本機 LLM 建議調低
target_language: '繁體中文（台灣用語）'    # 只放語言名稱，不要塞規則
translation_style: '人稱代名詞的性別不明時，使用「你」或「你們」，不用「妳」或「妳們」。比喻與慣用語保留原本的意思，用自然的中文表達，不要自行推測或補充劇情。'
demucs: true                             # 有配樂的影片建議開啟
whisper:
  runtime: 'local'                       # 不要選 elevenlabs 或 mai，以免產生費用
  backend: 'qwen'
  language: 'en'                         # en、ja、ko 或 auto
burn_subtitles: true                     # 要燒錄進影片才設 true
```

注意事項：

- **`target_language` 只放語言名稱。** VideoLingo 會把它插進摘要、翻譯、對齊等提示詞的句子中間；翻譯規則要寫在 `translation_style`，它會以獨立段落加進意譯步驟。
- 標有 `*` 的進階設定（例如 `max_workers`、`summary_length`、`pause_*`）不會出現在網頁介面，只能手動修改。
- **處理進行中不要修改設定。**
- 本 fork 額外支援 `exp` 區段，不設定時使用下表的預設值：

  | 設定 | 預設 | 說明 |
  |---|---|---|
  | `exp.reasoning_effort_translate` | `''` | 翻譯兩步送給模型的 `reasoning_effort`；`''` 表示不送，沿用模型預設（Gemma 4 預設會思考） |
  | `exp.reasoning_effort_other` | `none` | 其他步驟（斷句、摘要、縮短、切分）關閉思考 |
  | `exp.temperature` | `''` | 取樣溫度；`''` 表示不送 |

  只有本機端點（localhost）才會送 `reasoning_effort`。這個「混合思考」的預設，讓 31B 完整流程從約 67 分鐘降到約 31 分鐘，翻譯品質沒有可見差異。

## 4. 語言範圍

| 語言 | 狀況 |
|---|---|
| 英文 | 已實測（講話影片、預告片） |
| 日文 | 在 VideoLingo 輸入語言清單內，尚未實測 |
| 韓文 | 不在清單內，需實測；不行時改用備援方案（見 [background.md](background.md)） |

- 翻成中文沒有限制，限制只在輸入語言。
- 本機辨識每段音訊只處理一種主要語言，中英或日英夾雜時，文字與時間軸不一定正確。

## 5. 操作方式

| 方式 | 啟動 | 適合 |
|---|---|---|
| 網頁介面（Streamlit） | 雙擊 `OneKeyStart.bat` | 第一次使用、邊看邊調整 |
| HTTP API | 專案根目錄執行 `uv run start.py --api` | 批次處理、整合其他工具 |

**網頁介面與 API 不要同時使用同一個工作目錄。**

### HTTP API

伺服器監聽 `127.0.0.1:8000`，**沒有身分驗證**，只能留在本機。互動式文件在 `http://127.0.0.1:8000/docs`。

| 端點 | 作用 |
|---|---|
| `POST /input` | 指定來源：本機影片絕對路徑（Windows 寫成 `C:/Videos/video.mp4`）、影片網址或 SRT 字幕檔。回傳 202 只代表已接受 |
| `GET /status` | 查詢進度：`state`、`active`、`step`、`progress`、`error`、輸出檔案 `files` |
| `POST /run` | 開始處理，`stage` 可為 `transcribe`、`subtitles`、`dubbing`、`all` |
| `POST /resume` | 在 `paused` 狀態繼續 |
| `POST /stop` | 要求中止 |
| `GET /files/<檔名>` | 下載輸出檔案 |
| `POST /archive` | 把結果封存到 `history/` |

單部影片：`POST /input` → 輪詢 `/status` 到完成 → `POST /run` → 輪詢到完成 → 取檔 → `POST /archive`。

規則：

- 忙碌時再送請求會得到 409。
- `/input` 預設拒絕非空的 `output/`，處理下一部時要傳 `"existing": "archive"` 或 `"replace"`。
- **改設定不會讓中間檔失效**，想用新設定重做要重新 `/input`。
- 不要在 `/run` 傳 `target_language`，它會覆蓋設定檔裡的「繁體中文（台灣用語）」。
- 已有字幕只想翻譯：`/input` 加上 `"subtitles": "字幕檔的絕對路徑"`，並明確設定 `source_language`。

批次處理的 PowerShell 骨架（未經實測）：

```powershell
$base = "http://127.0.0.1:8000"
$out  = "$HOME\Videos\subs"
New-Item -ItemType Directory -Force $out | Out-Null

function Wait-VL {
    Start-Sleep -Seconds 3
    do { Start-Sleep -Seconds 5; $s = Invoke-RestMethod "$base/status" } while ($s.active)
    if ($s.state -eq "error") { throw "步驟 $($s.step) 失敗：$($s.error)" }
    return $s
}

$i = 0
foreach ($url in Get-Content .\urls.txt) {
    $i++
    Invoke-RestMethod "$base/input" -Method Post -ContentType "application/json" `
        -Body (@{ source = $url; existing = "archive" } | ConvertTo-Json) | Out-Null
    Wait-VL | Out-Null
    Invoke-RestMethod "$base/run" -Method Post -ContentType "application/json" `
        -Body (@{ stage = "all" } | ConvertTo-Json) | Out-Null
    Wait-VL | Out-Null
    Invoke-RestMethod "$base/files/trans.srt" -OutFile "$out\$i-trans.srt"
    Invoke-RestMethod "$base/archive" -Method Post | Out-Null
    Wait-VL | Out-Null
}
```

