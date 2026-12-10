# TAICA GenAI final - storyAI


Youtube Demo Link: [https://youtu.be/vxwGIMK3wIM](https://youtu.be/vxwGIMK3wIM)

Colab Link: [https://colab.research.google.com/drive/1BFucMOkbHG5nyjQjdd9gEYiPaeyK-YEE?usp=sharing](https://colab.research.google.com/drive/1BFucMOkbHG5nyjQjdd9gEYiPaeyK-YEE?usp=sharing)



## 一、介紹使用的模型
- **文字生成模型：** 使用 Groq API 搭配 `qwen/qwen3.8-27b`。系統會將使用者輸入的主題、主角與風格送入模型，要求模型輸出結構化 JSON，包含故事標題、摘要、角色設定、封面 Prompt、分頁文字及英文插畫 Prompt。(使用者也可以選擇其他groq API裡有的模型)
- **圖像生成模型：** 使用 Hugging Face Diffusers 執行 Stable Diffusion。系統依 Colab GPU 的可用 VRAM 選擇模型：VRAM 低於 20GB 時使用 `stable-diffusion-v1-5/stable-diffusion-v1-5`，達 20GB 以上時優先嘗試 `stabilityai/stable-diffusion-xl-base-1.0`；若 SDXL 載入失敗，則降級使用 Stable Diffusion 1.5。
- **輔助工具與模型：** 使用 PyTorch 偵測 CUDA 與顯示記憶體，使用 CLIP Tokenizer 限制圖像 Prompt 長度，並以 Pillow 執行封面、每頁插畫與文字的排版整合。
- **互動介面：** 使用 Gradio 建立網頁介面，並透過 Google Colab 提供程式執行環境與 GPU 資源。

## 二、說明你在這次專案想達成的目的
- 本專案以「讓一般使用者無須具備繪圖或程式設計能力，也能製作個人化電子繪本」為核心目標。
- 希望整合大型語言模型、文字生成圖像與互動式閱讀介面，自動完成故事主題設定、角色建立、故事分頁、插畫 Prompt 產生、圖像生成及圖文排版。
- 讓使用者透過簡單輸入主題、主角、風格與頁數，即可得到有完整開端、發展與結局的短篇繪本。
- 除了實作文字與圖像生成的跨模態整合，也希望驗證 Colab GPU 資源的彈性模型選擇、錯誤降級、提示詞長度控制與繪本介面互動等實務問題。
- 最終希望產出可逐頁閱讀的網頁繪本，以及 PDF可保存的成果。

### 目標使用者與實際要解決的問題
- **目標使用者：** 一般故事創作者、親子共讀家庭、教師及對生成式 AI 有興趣的學習者。
- **解決的問題：** 傳統繪本製作需要同時具備文字創作、插畫、排版與 PDF 製作能力，對個人或小型教育情境而言成本較高。本系統把這些步驟整合成一個介面，只需輸入故事設定即可產生文字與插畫。
- **創新切入：** 系統不只單獨產生故事或圖片，而是以結構化角色資料、固定角色外觀、統一插畫風格與分頁內容串接兩種生成模型，並直接產出可閱讀的封面、逐頁繪本與 PDF。

### 已完成的核心功能與完整流程
1. 使用者輸入故事主題、主角設定、故事風格與頁數（1～20 頁）。
2. 系統透過 Groq API 產生完整 JSON，包括標題、摘要、角色、封面 Prompt、分頁文字及圖像 Prompt。
3. 系統依 Colab 的 CUDA 記憶體選擇 SD 1.5 或 SDXL；SDXL 載入失敗時會嘗試 SD 1.5 降級。
4. 系統為封面及每一頁產生插畫，並合併角色外觀、插畫風格及禁止文字的繪本提示。
5. Pillow 將插畫與文字排版成封面及各頁圖片。
6. 系統輸出逐頁 PNG、`story.json`、`storybook.pdf`，並透過 Gradio 提供封面、上一頁、下一頁與 PDF 下載介面。
7. API Key 缺少、模型回傳空值或非 JSON、頁數不符、文字未填寫等情況會由程式進行檢查並顯示錯誤訊息。

## 三、以文字+截圖的方式來呈現專案重點（包括調整、引導的過程）
先使用copilot生成所需函式。
![alt text](img/image1.png)

`clone`進colab中
![alt text](img/image4.png)

再使用colab內建gemini使用函式產生所需code。
![alt text](img/image2.png)

生成的prompt太長，但太短又不連貫，所以用gemini產生code去設定長度並整合輸出
![alt text](img/image3.png)

### 開發中遇到的問題與解決方式
- **問題：Groq 回傳的 JSON 可能因輸出過長而截斷。**  
  解決方式：將每頁文字限制為簡短句子，並在文字生成呼叫中設定較小的 `max_tokens` 上限，使 JSON 結構更容易完整閉合。
- **問題：SDXL 或其他圖像模型的 Prompt 超過 CLIP 常見的 77 Token 限制，可能導致部分描述被忽略。**  
  解決方式：針對封面與分頁 Prompt 截短至約 150 字元，並針對 CLIP Tokenizer 啟用 77 Token 截斷。
- **問題：不同頁面的角色外觀或畫風容易漂移。**  
  解決方式：由文字模型固定角色外觀與 `illustration_style`，生成圖像時再將角色描述、使用者指定風格及「不含文字」要求拼入每個 Prompt。
- **問題：免費或受限制的 Colab GPU 記憶體不足以穩定載入 SDXL。**  
  解決方式：先讀取 GPU VRAM，再選擇 SDXL 或 SD 1.5；SDXL載入失敗時降級至較輕量的 SD 1.5。
- **問題：繪本文字為繁體中文時，本地或 Colab 環境可能找不到合適字型。**  
  解決方式：優先載入 Colab 的 Noto CJK 字型，並允許傳入其他字型路徑；Pillow 會自動縮小字型並換行以放入頁面。
- **問題：生成過程包含文字、圖片與排版三個階段，使用者難以掌握進度。**  
  解決方式：介面分為四個進度狀態，並將 API、圖像與排版錯誤集中顯示，避免長時間等待後沒有回饋。

### 測試與穩定性考量
執行流程應至少測試以下情境：
- 不同故事主題：如冒險、友情或環保。
- 不同角色設定與主角外觀。
- 童話、幽默、溫暖水彩或奇幻等不同風格。
- 預設頁數及其他合法頁數，確認頁數與輸出圖片數量一致。
- 無 GPU、SDXL 記憶體不足、SDXL載入失敗等情境，確認是否正確降級或顯示操作指示。
- API Key 缺少、網路失敗及模型回傳格式異常時，確認介面是否顯示可理解的錯誤訊息。
- 繁體中文長句與短句，確認 Pillow 可正常換行、縮字並完成排版。

目前程式已包含這些情境所需的基本輸入驗證、格式檢查、模型選擇與例外處理；實際生成品質仍會受 Groq 模型回應、Colab GPU 配置、GPU 等待時間及 Stable Diffusion 模型限制影響。

### 設計取捨與反思
- 選擇 Groq API 與開放權重 Stable Diffusion，是因為可降低單次文字與圖像開發成本；缺點是服務額度、模型可用性與雲端資源可能變動。
- 選擇精簡的 JSON 結構與固定頁數，是為了讓繪本可穩定排版；犧牲的是使用者無法自由編輯每個段落細節。
- 使用固定角色描述、風格與種子設定可提升一致性，但不能完全避免同角色在不同頁面的姿勢、臉部或服裝差異。
- 本專案將圖像完整生成後再排版，以簡化流程；缺點是無法即時預覽或局部重畫。
- Colab 的臨時連線、免費 GPU 配額及程式執行逾時限制，都不適合當作永久服務，因此目前更適合作為原型或個人創作工具。

### 未來改進方向
- 加入故事草稿與逐頁文字的預覽、修改及重新生成功能。
- 支援封面風格、自訂圖片尺寸、角色一致性參考圖與更多插畫模型。
- 儲存生成歷史，讓使用者可以返回之前的繪本並再次編輯。
- 儲存到永久雲端儲存空間，並提供專屬帳戶與分享連結。
- 增加自動語音朗讀、旁白或互動選擇分支，形成可閱讀、可聆聽的互動繪本。
- 建立單元測試與實際使用者回饋，針對生成速度、角色一致性、文字完整性及版面可讀性持續評估。

### Demo 展示重點
Demo 影片中展示故事設定輸入、Groq 文字與結構化故事生成、SD 模型插畫生成、封面與逐頁繪本排版、上一頁／下一頁閱讀，以及 PDF下載等主要功能。

- **YouTube Demo：** [https://youtu.be/vxwGIMK3wIM](https://youtu.be/vxwGIMK3wIM)

- **Colab 執行版本：** [https://colab.research.google.com/drive/1BFucMOkbHG5nyjQjdd9gEYiPaeyK-YEE?usp=sharing](https://colab.research.google.com/drive/1BFucMOkbHG5nyjQjdd9gEYiPaeyK-YEE?usp=sharing)

## 四、專案最終成果
- 已完成從使用者設定到故事文字、角色資料、插畫 Prompt、各頁插畫、圖文排版及互動閱讀的完整原型流程。
- 最終成果可在 Colab 透過 Gradio 操作，提供封面、逐頁閱讀與 PDF 下載。
- 專案產出包含可重用的核心函式、Colab Notebook、結果排版函式、範例截圖及使用說明。
- Demo 連結與可執行的 Colab 連結已附於上方；主要成果與操作流程可直接重現。

1. 設定環境
    ![alt text](img/image6.png)
2. 設定groq api key 和要使用的model
    ![alt text](img/image7.png)
3. 產生文字與圖像    
    1. 生成故事
    2. 生成插畫
    3. 排版
    4. 組合在一起
    ![alt text](img/image8.png)
4. Gradio Demo
    ![alt text](img/image9.png)
    ![alt text](img/image-1.png)
    ![alt text](img/image.png)
    ![alt text](img/image-2.png)