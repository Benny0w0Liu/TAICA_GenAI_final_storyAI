# StoryAI

**結合生成式 AI 的互動式繪本自動生成系統**

StoryAI 讓使用者只需輸入故事主題、主角、風格與頁數，即可自動完成故事文字、角色設定、插畫提示詞、AI 插畫、圖文排版與 PDF 下載。使用者無須具備繪圖或程式設計能力，也能產出可逐頁閱讀的電子繪本。

<p>
  <a href="https://youtu.be/vxwGIMK3wIM">YouTube Demo</a>
  &nbsp;|&nbsp;
  <a href="https://colab.research.google.com/drive/1BFucMOkbHG5nyjQjdd9gEYiPaeyK-YEE?usp=sharing">Open in Google Colab</a>
</p>

![Gradio 繪本介面](img/image9.png)

---

## 專案重點

- 使用 **Groq LLM** 生成結構化故事、角色資料及分頁內容
- 使用 **Stable Diffusion 1.5 / SDXL** 依 GPU 記憶體自動生成封面與插畫
- 支援 **3-6 頁**繪本
- 固定角色外觀與插畫風格，降低不同頁面的角色漂移
- 使用 **Pillow** 排版繁體中文字型、封面與每頁內容
- 使用 **Gradio** 提供繪本預覽、翻頁與 PDF 下載介面
- 輸出逐頁 PNG、`story.json` 與 `storybook.pdf`

## 系統流程

```text
使用者輸入
  ├─ 主題
  ├─ 主角
  ├─ 整體風格
  └─ 頁數
        │
        ▼
Groq API：生成故事 JSON
  ├─ 標題與摘要
  ├─ 角色與固定外觀
  ├─ 分頁文字
  └─ 英文插畫提示詞
        │
        ▼
Stable Diffusion：生成封面與插畫
  ├─ 20GB 以下 VRAM：SD 1.5
  └─ 20GB 以上 VRAM：SDXL（失敗時降級 SD 1.5）
        │
        ▼
Pillow：整合文字與圖片
        │
        ▼
Gradio：逐頁閱讀、翻頁、下載 PDF
```

---

## 使用技術

| 類別 | 技術 |
|---|---|
| 文字生成 | Groq API、預設模型 `qwen/qwen3.8-27b` |
| 圖像生成 | Hugging Face Diffusers、Stable Diffusion 1.5、SDXL |
| 圖像與排版 | PyTorch、Pillow、Noto CJK 字型 |
| 使用者介面 | Gradio |
| 執行環境 | Google Colab、CUDA GPU |

---

## 在 Google Colab 執行

### 1. 建立 GPU Runtime

在 Colab 開啟 `GenAI_final_StoryAI.ipynb`，並選擇：

**Runtime → Change runtime type → GPU**

### 2. 安裝依賴

從 GitHub 取得專案後執行：

```python
!git clone https://github.com/Benny0w0Liu/TAICA_GenAI_final_storyAI.git
%cd TAICA_GenAI_final_storyAI

!pip install -r requirements-colab.txt
!pip install gradio
!apt-get -qq install fonts-noto-cjk
```

Colab 已預載 PyTorch；請勿移除其現有的 GPU/PyTorch 安裝後再另外覆蓋。

### 3. 設定 API Key

在 Colab 左側的 **Secrets** 新增：

| Secret 名稱 | 用途 |
|---|---|
| `GROQ_API_KEY` | 呼叫 Groq LLM |
| `HF_TOKEN` | 下載需要授權的 Hugging Face 模型（可選） |

允許 Notebook 存取 Secret，並在程式中載入：

```python
from google.colab import userdata
import os

os.environ["GROQ_API_KEY"] = userdata.get("GROQ_API_KEY")

# 若需要存取受授權限制的模型
from huggingface_hub import login

hf_token = userdata.get("HF_TOKEN")
if hf_token:
    login(token=hf_token)
```

### 4. 開啟完整介面

執行 Notebook 中的 `Gradio Demo` 區段，設定主題、主角、風格及頁數後按下生成按鈕。

---

## 在 Python 中使用核心函式

將 `storybook.py` 上傳至 Colab 或將專案掛載到工作目錄後，可直接呼叫以下函式：

```python
from storybook import (
    generate_story,
    generate_illustrations,
    create_picture_book,
)

story = generate_story(
    theme="森林裡的友情",
    protagonist="小兔米米，喜歡幫助朋友",
    style="溫暖、柔和的水彩繪本",
    page_count=6,
)

illustration_paths = generate_illustrations(
    story,
    output_dir="/content/storybook",
)

book = create_picture_book(
    story,
    illustration_paths,
    output_dir="/content/storybook",
)

print(book["pdf"])
print(book["story_json"])
```

可透過參數指定其他 Groq 模型：

```python
story = generate_story(
    theme="海底探險",
    protagonist="勇敢的小章魚",
    style="明亮的兒童繪本",
    page_count=5,
    model="可用的-Groq-模型名稱",
)
```

---

## 核心函式

| 函式 | 功能 |
|---|---|
| `generate_story(...)` | 呼叫 Groq，產生標題、角色、分頁文字及英文插畫提示詞 |
| `generate_illustrations(...)` | 產生封面與逐頁插畫；依 VRAM 選擇或降級圖像模型 |
| `create_picture_book(...)` | 排版封面與故事頁，輸出 PNG、PDF 和 JSON |

---

## 檔案結構

```text
.
├── GenAI_final_StoryAI.ipynb  # Colab 完整介面與示範流程
├── storybook.py               # 故事、插畫與繪本排版核心函式
├── requirements-colab.txt     # Colab 文字、圖像與工具相依套件
├── instruction.md             # 專案需求與系統規格
├── report.md                  # 專案開發報告與成果說明
├── img/                       # Demo 與開發截圖
└── README.md
```

---

## 圖像生成與降級策略

| Colab 狀態 | 圖像模型策略 |
|---|---|
| 無 CUDA GPU | 拋出提示，要求切換至 GPU Runtime |
| VRAM 低於 20GB | 優先使用 SD 1.5 |
| VRAM 20GB 以上 | 優先嘗試 SDXL |
| SDXL 載入失敗 | 自動降級使用 SD 1.5 |

實際可用性會受到 Colab GPU 型號、顯示記憶體、免費配額及 Hugging Face 模型授權影響。

---

## 輸出成果

成功完成後，預設會產生：

| 檔案 | 說明 |
|---|---|
| `cover.png` | 原始封面插畫 |
| `page_01.png`～`page_NN.png` | 原始逐頁插畫 |
| `book_cover.png` | 含標題文字的封面 |
| `book_page_01.png`～`book_page_NN.png` | 含故事文字的繪本頁 |
| `storybook.pdf` | 可下載與閱讀的完整繪本 |
| `story.json` | 完整故事結構化資料 |

---

## 開發歷程與展示

專案開發過程包含：

1. 使用 Copilot 與 Notebook AI 工具建立核心函式。
2. 修正 Groq 回傳過長或截斷的 JSON 結構。
3. 限制分頁文字與圖像 Prompt 長度。
4. 固定角色外觀、插畫風格及不含文字的生成要求。
5. 加入 CUDA 顯示記憶體偵測與 SDXL/SD 1.5 降級機制。
6. 使用 Noto CJK 字型與 Pillow 完成繁體中文排版。
7. 建立 Gradio 翻頁介面與 PDF 下載功能。

### 環境設定與模型設定

![設定環境](img/image6.png)
![設定 Groq API Key 與模型](img/image7.png)

### 文字、圖像與排版流程

![繪本生成流程](img/image8.png)

### Gradio Demo

![Gradio 介面示範](img/image-1.png)
![繪本閱讀示範](img/image.png)
![繪本成果示範](img/image-2.png)

---

## 限制與注意事項

- Colab 免費版的 GPU 型號、VRAM 與執行時間不保證固定。
- 圖像生成需要較長的等待時間，且頁數越多成本越高。
- 同一角色在不同頁面仍可能出現姿勢、臉部或服裝差異。
- Groq 的可用模型、額度與速率限制可能隨時變動。
- 圖像模型下載速度與授權狀態取決於 Hugging Face。
- Colab 與 Gradio 的臨時連線不適合作為永久線上服務。

## 未來改進

- 支援逐頁故事文字預覽、編輯與局部重生成
- 支援自訂封面、圖片尺寸與角色參考圖
- 加入生成歷史與雲端儲存
- 支援語音朗讀與互動選擇分支
- 建立自動化測試與使用者體驗評估
