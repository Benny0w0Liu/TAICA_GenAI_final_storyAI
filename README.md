# TAICA_GenAI_final_storyAI

## Colab 核心函式

`storybook.py` 提供三個可在 Google Colab 使用的函式：`generate_story`、
`generate_illustrations` 和 `create_picture_book`。

### 安裝

先將 `requirements-colab.txt` 放入 Colab 工作目錄，在 Colab 選擇
**Runtime → Change runtime type → GPU**，然後執行：

```python
!pip install -r requirements-colab.txt
!apt-get -qq install fonts-noto-cjk
```

Colab 已提供 PyTorch，因此安裝清單不會覆蓋其 GPU 版本。

將 Groq API Key 存在 Colab 左側的 **Secrets**，名稱設為 `GROQ_API_KEY`，
並允許此筆記本存取。也可在程式中從 Colab Secrets 讀取：

```python
from google.colab import userdata
import os

os.environ["GROQ_API_KEY"] = userdata.get("GROQ_API_KEY")
```

Stable Diffusion 模型可能要求先在 Hugging Face 接受模型授權條款。若下載時
遇到權限錯誤，請先申請模型存取權，並將 Hugging Face Access Token 存為
Colab Secret `HF_TOKEN`，再登入：

```python
from huggingface_hub import login
login(token=userdata.get("HF_TOKEN"))
```

### 生成繪本

將 `storybook.py` 上傳至 Colab，或先掛載包含此檔案的 Google Drive，再執行：

```python
from storybook import generate_story, generate_illustrations, create_picture_book

story = generate_story(
    theme="森林裡的友情",
    protagonist="小兔米米，喜歡幫助朋友",
    style="溫暖、柔和的水彩繪本",
    page_count=6,
)

illustrations = generate_illustrations(story, output_dir="/content/storybook")
book = create_picture_book(
    story,
    illustrations,
    output_dir="/content/storybook",
)

print(book["pdf"])
```

`generate_illustrations` 會依 GPU 記憶體選擇 SD 1.5 或 SDXL，產生封面及每頁插畫。
`create_picture_book` 會輸出 PDF、逐頁 PNG 與 `story.json`。若 Groq 模型有變動，
可透過 `generate_story(..., model="可用的模型名稱")` 指定模型。

