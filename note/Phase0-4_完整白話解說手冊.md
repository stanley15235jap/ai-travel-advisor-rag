# AI 旅遊顧問與觀光分析平台：Phase 0 到 Phase 4 完整白話解說手冊

本文件根據專案目錄 `D:\my_project\ai-travel-advisor-rag` 內真實存在的檔案、程式碼與本機資料庫實際結構撰寫，過程未新增或修改任何專案程式碼檔案。

---

## 一、 整體故事線與專案大藍圖

### 1. 先認識專案名稱裡的關鍵字（第一次出現名詞解釋）
在開始講故事之前，先把我們專案名稱「AI 旅遊顧問與觀光分析平台（`ai-travel-advisor-rag`）」裡出現的名詞一次講清楚：

1. **AI（Artificial Intelligence，人工智慧）**
   * **生活比喻**：像是一位讀過無數書籍、能聽懂人類說話並幫忙回答問題的超級數位助理。
   * **真實意思**：由電腦程式與數學模型組成的系統，能夠模仿人類進行語言理解、分類、搜尋與文字生成。
2. **LLM（Large Language Model，大型語言模型）**
   * **生活比喻**：AI 助理的「大腦與嘴巴」，很會聊天與寫文章，但如果不給它最新資料，它只靠以前的記憶回答，遇到冷門景點就會瞎編。
   * **真實意思**：透過海量文字訓練出來的語言生成模型（例如 GPT 或 Claude），負責把查到的資料整理成通順的自然語言建議。
3. **RAG（Retrieval-Augmented Generation，檢索增強生成）**
   * **生活比喻**：讓 AI 助理參加「開書考」。客人問旅遊問題時，先派助理去書櫃翻出真正存在的台灣景點資料卡，再規定它「只能照著資料卡上的真實內容寫推薦信」，禁止亂掰。
   * **真實意思**：結合「資料庫搜尋（Retrieval）」與「語言模型生成（Generation）」的技術架構；系統先從自有資料庫找出最相關的真實資料，再連同使用者問題一起交給 LLM 產生回答。
4. **Power BI**
   * **生活比喻**：店裡的「彩色戰情室大螢幕」，能把幾千筆密密麻麻的文字與數字，變成一眼就看懂的台灣地圖、長條圖與排行榜。
   * **真實意思**：微軟（Microsoft）開發的商業數據視覺化與分析軟體，能直接連線資料庫繪製互動式統計圖表與地圖儀表板（Dashboard）。
5. **Streamlit**
   * **生活比喻**：店門口的「自助點餐詢問櫃檯網頁」，讓客人可以在網頁格子裡打字問問題、直接在畫面上看到推薦景點。
   * **真實意思**：一套用 Python 程式語言就能快速做出互動式網頁介面的工具框架。

---

### 2. 完整故事比喻：我們正在蓋一間「AI 台灣旅遊顧問主題館」

想像你要開一間全台灣最厲害的「AI 台灣旅遊顧問主題館」。在請 AI 店員站上櫃檯服務客人（Phase 6 到 Phase 9）之前，你必須先把店面蓋好、把倉庫建好，並把全台灣所有景點的真實資料進貨到倉庫裡擺整齊。**Phase 0 到 Phase 4 就是在做這整套「開店前準備與進貨上架工程」**：

1. **Phase 0（租店面、隔出獨立廚房、買齊工具箱）**：你在電腦硬碟裡圈出一塊專屬工地，隔出一個跟外界不互相干擾的獨立工作間（`.venv`），買好搬貨與記帳工具（`requirements.txt`），並裝上工程紀錄監視器（`Git`）。
2. **Phase 1（在地下室啟用大型恆溫倉庫）**：你確認電腦裡的貨櫃屋引擎（`Docker`）已經運轉著一座專業資料庫大樓（`PostgreSQL`），你在大樓裡開闢一間專屬於旅遊店的倉庫房間（`tourism` 資料庫），並先把未來 AI 找資料要用的智慧導航插座（`pgvector`）通電裝好。
3. **Phase 2（派採購車去政府總批發商進貨）**：你派採購程式帶著政府核發的通行證（`API Key`），去交通部經營的資料批發市場（`TDX API`），分 12 趟車把全台灣 5,946 個景點的原始包裹搬回店裡的「進貨暫存區」（`data/raw/attractions.json`）。
4. **Phase 3（拆紙箱、挑掉雜質、重新貼上統一規格標籤）**：政府寄來的原始包裹裡有很多層小盒子，而且有 32 種欄位太雜亂。你派整理員把盒子拆開攤平，挑出最重要的 13 項資訊，擦掉多餘空白字元，檢查地球座標有沒有寫錯，最後印成一張張乾淨整齊的表格清單（`data/processed/clean_attractions.csv`）。
5. **Phase 4（正式搬進地下室倉庫的標準貨架）**：你先在 `tourism` 倉庫裡釘好一座有 14 個格子的堅固鐵製貨架（`attractions` 資料表），並設定好「身分證字號不能重複」的防呆鎖，接著在 0.31 秒內把 5,946 筆乾淨景點全部上架完畢。到這一刻，你的倉庫已經能直接接上 `Power BI` 戰情室畫出全台灣景點地圖了！

---

### 3. 一筆景點資料的旅行路線圖（以「太平山國家森林遊樂區」為例）

這套「進貨 -> 清洗整理 -> 搬進倉庫」的三步驟標準流程，在資料工程領域叫做 **ETL**：
* **ETL（Extract, Transform, Load，擷取、轉換、載入）**
  * **生活比喻**：開餐廳做菜的三部曲：去市場買帶泥土的生菜（Extract 擷取） -> 洗菜切菜挑掉爛葉子（Transform 轉換） -> 裝盤端上餐桌（Load 載入）。
  * **真實意思**：資料工程的核心流水線，負責把外部原始資料抓取下來（Extract），清洗並轉換成統一結構（Transform），最後寫入目標資料庫供分析與查詢使用（Load）。

下表呈現「太平山國家森林遊樂區」這筆資料從政府伺服器出發，到睡進你電腦資料庫的完整旅程：

| 站點順序 | 站點名稱 | 負責做事的角色 | 輸入內容 | 輸出內容 | 略過這一站會發生的具體災難 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 第 1 站 | 政府資料源頭 | 交通部 TDX 伺服器 | 各縣市政府與林業署呈報的觀光資料 | 存放在雲端的 5,946 筆觀光景點資料 | 開發者手上零資料，AI 只能憑空瞎編不存在的景點或錯誤票價。 |
| 第 2 站（Phase 2：Extract） | 原始資料擷取站 | [get_attractions.py](file:///d:/my_project/ai-travel-advisor-rag/src/get_attractions.py) | `.env` 裡的金鑰 + 分頁請求指令 | [attractions.json](file:///d:/my_project/ai-travel-advisor-rag/data/raw/attractions.json)（13.92 MB，含 32 個欄位的巢狀原始檔） | 每次查資料都要連網跟政府拿，超過每分鐘 5 次就會被政府伺服器封鎖報錯。 |
| 第 3 站（Phase 3：Transform） | 資料清洗加工站 | [clean_attractions.py](file:///d:/my_project/ai-travel-advisor-rag/src/clean_attractions.py) | 結構複雜的 [attractions.json](file:///d:/my_project/ai-travel-advisor-rag/data/raw/attractions.json) | [clean_attractions.csv](file:///d:/my_project/ai-travel-advisor-rag/data/processed/clean_attractions.csv)（4.64 MB，攤平為 13 個乾淨欄位的表格檔） | 縣市藏在第二層物件裡讀不到、文字夾帶換行符號弄亂表格、異常座標會讓地圖飛到非洲外海。 |
| 第 4 站（Phase 4：Load） | 資料庫永久貨架 | [load_to_db.py](file:///d:/my_project/ai-travel-advisor-rag/src/load_to_db.py) 與 [db.py](file:///d:/my_project/ai-travel-advisor-rag/src/db.py) | 乾淨的 [clean_attractions.csv](file:///d:/my_project/ai-travel-advisor-rag/data/processed/clean_attractions.csv) | PostgreSQL `tourism` 資料庫內的 `attractions` 資料表（5,946 列、14 欄） | 資料只躺在純文字檔裡，無法使用高速 SQL 統計，也無法在同一個資料表加上 AI 向量搜尋。 |

---

### 4. 《開發路線圖.md》與專案真實檔案的 5 大差異對照

閱讀專案內的 [開發路線圖.md](file:///d:/my_project/ai-travel-advisor-rag/note/%E9%96%8B%E7%99%BC%E8%B7%AF%E7%B7%9A%E5%9C%96.md) 與 [預期任務安排.txt](file:///d:/my_project/ai-travel-advisor-rag/note/%E9%A0%90%E6%9C%9F%E4%BB%BB%E5%8B%99%E5%AE%89%E6%8E%92.txt) 後，拿來跟我們實際寫出來的程式碼比對，共有 5 個不一樣的地方，請以「實際專案現況」為準：

| 比對項目 | 《開發路線圖.md》寫的規劃 | 專案目前的真實情況 | 產生差異的原因 |
| :--- | :--- | :--- | :--- |
| 1. Python 版本 | 寫安裝 `Python 3.12` | 實際使用本機的 `Python 3.11.0` 建立 `.venv` | `Python 3.11.0` 與專案所有套件百分之百相容，直接使用穩定運作的系統環境。 |
| 2. GitHub 遠端儲存庫 | 寫「建立 GitHub Repository」 | 僅在本機完成 `git init` 建立 `.git/`，尚未上傳至 GitHub 網站 | Phase 0 先在本地端完成版控初始化與 `.gitignore` 防洩密保護，尚未設定遠端網址。 |
| 3. `docker-compose.yml` | 寫在 Phase 1 建立 `docker-compose.yml` 啟動新容器 | **專案內沒有 `docker-compose.yml` 這個檔案** | 你電腦原本就有正在運行的 `localhost_postgresSql` 容器（內含其他專案資料庫）；為保護舊資料不被覆蓋，直接沿用該容器並新建 `tourism` 資料庫。 |
| 4. 程式存放位置與附加檔案 | 只寫單一檔名如 `get_attractions.py` | 正式程式統一放在 `src/` 目錄下（共 4 支 `.py`），另新增 `sql/schema.sql` | 將程式碼（`src/`）、資料（`data/`）、建表語法（`sql/`）分資料夾管理，結構更乾淨且方便重複引用。 |
| 5. 景點資料欄位數量 | 只列 6 個欄位（`id`, `name`, `city`, `description`, `latitude`, `longitude`） | CSV 實際保留 **13 個欄位**，資料庫實際有 **14 個欄位** | 額外保留 `town`（鄉鎮）、`traffic_info`（交通）、`parking_info`（停車）、`fee_info`（票價）、`service_time`（營業時間）、`tags`（標籤）、`website_url`（官網）與 `created_at`（入庫時間），讓後續 AI 回答交通與票價時有真實依據。 |

---

## 二、 Phase 0 到 Phase 4 逐階段完整拆解

---

### Phase 0：開發環境與專案基礎架構建立

#### (1) 這個 Phase 在幹嘛？
在一塊空地上蓋好專屬的無塵工作間、買齊寫程式要用的工具箱、設定好「哪些機密不能外流」的警衛規則，並測試水電有沒有通。

#### (2) 為什麼一定要有這個 Phase？跳過會發生什麼具體壞事？
先認識這個階段登場的專有名詞：
* **Python**
  * **生活比喻**：我們跟電腦溝通用的「工作語言」，就像廚房裡的主廚指令。
  * **真實意思**：一種廣泛用於資料處理、網站後端與人工智慧開發的高階程式語言。
* **Virtual Environment（虛擬環境，專案裡的 `.venv` 資料夾）**
  * **生活比喻**：在自家廚房裡隔出一間「本專案專用的獨立小廚房」，裡面的調味料罐跟別道菜完全分開。
  * **真實意思**：在專案目錄下複製出一套獨立的 Python 執行檔與套件安裝空間，與電腦全域環境隔離。
* **Git**
  * **生活比喻**：裝在工地裡的「時光機存檔紀錄器」，每次改動程式碼都能拍照存檔，改壞了可以一鍵回到昨天。
  * **真實意思**：分散式版本控制軟體，在本機 `.git/` 資料夾內追蹤所有檔案的新增、修改與刪除歷史。
* **GitHub**
  * **生活比喻**：放在雲端網路上的「程式碼保險箱與展示館」，把本機 `Git` 的存檔傳上去備份或給面試官看。
  * **真實意思**：全球最大的雲端 Git 程式碼代管平台（目前本專案已完成本機 `Git` 初始化，尚未推送到 `GitHub`）。
* **環境變數（Environment Variable）與 `.env` 檔案**
  * **生活比喻**：貼在店長私人保險箱門內的「密碼小抄」，店員需要密碼時去保險箱看，不會把密碼印在發給客人的傳單（程式碼）上。
  * **真實意思**：儲存在程式碼外部的系統設定值（如帳號、密碼、金鑰），本專案集中寫在根目錄的 `.env` 隱藏設定檔中。

**跳過 Phase 0 會發生的真實災難舉例**：
假設你跳過建立 `.gitignore` 與 `.env`，直接把資料庫密碼和政府 `TDX` 金鑰寫死在程式裡，然後上傳到 `GitHub` 當作品集。網路上全天候都有自動化爬蟲機器人在掃描 `GitHub` 公開檔案，幾分鐘內你的金鑰就會被盜用狂刷流量，導致政府帳號被停權封鎖！另外，若跳過建立 `.venv` 虛擬環境，你電腦上原本做「單車知識助手專案」用的舊版套件，就會跟這個「旅遊顧問專案」的新版 `pandas 3.1.2` 互相打架覆蓋，造成其中一個專案直接無法啟動。

#### (3) 這個 Phase 產生與保留了哪些檔案？

以下列出根目錄在 Phase 0 建立的檔案，以及原本就存在並完整保留的參考檔案：

| 檔案或目錄名稱 | 存放路徑 | 檔名意思與裡面長什麼樣子 | 給誰用的 | 刪掉它會發生什麼事 |
| :--- | :--- | :--- | :--- | :--- |
| `.git/` | `D:\my_project\ai-travel-advisor-rag\.git\` | `Git` 的隱藏記憶庫資料夾，存放版本追蹤設定 | 給 `Git` 軟體內部讀寫用 | 整個專案失去版本控制紀錄，變回普通資料夾。 |
| `.venv/` | `D:\my_project\ai-travel-advisor-rag\.venv\` | 專案專屬的虛擬環境資料夾，內含獨立的 `python.exe`、`pip.exe` 與所有安裝好的套件 | 給終端機與開發工具執行 Python 程式用 | 所有安裝好的套件（`pandas`、`sqlalchemy` 等）瞬間消失，程式執行會報錯找不到模組。 |
| [.gitignore](file:///d:/my_project/ai-travel-advisor-rag/.gitignore) | 專案根目錄 | Git 忽略清單，寫著 6 行「不准放進版控」的規則（如 `.env`、`.venv/`、大型資料檔） | 給 `Git` 檢查哪些檔案要略過不追蹤 | 執行 `git add .` 時會把真實密碼 `.env`、幾千個 `.venv` 檔案與 13.92 MB 的 JSON 全塞進儲存庫，造成密碼外洩與檔案暴肥。 |
| [.env.example](file:///d:/my_project/ai-travel-advisor-rag/.env.example) | 專案根目錄 | 環境變數「空白範本檔」，只有欄位名稱（如 `TDX_CLIENT_ID=`），沒有真密碼 | 給其他開發者或未來的自己看「這個專案需要填哪些設定」 | 程式仍能跑，但別人下載你的專案時不知道 `.env` 裡面該寫哪 7 個變數名稱。 |
| `.env` | 專案根目錄 | 真實環境設定檔，裝著你填入的真實 `TDX` 金鑰與 `PostgreSQL` 資料庫密碼 | 給 `src/db.py` 與 `src/get_attractions.py` 透過 `python-dotenv` 讀取 | `get_attractions.py` 會因拿不到金鑰立刻報錯停止；`db.py` 會因拿不到密碼無法連上資料庫。 |
| [requirements.txt](file:///d:/my_project/ai-travel-advisor-rag/requirements.txt) | 專案根目錄 | 專案的「套件採購清單」，列出 5 個必裝的 Python 外部工具名稱 | 給 `pip` 安裝工具讀取（`pip install -r requirements.txt`） | 目前已裝好的環境還能跑，但換一台電腦部署時就無法一鍵裝齊所有必備工具。 |
| [main.py](file:///d:/my_project/ai-travel-advisor-rag/main.py) | 專案根目錄 | 2 行的最小測試程式，執行後只印出 `Hello World` | 給開發者在 Phase 0 驗收 Python 環境是否正常運作 | 不影響後續 ETL 腳本，但少了根目錄的環境測試入口。 |
| `data/raw/` 與 [.gitkeep](file:///d:/my_project/ai-travel-advisor-rag/data/raw/.gitkeep) | `data/raw/` | 存放原始下載資料的資料夾；`.gitkeep` 是 0 位元組的空檔案 | `data/raw/` 給 `get_attractions.py` 存 JSON；`.gitkeep` 讓 `Git` 願意記住這個空資料夾（因為 `Git` 預設忽略完全空白的資料夾） | 刪掉 `.gitkeep` 的話，別人從 `GitHub` 下載專案時不會自動看到 `data/raw/` 空目錄結構。 |
| `data/processed/` 與 [.gitkeep](file:///d:/my_project/ai-travel-advisor-rag/data/processed/.gitkeep) | `data/processed/` | 存放清洗後資料的資料夾；內含 `.gitkeep` 佔位檔 | 給 `clean_attractions.py` 存 CSV、給 `load_to_db.py` 讀 CSV | 刪掉資料夾裡的 CSV 會讓 `load_to_db.py` 找不到檔案入庫。 |
| `src/` | `D:\my_project\ai-travel-advisor-rag\src\` | `source`（原始碼）的縮寫，存放所有正式 Python 程式的資料夾 | 給開發者與 Python 執行引擎存放核心模組 | 刪掉它等於把 Phase 1 到 Phase 4 寫的所有核心程式全部毀掉。 |
| `note/`（既有保留） | `D:\my_project\ai-travel-advisor-rag\note\` | 你的專案規劃筆記與 TDX 官方規格書（[開發路線圖.md](file:///d:/my_project/ai-travel-advisor-rag/note/%E9%96%8B%E7%99%BC%E8%B7%AF%E7%B7%9A%E5%9C%96.md)、[預期任務安排.txt](file:///d:/my_project/ai-travel-advisor-rag/note/%E9%A0%90%E6%9C%9F%E4%BB%BB%E5%8B%99%E5%AE%89%E6%8E%92.txt)、[swagger-V3-0aed433a-9e95-404d-974c-4e70e29ae460.json](file:///d:/my_project/ai-travel-advisor-rag/note/swagger-V3-0aed433a-9e95-404d-974c-4e70e29ae460.json)） | 給開發者查閱開發計畫與 API 欄位規格 | 程式仍可運作，但會失去珍貴的 API 官方規格書與規劃筆記。 |
| `test_connect_TDX/`（既有保留） | `D:\my_project\ai-travel-advisor-rag\test_connect_TDX\` | 前期測試連線用的實驗室（[auth_TDX.py](file:///d:/my_project/ai-travel-advisor-rag/test_connect_TDX/auth_TDX.py) 與 [請求景點資訊API後回覆內容.txt](file:///d:/my_project/ai-travel-advisor-rag/test_connect_TDX/%E8%AB%8B%E6%B1%82%E6%99%AF%E9%BB%9E%E8%B3%87%E8%A8%8AAPI%E5%BE%8C%E5%9B%9E%E8%A6%86%E5%85%A7%E5%AE%B9.txt)） | 給開發者前期驗證 TDX 連線用，正式流程已由 `src/get_attractions.py` 取代 | 不影響正式系統運作（注意：`auth_TDX.py` 內含測試金鑰，提交 Git 前應移除金鑰或加入 `.gitignore`）。 |

#### (4) 關鍵程式碼、設定檔與指令逐段解釋

先認識兩個工具名詞：
* **終端機（Terminal / PowerShell）與指令（Command）**
  * **生活比喻**：不靠滑鼠點圖示，而是直接打字傳紙條給電腦作業系統的「文字對講機」。
  * **真實意思**：Windows 內建的命令列介面（PowerShell），開發者輸入文字指令後，作業系統直接呼叫對應程式執行。
* **pip 與套件（Package / Library）**
  * **生活比喻**：`套件` 是別人已經造好的專業電器（例如果汁機、吸塵器），不用自己從零打鐵；`pip` 則是幫你上網把電器宅配到小廚房裝好的「外送安裝員」。
  * **真實意思**：`套件` 是可重複引用的 Python 程式碼模組集合；`pip` 是 Python 官方內建的套件下載與安裝管理工具。

**A. 終端機環境建置指令**
```powershell
git init
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
* `git init`：在跟電腦上的 `Git` 程式說話，叫它在當前目錄建立 `.git/` 隱藏資料夾。成功時它會回答 `Initialized empty Git repository...`；若打錯成 `git int`，`Git` 會回答 `git: 'int' is not a git command`。
* `python -m venv .venv`：在跟系統裡的 `Python 3.11.0` 說話，`-m venv` 代表「啟動內建的虛擬環境製造機模組」，最後的 `.venv` 是指定新資料夾的名字。執行後它不會印出文字，但會在硬碟生出 `.venv/` 資料夾。
* `.\.venv\Scripts\Activate.ps1`：在跟 `PowerShell` 終端機說話，執行 `.venv` 裡面的「啟動開關腳本」。成功後終端機最前面會多出 `(.venv)` 字樣，代表接下來打 `python` 或 `pip` 都會優先走進 `.venv` 小廚房，而不會動到外面電腦原本的 Python。
* `pip install -r requirements.txt`：在跟 `.venv` 裡面的 `pip` 安裝員說話，`-r` 代表 `read`（讀取清單），傳入 `requirements.txt` 檔名。`pip` 會連線到全球 Python 套件倉庫（PyPI）下載這 5 個套件與它們的零件，成功時最後會回答 `Successfully installed ...`。如果檔名打錯成 `requirement.txt`（少一個 `s`），`pip` 會回答 `ERROR: Could not open requirements file: [Errno 2] No such file or directory`。

**B. [.gitignore](file:///d:/my_project/ai-travel-advisor-rag/.gitignore) 完整內容逐行解釋**
```gitignore
.venv/
.env
__pycache__/
*.pyc
data/raw/*.json
data/processed/*.csv
```
* `.venv/`：告訴 `Git` 忽略整個虛擬環境資料夾（裡面有幾千個套件檔案，別人只要用 `requirements.txt` 重裝即可，不該傳上網）。
* `.env`：告訴 `Git` 絕對不准追蹤真實密碼檔。如果這一行打錯成 `env`（漏掉前面的小圓點 `.`），`.env` 就會暴露在未追蹤清單中，一旦手滑加入就會洩密！
* `__pycache__/` 與 `*.pyc`：Python 執行程式時會自動把程式碼翻譯成電腦讀比較快的二進位暫存檔（副檔名 `.pyc`，放在 `__pycache__/` 資料夾裡，`*` 代表「不管前面叫什麼名字」的萬用字元）。這些暫存檔每次執行都會自動再生，不需要存檔。
* `data/raw/*.json` 與 `data/processed/*.csv`：大型資料檔（動輒幾 MB 到幾百 MB）不放進程式碼版控，只保留程式碼，需要時執行程式就能重新產生。

**C. [.env.example](file:///d:/my_project/ai-travel-advisor-rag/.env.example) 完整內容逐行解釋**
```env
TDX_CLIENT_ID=
TDX_CLIENT_SECRET=
DB_HOST=localhost
DB_PORT=5432
DB_NAME=tourism
DB_USER=postgres
DB_PASSWORD=
```
* 每一行都是 `變數名稱=設定值` 的格式。
* `TDX_CLIENT_ID` 與 `TDX_CLIENT_SECRET`：預留給交通部 TDX 平台的帳號代碼與密碼金鑰。
* `DB_HOST=localhost`：`localhost` 的中文意思是「我自己這台電腦本機」，代表資料庫就裝在這台電腦裡。
* `DB_PORT=5432`：連接埠號碼 `5432`（像大樓的第 5432 號收發窗口），這是 `PostgreSQL` 資料庫全球通用的預設窗口號碼。
* `DB_NAME=tourism`：指定要連線的資料庫房間名稱叫做 `tourism`（觀光）。
* `DB_USER=postgres` 與 `DB_PASSWORD=`：登入資料庫的管理員帳號名稱（預設為 `postgres`）與密碼。

**D. [main.py](file:///d:/my_project/ai-travel-advisor-rag/main.py) 完整程式碼逐行解釋**
```python
if __name__ == "__main__":
    print("Hello World")
```
* 第 1 行 `if __name__ == "__main__":`：在跟 Python 直譯器確認「現在是有人直接在終端機點名執行我這支 `main.py` 檔案嗎？」。如果是直接執行，Python 內部的特殊變數 `__name__` 就會等於 `"__main__"`，條件成立就會往下執行；如果是別支程式把 `main.py` 當工具書借去翻閱（`import`），條件就不成立，避免一借書就亂印字。如果少寫一個等號變成 `=`，Python 會立刻報錯 `SyntaxError: invalid syntax`（語法錯誤，因為在 Python 裡一個 `=` 是把右邊塞進左邊，兩個 `==` 才是比較左右有沒有相等）。
* 第 2 行 `    print("Hello World")`（注意前面有 4 個空白鍵縮排，代表這行歸第 1 行的 `if` 管）：呼叫 Python 內建的 `print`（列印）指令，把雙引號裡面的字串 `"Hello World"` 送到終端機畫面上顯示出來。

#### (5) 這個 Phase 產生的資料長什麼樣子？
Phase 0 尚未抓取觀光資料，產生的輸出是終端機的環境驗證文字與設定檔範本。以實際執行 `python main.py` 為例，輸出只有乾淨的一行字：
```text
Hello World
```
而 `.env`（去識別化隱碼後）在填入真實設定後的結構如下：
```env
TDX_CLIENT_ID=<已隱碼_TDX客戶端帳號代碼>
TDX_CLIENT_SECRET=<已隱碼_TDX客戶端機密金鑰>
DB_HOST=localhost
DB_PORT=5432
DB_NAME=tourism
DB_USER=postgres
DB_PASSWORD=<已隱碼_本地資料庫密碼>
```

#### (6) 這個 Phase 的驗收條件到底在驗什麼？
當我們輸入 `where python` 看到第一行出現 `D:\my_project\ai-travel-advisor-rag\.venv\Scripts\python.exe`，且執行 `python main.py` 印出 `Hello World` 時，成功畫面背後電腦完成了 4 件事：
1. 作業系統去環境路徑（`PATH`）尋找 `python` 在哪裡，確認第一順位指到了專案內的 `.venv` 獨立小廚房，而非外部系統。
2. 作業系統啟動 `.venv\Scripts\python.exe` 直譯器程式。
3. Python 直譯器打開硬碟上的 `main.py`，檢查語法完全正確無誤。
4. Python 執行 `print("Hello World")`，透過標準輸出通道（`stdout`）把這 11 個字元傳回 `PowerShell` 視窗畫在螢幕上，最後回傳結束代碼 `0`（在電腦世界裡，結束代碼 `0` 代表「任務零錯誤圓滿完成」）。

#### (7) 這個 Phase 最容易讓新手誤會的 3 個地方
1. **誤會一：「建好 `.venv` 資料夾之後，電腦就會自動一直用它。」**
   * **正確理解**：建好 `.venv` 只是把小廚房蓋好；每次新開一個終端機視窗，都必須執行啟動腳本（看到前面出現 `(.venv)`），或是直接寫完整路徑 `.\.venv\Scripts\python.exe`，電腦才會走進小廚房做事。
2. **誤會二：「我把密碼改寫在 `.env` 裡面很安全，那 `.env.example` 也要順便填上真密碼備份。」**
   * **正確理解**：`.env.example` 沒有被 `.gitignore` 擋住，是專門要上傳到 `GitHub` 給別人看的說明範本！一旦在 `.env.example` 填入真密碼，上傳時就會把密碼公開給全世界。真密碼只能寫在 `.env`。
3. **誤會三：「執行完 `git init` 就代表我的程式碼已經備份到雲端 `GitHub` 了。」**
   * **正確理解**：`git init` 只是在你自己電腦硬碟裡開通本機版控資料夾（`.git/`），完全沒有連上網路。要備份到雲端，還需要執行 `git commit`（本地打包存檔）以及設定 `git remote` 並 `git push`（推送到 GitHub 網站）。

---

### Phase 1：PostgreSQL 專題資料庫建置與 pgvector 擴充套件檢查

#### (1) 這個 Phase 在幹嘛？
確認電腦裡的貨櫃屋資料庫大樓正常營業，在裡面隔出一間名叫 `tourism` 的觀光專用倉庫、裝好 AI 向量外掛插座，並寫好一把能隨時開門進倉庫的萬用鑰匙模組（`src/db.py`）。

#### (2) 為什麼一定要有這個 Phase？跳過會發生什麼具體壞事？
先認識這個階段登場的專有名詞：
* **Docker、映像檔（Image）、容器（Container）與 `docker-compose.yml`**
  * **生活比喻**：`Docker` 是一艘能載運標準貨櫃的貨輪平台；`映像檔（Image）` 是工廠預先組裝好一切設備的「標準廚房貨櫃設計模具」（例如已經裝好 PostgreSQL 16 與 pgvector 的模具）；`容器（Container）` 則是用這個模具實際吊掛到空地上、插電開始運轉的「實體貨櫃屋」；`docker-compose.yml` 是一張「一次指揮好幾間貨櫃屋同時啟動的施工藍圖檔」。
  * **真實意思**：`Docker` 是作業系統層級的容器化虛擬技術；`Image` 是唯讀的軟體環境封裝包；`Container` 是由 Image 啟動的獨立執行實例；`docker-compose.yml` 是定義容器啟動參數的 YAML 設定檔（本專案因直接沿用本機既有的 `localhost_postgresSql` 容器，故未建立此檔案）。
* **連接埠（Port）**
  * **生活比喻**：一棟大樓對外開的「編號收發窗口」，例如 80 號窗口收網頁信件、5432 號窗口專門收資料庫信件。
  * **真實意思**：電腦網路通訊中用來區分不同服務程式的 0 到 65535 數字編號。
* **PostgreSQL、資料庫（Database）、資料表（Table）、欄位（Column）、列（Row）**
  * **生活比喻**：`PostgreSQL` 是整座「智慧物流中心管理系統」；裡面可以隔出很多間不同公司的獨立大房間，每一間大房間是一個 `資料庫（Database）`（例如單車專案一間、我們的 `tourism` 觀光專案一間）；走進 `tourism` 房間裡擺放的一座大型鐵製表格貨架叫做 `資料表（Table）`；貨架上每一格規定的分類標題（例如名稱、縣市、緯度）叫做 `欄位（Column）`；貨架上一橫排裝著同一個景點完整資料的紀錄叫做一 `列（Row）`。
  * **真實意思**：`PostgreSQL` 是開源關聯式資料庫管理系統（RDBMS）；`Database` 是系統內隔離的資料儲存空間；`Table` 是二維結構化資料集合；`Column` 定義單一屬性的名稱與資料型態；`Row` 代表一筆完整的實體資料紀錄。
* **SQL（Structured Query Language，結構化查詢語言）**
  * **生活比喻**：跟倉庫管理員溝通專用的「標準英文指令句」，例如 `SELECT`（幫我拿出來看）、`CREATE`（幫我建造）。
  * **真實意思**：專門用來操作關聯式資料庫（建表、新增、修改、刪除、查詢統計）的國際標準語言。
* **pgvector 與向量（Vector / Embedding）**
  * **生活比喻**：傳統資料庫只會「死板板對字」，你搜「看海」，景點簡介寫「蔚藍海岸與沙灘」但沒出現「看海」兩個字就搜不到；`向量（Vector）` 是把一段文字的意思翻譯成一串幾百個數字組成的「語意座標」（讓「看海」跟「蔚藍海岸」的座標靠得很近），而 `pgvector` 就是裝在 PostgreSQL 倉庫裡的「語意座標雷達外掛」，讓資料庫學會算哪兩個意思最接近。
  * **真實意思**：`Vector / Embedding` 是將文字透過深度學習模型轉換後的高維度浮點數陣列；`pgvector` 是 PostgreSQL 的開源擴充套件，提供 `vector` 資料型態與餘弦相似度、歐氏距離等向量檢索運算功能。
* **SQLAlchemy 與 `psycopg`**
  * **生活比喻**：Python 程式講的是「Python 語」，PostgreSQL 倉庫管理員聽的是「資料庫網路通訊協定語」。`SQLAlchemy` 是站在中間幫你管理電話線與包裝指令的「Python 資料庫總機主管」，而 `psycopg` 則是真正負責把聲音訊號傳進電話線底層的「話筒驅動零件」。
  * **真實意思**：`SQLAlchemy` 是 Python 最主流的資料庫操作工具包與連線池管理器；`psycopg`（第 3 版）是讓 Python 透過 TCP 網路協定與 PostgreSQL 溝通的底層驅動程式（Driver）。
* **`autocommit`（自動提交模式）**
  * **生活比喻**：平常跟資料庫講話像在寫草稿，要按「確認送出（Commit）」才會生效；但「新建一間大倉庫房間（`CREATE DATABASE`）」這件事太大了，規定不能寫在草稿紙上，必須開啟 `autocommit`「說出口立刻生效模式」才准執行。
  * **真實意思**：資料庫連線的一種模式，開啟後每一句 SQL 指令都獨立立即生效，不包在交易區塊（Transaction）內；PostgreSQL 規定 `CREATE DATABASE` 必須在此模式下執行。

**跳過 Phase 1 會發生的真實災難舉例**：
如果你跳過 Phase 1 不先新建專屬的 `tourism` 資料庫，也不檢查容器映像檔有沒有內建 `pgvector`：第一，你可能把 5,946 筆觀光景點直接塞進你電腦裡原本在用的 `bike_ai_knowledge_assistant`（單車知識助手資料庫），把兩個完全不同專案的資料混成一團；第二，如果你用的是一般版 `postgres:16` 映像檔（沒有 `pgvector`），等你辛苦做完前面所有功能，到 Phase 6 要存 AI 向量時才發現執行 `CREATE EXTENSION vector;` 報錯「找不到擴充套件檔案」，那時就得整個搬遷重建資料庫容器！

#### (3) 這個 Phase 產生了哪些檔案？

| 檔案名稱 | 存放路徑 | 檔名意思與裡面長什麼樣子 | 給誰用的 | 刪掉它會發生什麼事 |
| :--- | :--- | :--- | :--- | :--- |
| [db.py](file:///d:/my_project/ai-travel-advisor-rag/src/db.py) | `src/db.py` | `db` 是 `Database`（資料庫）的縮寫；共 60 行，內含 `get_engine()`（建立連線引擎）與 `test_connection()`（測試連線與檢查 `pgvector`）兩個函式 | 給開發者單獨執行測試連線，並給 Phase 4 的 `load_to_db.py`（以及未來的語意搜尋與 Streamlit）直接借用 `get_engine()` 連資料庫 | `src/load_to_db.py` 第 14 行 `from src.db import get_engine` 會立刻報錯 `ModuleNotFoundError: No module named 'src.db'`，所有需要連資料庫的程式全部癱瘓。 |

*(補充說明：本階段也在 `localhost_postgresSql` 容器內建立了名為 `tourism` 的資料庫並啟用 `vector 0.8.5` 擴充套件；資料庫資料儲存在 Docker 容器管理的硬碟空間內，不在專案資料夾下。)*

#### (4) 關鍵程式碼與指令逐段解釋

**A. 檢查容器指令 `docker ps`**
* `docker ps`（`ps` 是 `process status` 執行狀態的縮寫）：在跟電腦上的 `Docker` 引擎說話，問它「現在有哪些貨櫃屋正在插電運轉中？」。
* `Docker` 回答了容器編號 `019554e24e2e`、映像檔 `pgvector/pgvector:pg16`（代表是 PostgreSQL 16 且已內建 pgvector）、連接埠映射 `0.0.0.0:5432->5432/tcp`（把本機的 5432 號窗口接通到貨櫃屋裡的 5432 號窗口）、容器名稱 `localhost_postgresSql`。如果電腦沒開 Docker Desktop 軟體，執行這行會報錯 `error during connect... The system cannot find the file specified`。

**B. [src/db.py](file:///d:/my_project/ai-travel-advisor-rag/src/db.py) 完整程式碼逐段拆解**

```python
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")
```
* `Path(__file__).resolve().parent.parent`：`__file__` 代表目前這支檔案自己（`D:\my_project\ai-travel-advisor-rag\src\db.py`）；往上一層 `.parent` 是 `src` 資料夾；再往上一層 `.parent` 就是專案根目錄 `D:\my_project\ai-travel-advisor-rag`。這樣寫的好處是：不管你在哪個資料夾執行程式，它都能精準找到根目錄！
* `load_dotenv(PROJECT_ROOT / ".env")`：呼叫 `python-dotenv` 套件去打開根目錄的 `.env` 檔案，把裡面的 `DB_HOST`、`DB_PASSWORD` 等設定讀進 Python 目前的記憶體環境變數裡。

```python
def get_engine() -> Engine:
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = int(os.getenv("DB_PORT", "5432"))
    db_name = os.getenv("DB_NAME", "tourism")
    db_user = os.getenv("DB_USER", "postgres")
    db_password = os.getenv("DB_PASSWORD", "")
```
* `os.getenv("DB_HOST", "localhost")`：向記憶體拿 `DB_HOST` 的值；如果忘記寫，就拿第二個參數 `"localhost"` 當預設值。
* `int(os.getenv("DB_PORT", "5432"))`：從 `.env` 讀出來的東西一律是「純文字字串」（`"5432"`），外面包一層 `int(...)` 把它轉成真正的整數 `5432`，因為連接埠規定要是數字。如果 `.env` 裡不小心把 `DB_PORT` 打成英文字 `abc`，這一行會立刻報錯 `ValueError: invalid literal for int() with base 10: 'abc'`。

```python
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=db_user,
        password=db_password,
        host=db_host,
        port=db_port,
        database=db_name,
    )
    return create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )
```
* `URL.create(drivername="postgresql+psycopg", ...)`：請 `SQLAlchemy` 安全地組裝連線地址字串（長得像 `postgresql+psycopg://postgres:密碼@localhost:5432/tourism`）。這裡用 `URL.create` 而不是自己用加號拼字串，是因為萬一你的密碼裡剛好有 `@` 或 `:` 符號，自己拼字串會害電腦認錯網址結構，而 `URL.create` 會自動幫特殊符號做安全編碼。如果把 `drivername` 打錯成 `"postgresql+psycopg999"`，會報錯 `sqlalchemy.exc.NoSuchModuleError`。
* `create_engine(..., pool_pre_ping=True, connect_args={"connect_timeout": 5})`：建立「資料庫連線引擎（Engine）」。
  * `pool_pre_ping=True`：每次從電話線池子拿起一條線之前，先輕輕「喂（Ping）」一聲確認電話沒斷線；如果斷了就自動重撥，防止資料庫閒置太久斷線報錯。
  * `connect_args={"connect_timeout": 5}`：如果撥電話超過 5 秒鐘資料庫都沒接，就立刻掛斷報錯（`ConnectionTimeout`），不會讓你的程式卡死發呆幾十秒。

```python
    with engine.connect() as conn:
        current_db = conn.execute(text("SELECT current_database();")).scalar_one()
        pg_version = conn.execute(text("SELECT version();")).scalar_one()
        vector_ext = conn.execute(
            text("SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';")
        ).fetchone()
```
* `with engine.connect() as conn:`：正式撥通電話連進 `PostgreSQL`，拿到一條通話連線 `conn`；用 `with` 包起來代表縮排區塊一結束，Python 會自動幫你把電話掛好歸還，不會佔線。若密碼填錯，這一行會收到 PostgreSQL 拒絕並拋出 `OperationalError: password authentication failed for user "postgres"`。
* `conn.execute(text("SELECT current_database();")).scalar_one()`：透過連線把 SQL 指令 `"SELECT current_database();"` 傳給 PostgreSQL，問它「我現在站的是哪一間資料庫房間？」。`.scalar_one()` 代表「把回傳表格第一列第一格那個單一的值直接拆出來給我」（拿到字串 `'tourism'`）。
* `SELECT version();`：問 PostgreSQL「你的軟體版本與作業系統是什麼？」。
* `SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';`：去查 PostgreSQL 內建的「已安裝外掛登記簿（`pg_extension` 資料表）」，篩選名稱等於 `'vector'` 的那一列，拿出外掛名字（`extname`）和版本號（`extversion`）。`.fetchone()` 代表取出查到的第一橫列（拿到 `('vector', '0.8.5')`；如果沒啟用就會拿到 `None`）。

#### (5) 這個 Phase 產生的資料長什麼樣子？
執行 `python src/db.py` 後，從 PostgreSQL 資料庫即時查回來的真實結果如下：
```text
=== Database Connection Test ===
1. SELECT current_database(); -> tourism
2. SELECT version(); -> PostgreSQL 16.14 (Debian 16.14-1.pgdg12+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 12.2.0-14+deb12u1) 12.2.0, 64-bit
3. SELECT extname, extversion FROM pg_extension WHERE extname = 'vector'; -> extname=vector, extversion=0.8.5 (pgvector 已成功啟用)
```
逐項解釋這 3 行資料的意思：
1. `tourism`：證明我們已經連進新建好的觀光專用資料庫，沒有誤闖預設的 `postgres` 或其他舊專案資料庫。
2. `PostgreSQL 16.14 (Debian ... 64-bit)`：證明資料庫主程式是 16.14 版，而且它住在一個以 `Debian Linux` 為基底的 64 位元 Docker 貨櫃屋裡（雖然你外面的電腦是 Windows，但貨櫃屋裡面跑的是輕量穩定的 Linux 系統）。
3. `extname=vector, extversion=0.8.5`：證明 `tourism` 這間倉庫已經成功安裝並開啟了 `0.8.5` 版的 `pgvector` 向量外掛。

#### (6) 這個 Phase 的驗收條件到底在驗什麼？
當 `SELECT version();` 與 `pg_extension` 查詢成功印出時，背後電腦完成了 5 件事：
1. Python 成功從 `.env` 讀出帳號密碼。
2. `SQLAlchemy` 透過 `psycopg` 驅動程式，往你電腦的 `localhost:5432` 發出 TCP 網路連線請求。
3. `Docker` 收到 `5432` 窗口的請求，轉交給 `localhost_postgresSql` 貨櫃屋裡的 PostgreSQL 伺服器。
4. PostgreSQL 核對帳號密碼正確無誤，放行進入 `tourism` 資料庫房間。
5. PostgreSQL 執行 3 句 SQL 查詢，把結果打包透過網路傳回 Python 印在螢幕上，並安全關閉連線。這證明「Python 程式 <-> Docker 網路窗口 <-> PostgreSQL `tourism` 資料庫」整條高速公路已經完全打通！

#### (7) 這個 Phase 最容易讓新手誤會的 3 個地方
1. **誤會一：「呼叫完 `get_engine()` 沒有報錯，就代表資料庫已經連線成功了！」**
   * **正確理解**：`create_engine()` 採用「懶惰連線（Lazy Initialization）」設計，它只是把電話號碼抄在紙上準備好，**根本還沒撥電話**！即使密碼寫錯或 Docker 沒開，`get_engine()` 也不會報錯；一直要到執行 `with engine.connect() as conn:` 的那一刻，才會真正撥出電話並檢查密碼。
2. **誤會二：「我的 Docker 容器裡面已經裝了 `pgvector/pgvector:pg16` 映像檔，所以新建的 `tourism` 資料庫天生就能用向量功能。」**
   * **正確理解**：映像檔裡有 `pgvector` 只是代表「大樓工具間裡有買這顆外掛零件」，但 PostgreSQL 規定**每一間新開的資料庫房間都必須各自執行一次 `CREATE EXTENSION IF NOT EXISTS vector;`**，把零件正式安裝進 `tourism` 房間裡才能使用。
3. **誤會三：「啟用了 `pgvector` 之後，資料庫就會自動幫我們把景點文字變成 AI 向量。」**
   * **正確理解**：`pgvector` 只負責「儲存向量數字」與「計算向量距離」，它本身不會把中文變成向量。把中文轉成向量的工作要到 Phase 6 由 Embedding 模型來做，在 Phase 0 到 Phase 4 期間，`pgvector` 只是「插座已經裝好通電、等待電器插上去」的待命狀態。

---

### Phase 2：TDX 觀光景點資料下載（ETL - Extract）

#### (1) 這個 Phase 在幹嘛？
派一支自動採購程式，拿著你的金鑰去交通部 TDX 網站換取「24 小時臨時通行證」，再像翻書一樣每次翻 500 筆、遇到限速紅燈就乖乖停車等綠燈，把全台灣 5,946 筆景點的原始資料一筆不漏載回家存成 `data/raw/attractions.json`。

#### (2) 為什麼一定要有這個 Phase？跳過會發生什麼具體壞事？
先認識這個階段登場的專有名詞：
* **API（Application Programming Interface，應用程式介面）與 TDX API**
  * **生活比喻**：一般人上網是用眼睛看花花綠綠的網頁菜單；`API` 則是餐廳在後門開給「電腦程式專用」的「得來速取餐窗口」，程式只要照規定的暗號遞出點餐單，窗口就會直接遞出一盒乾淨的資料包裹。`TDX API` 就是中華民國交通部建置的「運輸資料流通服務平台（Transport Data eXchange）」官方資料窗口。
  * **真實意思**：軟體系統之間透過標準通訊協定交換結構化資料的介面端點；本專案呼叫的是 TDX 底下交通部觀光署的「觀光資訊資料庫開放資料 V2」端點。
* **API Key（`Client ID` 與 `Client Secret`）、OAuth2 與 Access Token**
  * **生活比喻**：去政府大樓辦事時，`Client ID` 與 `Client Secret` 是你的「身分證字號與印章（API Key）」；但你不會每走過一道門都把印章掏出來晃（太容易被偷了），你會先去一樓大廳櫃檯驗一次身分證與印章，換一張掛在胸前、效期只有 24 小時的「臨時感應門禁卡（`Access Token`）」，接下來去各樓層搬資料只要刷這張感應卡就好。這整套「先驗身分換臨時卡、再刷卡拿資料」的安全規矩就叫做 `OAuth2`。
  * **真實意思**：`Client ID` / `Client Secret` 是 TDX 核發給會員的長期驗證憑證；`OAuth2`（此處使用 `client_credentials` 機器對機器授權流程）是國際標準授權協定；`Access Token` 是驗證成功後伺服器簽發的短期存取權杖（TDX 效期為 86,400 秒，即 24 小時）。
* **HTTP / HTTPS、Header（標頭）與 HTTP 狀態碼（`200` / `401` / `429`）**
  * **生活比喻**：`HTTPS` 是有加鎖防偷看的「網路郵差送信規矩」；`Header（標頭）` 是貼在信封外面的「收發件說明貼紙」（例如貼上門禁卡號碼、註明希望回信裝在什麼格式的信封裡）；`HTTP 狀態碼` 是對方回信時蓋在信封上的「三位數結果印章」：
    * `200`：大吉大利，成功給你資料！
    * `401`：門禁卡無效或過期了，不准進來！
    * `429`：你跑太快、1 分鐘內敲門太多次了（超過限速），先去旁邊罰站一下再來！
  * **真實意思**：`HTTPS` 是經 TLS 加密的超文本傳輸協定；`Header` 是請求與回應中傳遞中繼控制資訊的鍵值對；`200 OK`、`401 Unauthorized`、`429 Too Many Requests` 為標準狀態碼。
* **OData（`$top` 與 `$skip` 分頁參數）與 Swagger / OpenAPI**
  * **生活比喻**：`Swagger / OpenAPI`（即 `note/` 資料夾裡那份 4,627 行的 `.json` 檔）是政府發的「得來速點餐說明書」，上面寫清楚每個窗口有哪些參數可以用。`OData` 是一種標準點餐語法，其中 `$top=500` 代表「這趟給我拿 500 筆」，`$skip=1000` 代表「跳過前面已經拿過的 1,000 筆，從第 1,001 筆開始拿」。
  * **真實意思**：`OpenAPI（舊稱 Swagger）` 是描述 RESTful API 規格的標準格式；`OData` 是支援網址查詢參數（如 `$top` 限制筆數、`$skip` 偏移量分頁、`$filter` 篩選）的資料存取協定。
* **JSON（JavaScript Object Notation）與巢狀結構（Nested Structure）**
  * **生活比喻**：一種像「大紙箱裡面裝小盒子、小盒子上面都貼著名稱標籤」的純文字打包格式。大括號 `{}` 代表一個貼了標籤的物件盒子，中括號 `[]` 代表一排排隊的清單陣列。盒子裡面又裝著盒子的結構就叫「巢狀結構」（像俄羅斯娃娃）。
  * **真實意思**：輕量級純文字資料交換格式，由「鍵值對物件（`{"key": value}`）」與「有序陣列（`[item1, item2]`）」自由組合而成，支援多層級巢狀資料。

**跳過 Phase 2（不把原始 JSON 存下來）會發生的真實災難舉例**：
在我們實際執行下載時，TDX 伺服器每抓 5 頁（2,500 筆）就會回傳一次 `HTTP 429 API rate limit exceeded`（每分鐘限流 5 次請求），整趟抓完 5,946 筆要花 130.7 秒（超過 2 分鐘）。如果你不把原始資料存成硬碟裡的 `data/raw/attractions.json`，而是每次調整清洗規則或畫圖時都重新上網跟 TDX 抓，不但每次改一行程式就要乾等 2 分多鐘，一天多試幾次還會把當日 API 額度刷爆被鎖帳號！先把原始檔完整存下來，後面 Phase 3 清洗不管重跑 100 次都只要 1 秒鐘，而且零網路流量。

#### (3) 這個 Phase 產生了哪些檔案？

| 檔案名稱 | 存放路徑 | 檔名意思與裡面長什麼樣子 | 給誰用的 | 刪掉它會發生什麼事 |
| :--- | :--- | :--- | :--- | :--- |
| [get_attractions.py](file:///d:/my_project/ai-travel-advisor-rag/src/get_attractions.py) | `src/get_attractions.py` | 取得景點程式；共 287 行，負責換取 TDX Token、分頁循環下載、自動處理 `429` 限流等待、去重並存檔驗證 | 給開發者需要從 TDX 下載或更新全台最新景點資料時執行 | 無法自動向 TDX 重新下載最新景點資料。 |
| [attractions.json](file:///d:/my_project/ai-travel-advisor-rag/data/raw/attractions.json) | `data/raw/attractions.json` | 原始景點資料檔；大小 `13.92 MB`（共 389,398 行），裝著全台灣 `5,946` 筆景點、每筆各有 `32` 個欄位的完整原始 JSON 陣列 | 給 Phase 3 的 `src/clean_attractions.py` 讀取進行清洗轉換 | 執行 `clean_attractions.py` 時會立刻報錯 `[ERROR] 找不到原始資料檔案`，必須再花 2 分多鐘重跑 `get_attractions.py` 下載。 |

#### (4) [src/get_attractions.py](file:///d:/my_project/ai-travel-advisor-rag/src/get_attractions.py) 關鍵程式碼逐段解釋

**A. 檢查 `.env` 金鑰並向 TDX 換取臨時通行證（第 24 到 73 行）**
```python
    client_id = (os.getenv("TDX_CLIENT_ID") or "").strip()
    client_secret = (os.getenv("TDX_CLIENT_SECRET") or "").strip()
    ...
    payload = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    }
    headers = {"content-type": "application/x-www-form-urlencoded"}
    response = session.post(AUTH_URL, data=payload, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS)
```
* `.strip()`：幫讀出來的金鑰把頭尾不小心多按到的空白鍵或換行符號剪掉（很多新手複製貼上金鑰時多複製一個空白，沒加 `.strip()` 就會驗證失敗）。
* `if missing: raise RuntimeError(...)`：如果 `.env` 忘了填金鑰，程式直接主動踩煞車並印出中文提示告訴你缺哪一個變數，不會傻傻拿空字串去撞 TDX 伺服器。
* `session.post(AUTH_URL, data=payload, headers=headers, timeout=30)`：用 `requests` 套件向 TDX 的認證櫃檯網址（`.../openid-connect/token`）寄出一封 `POST` 申請信（`POST` 專門用來傳遞表單或機密帳號資料，資料包在信封肚子 `data` 裡，不會露在網址上）。
  * 如果金鑰正確：TDX 回傳狀態碼 `200`，信裡是一包 JSON，包含長達幾百個英數字母的 `"access_token"` 與 `"expires_in": 86400`（代表這張卡 24 小時內有效）。
  * 如果金鑰打錯一個字：TDX 會回傳狀態碼 `401`，我們的程式第 57 行攔截到 `status_code != 200`，就會印出 `取得 Access Token 失敗！HTTP 狀態碼: 401，回應內容: {"error":"invalid_client"...}`。

**B. 建立取資料專用的信封貼紙（第 76 到 82 行）**
```python
def build_data_headers(access_token: str) -> dict[str, str]:
    return {
        "authorization": f"Bearer {access_token}",
        "Accept": "application/json;odata.metadata=none",
        "Accept-Encoding": "gzip",
    }
```
* `"authorization": f"Bearer {access_token}"`：`Bearer` 的意思是「持卡人」，後面空一格貼上剛拿到的門禁卡號碼。如果漏掉 `"Bearer "` 後面那個空白鍵，TDX 警衛會看不懂卡號而直接回傳 `401` 趕人！
* `"Accept": "application/json;odata.metadata=none"`：照著 `Swagger` 說明書寫的規格，告訴 TDX「請給我純粹的 JSON 資料就好，不要附帶 OData 冗長的系統描述頭（`metadata=none`）」。
* `"Accept-Encoding": "gzip"`：請 TDX 把幾 MB 的文字先用 `gzip` 壓縮打包再傳過來，`requests` 收到後會自動解壓縮，大幅節省網路下載時間。

**C. 分頁迴圈與限速紅燈自動等待機制（第 100 到 193 行）**
```python
    while True:
        params = {"$top": PAGE_SIZE, "$skip": skip}
        ...
        response = session.get(ATTRACTIONS_URL, headers=headers, params=params, timeout=30)
```
* `PAGE_SIZE = 500`：因為 `Swagger` 規格書第 128 行明文規定這個景點窗口單次 `$top` 上限最多就是 `500` 筆（如果不寫 `$top`，預設只給少少的 `10` 筆！）。所以我們用 `while True:` 無限迴圈，第 1 頁傳 `$top=500, $skip=0`（拿第 1~500 筆），拿完後第 190 行 `skip += batch_count` 把 `skip` 加 500，第 2 頁傳 `$top=500, $skip=500`（拿第 501~1000 筆）... 一路翻到第 12 頁拿到最後 `446` 筆（累計 `5,946` 筆），第 13 頁傳 `$skip=5946` 時 TDX 回傳空陣列 `{"value": []}`（`batch_count == 0`），程式確認一滴不剩了，才執行 `break` 跳出迴圈收工！
* **遇到 `429` 限速紅燈怎麼辦（第 133 到 145 行）**：
  ```python
  if response.status_code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
      retry_after = response.headers.get("Retry-After")
      if retry_after and retry_after.isdigit():
          wait_sec = max(int(retry_after) + 1, 5)
  ```
  當我們抓完前 5 頁（2,500 筆）準備抓第 6 頁時，撞上了 TDX「每分鐘最多 5 次請求」的速限，TDX 回傳了 `HTTP 429`，並在信封貼紙附上 `"Retry-After": "51"`（意思是：請再等 51 秒鐘額度才會重置）。我們的程式聰明地讀出這張貼紙，加 1 秒保險變成 `time.sleep(52)` 乖乖睡 52 秒後再重試第 6 頁，立刻就拿到 `HTTP 200` 繼續往下抓！如果沒有這段設計，程式抓到第 2,500 筆就會直接崩潰失敗。

**D. 寫入 UTF-8 JSON 檔案（第 200 到 208 行）**
```python
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
```
* `encoding="utf-8"`：指定用全球通用的 `UTF-8` 萬國碼存檔（Windows 繁體中文電腦如果不寫這句，預設會用古老的 `cp950 / Big5` 編碼，遇到罕見中文字或特殊符號就會當場報錯 `UnicodeEncodeError`）。
* `ensure_ascii=False`：極度重要！如果不加這句，Python 的 `json.dump` 預設會把所有中文字都轉成人類看不懂的 `\u592a\u5e73\u5c71` 亂碼代號；設為 `False` 才會原汁原味保留「太平山」中文字。
* `indent=2`：每一層縮排空 2 格並換行排版，打開檔案時才不會 5,946 筆全部擠在同一行害編輯器當機。

#### (5) 這個 Phase 產生的資料長什麼樣子？
以下節錄自 [data/raw/attractions.json](file:///d:/my_project/ai-travel-advisor-rag/data/raw/attractions.json) 第 1 筆「太平山國家森林遊樂區」的真實原始結構（共 **32 個欄位**，文字過長處以括號標示實際總字數，陣列僅保留第 1 筆代表結構）：

```json
{
  "AttractionID": "Attraction_345040000G_000001",
  "AttractionName": "太平山國家森林遊樂區",
  "AlternateNames": [],
  "Description": "蹦蹦車、溫泉、高山湖泊、巨木森林與國寶山毛櫸，鋪成了太平山國家森林遊樂區超過百年歷史的綿長軌跡。  太平山舊稱「眠腦」...（實際共 502 字）",
  "PositionLat": 24.5574676798311,
  "PositionLon": 121.499499620269,
  "Geometry": null,
  "AttractionClasses": [16],
  "ServiceTimeInfo": "",
  "TrafficInfo": "［開車前往］從台北出發（經宜蘭交流道）：台北→國道5號→宜蘭(交流道)...（實際共 913 字）",
  "ParkingInfo": "大型車：100元。小型車：100元。機車：20元。",
  "Facilities": [],
  "ServiceStatus": 1,
  "IsPublicAccess": 1,
  "IsAccessibleForFree": null,
  "FeeInfo": "",
  "PaymentMethods": [],
  "WebsiteUrl": "https://recreation.forest.gov.tw/Forest/RA?typ_id=0100001",
  "ReservationURLs": ["https://forestpass.welcometw.com/tour/listAll?category=p8b"],
  "MapURLs": [],
  "SameAsURLs": [],
  "VisitDuration": null,
  "AssetsClass": null,
  "Tags": ["賞楓", "雲海", "檜木原始林", "溫泉", "台灣山毛櫸", "太平山俱樂部", "翠峰湖", "太平山", "蹦蹦車"],
  "Remarks": "",
  "UpdateTime": "2026-12-12T12:20:11+08:00",
  "PostalAddress": {
    "City": "宜蘭縣",
    "CityCode": "10002",
    "Town": "大同鄉",
    "TownCode": "10002110",
    "ZipCode": "267",
    "StreetAddress": "太平巷58之1號"
  },
  "Telephones": [{"Tel": "(03)9770766", "Ext": null}],
  "Images": [{"Name": "翠峰湖日出", "Description": "照片提供｜宜蘭分署", "URL": "https://...", "Width": null, "Height": null, "Keywords": []}],
  "Organizations": [],
  "LocatedCities": [],
  "SocialMediaURLs": [{"Name": "太平山國家森林遊樂區", "Description": null, "Class": null, "URL": "https://www.facebook.com/tps100.forest", "Keywords": [], "Tags": []}]
}
```

**這 32 個原始欄位逐欄完整解釋**：
1. `AttractionID`：TDX 編配的全台唯一景點識別編號（如同景點的身分證字號）。
2. `AttractionName`：景點正式中文名稱。
3. `AlternateNames`：景點別名或舊稱清單（陣列）。
4. `Description`：景點特色與歷史故事文字介紹（注意原文中間夾雜了連續兩個空白 `"  "`）。
5. `PositionLat`：景點位置的地球緯度數值。
6. `PositionLon`：景點位置的地球經度數值。
7. `Geometry`：GIS 地理多邊形空間圖資字串（多數景點為 `null`，代表空值）。
8. `AttractionClasses`：觀光署定義的景點分類數字代碼陣列（例如 `16` 代表森林遊樂區分類）。
9. `ServiceTimeInfo`：開放時間文字說明。
10. `TrafficInfo`：自行開車與搭乘大眾運輸的路線說明。
11. `ParkingInfo`：停車場位置與收費標準說明。
12. `Facilities`：園區服務設施清單（如無障礙廁所、哺乳室等）。
13. `ServiceStatus`：營運狀態代碼（`1` 代表正常開放中）。
14. `IsPublicAccess`：是否對公眾開放（`1` 代表公開開放）。
15. `IsAccessibleForFree`：是否免費入場（`null` 代表未標註）。
16. `FeeInfo`：門票收費文字說明。
17. `PaymentMethods`：支援的付款方式清單。
18. `WebsiteUrl`：官方網站網址。
19. `ReservationURLs`：線上預約或購票網址清單。
20. `MapURLs`：園區導覽地圖圖片網址清單。
21. `SameAsURLs`：其他參考介紹網址清單。
22. `VisitDuration`：建議停留時間。
23. `AssetsClass`：文化資產古蹟等級代碼。
24. `Tags`：景點主題關鍵字標籤清單（陣列，如 `["賞楓", "雲海", ...]`）。
25. `Remarks`：旅遊注意事項與備註。
26. `UpdateTime`：該筆資料在 TDX 最後更新的日期與時間。
27. `PostalAddress`：**巢狀物件盒子**，裡面包著 `City`（縣市）、`CityCode`（縣市代碼）、`Town`（鄉鎮市區）、`TownCode`（鄉鎮代碼）、`ZipCode`（郵遞區號）、`StreetAddress`（街道門牌）。
28. `Telephones`：**巢狀物件陣列**，每筆含 `Tel`（電話號碼）與 `Ext`（分機）。
29. `Images`：**巢狀照片物件陣列**，每張照片含名稱、版權說明、圖片網址與寬高。
30. `Organizations`：管理機關或主辦單位資訊陣列。
31. `LocatedCities`：**巢狀所在行政區陣列**，針對跨縣市或無門牌的自然景點（如高山步道），會在此紀錄所在縣市與鄉鎮。
32. `SocialMediaURLs`：**巢狀社群媒體陣列**，存放 Facebook、Instagram、YouTube 等連結。

#### (6) 這個 Phase 的驗收條件到底在驗什麼？
當畫面印出 `Page 01` 到 `Page 13`（0 筆結束），並顯示 `下載總筆數 : 5946 筆`、`檔案大小 : 13.92 MB` 時，背後電腦驗證了 4 件事：
1. `.env` 裡的 `TDX` 金鑰真實有效，成功通過 OAuth2 驗證取得 Token。
2. 分頁參數 `$top` 與 `$skip` 計算精準銜接，且 `Retry-After` 限流等待機制成功化解了 3 次 `HTTP 429` 阻擋，沒有漏抓任何一頁。
3. 直到伺服器回傳 `0 筆` 才停手，證明不是只抓到冰山一角的測試資料，而是抓齊了當下 TDX 平台上的全量 5,946 筆台灣景點。
4. 全部資料以合法 UTF-8 JSON 格式完整落地寫入硬碟，無缺損截斷。

#### (7) 這個 Phase 最容易讓新手誤會的 3 個地方
1. **誤會一：「我只要呼叫一次景點 API 網址、不要寫 `$top`，TDX 就會一次把全台灣 5,946 筆全部吐給我。」**
   * **正確理解**：根據 `Swagger` 規格書第 130 行，這個 OData V2 端點如果不傳 `$top`，**預設只會給你 `10` 筆**！而且就算你寫 `$top=10000`，它的單次上限也是 `500` 筆。沒有寫 `$skip` 分頁迴圈的人，永遠只會拿到前 10 筆或前 500 筆資料。
2. **誤會二：「收到 `HTTP 429` 錯誤代表程式寫壞了，或是帳號被永久封鎖了。」**
   * **正確理解**：`429 Too Many Requests` 是 API 平台保護伺服器不被刷爆的「正常交通號誌」，只要讀取回應標頭裡的 `Retry-After` 秒數乖乖等待冷卻，額度就會自動恢復。
3. **誤會三：「之前測試檔 `auth_TDX.py` 可以跑，直接把裡面的金鑰留著用就好，不用改讀 `.env`。」**
   * **正確理解**：測試檔寫死金鑰是極高風險的臨時作法；正式程式 `src/get_attractions.py` 完全不寫任何半個金鑰字元，一律由 `os.getenv()` 從被 `.gitignore` 保護的 `.env` 讀取，才能安全地把程式碼放上 GitHub。

---

### Phase 3：資料清洗與欄位展平（ETL - Transform）

#### (1) 這個 Phase 在幹嘛？
把 Phase 2 載回來那包又厚又多層的「俄羅斯娃娃 JSON 大包裹（32 欄）」拆開攤平，精選出最有價值的 13 個欄位、洗掉隱藏髒字元、檢查台灣經緯度座標有沒有亂飛，最後印成一張任何表格軟體都能直接打開的乾淨表格 `data/processed/clean_attractions.csv`。

#### (2) 為什麼一定要有這個 Phase？跳過會發生什麼具體壞事？
先認識這個階段登場的專有名詞：
* **資料清洗（Data Cleaning）與欄位展平（Flattening）**
  * **生活比喻**：`欄位展平` 是把大紙箱裡的小珠寶盒（例如 `PostalAddress` 裡面的 `City`）拆開來，直接把「宜蘭縣」平鋪擺在桌面上，不用再開兩層盒子才看得到；`資料清洗` 則是把菜葉上的泥沙（多餘換行、控制碼、重複資料、寫錯到外太空的座標）洗乾淨挑掉。
  * **真實意思**：`欄位展平` 是將多層巢狀 JSON 物件與陣列提取轉換為單層二維平面欄位；`資料清洗` 是針對重複值、缺失值、異常範圍數值與不規則字串進行標準化處理的過程。
* **CSV（Comma-Separated Values，逗號分隔值）與 `UTF-8-SIG`（BOM）**
  * **生活比喻**：`CSV` 是用純文字寫成的「極簡版 Excel 表格」，第一行寫欄位標題，下面每一行是一筆資料，格子跟格子之間用半形逗號 `,` 隔開。`UTF-8-SIG` 則是在檔案最開頭蓋上一個 3 位元組的隱形印章（叫做 `BOM`，位元組為 `EF BB BF`），專門用來提醒微軟的 Excel 與 Power BI：「這份檔案是 UTF-8 中文編碼喔，打開時千萬別用舊編碼開成亂碼！」。
  * **真實意思**：`CSV` 是通用平面表格文字格式；`utf-8-sig` 是附帶 Byte Order Mark 標記的 UTF-8 編碼，解決 Windows 平台上 Excel 直接雙擊開啟 UTF-8 CSV 時中文顯示亂碼的問題。
* **pandas、DataFrame 與 numpy**
  * **生活比喻**：`pandas` 是裝在 Python 裡面的「超高速自動化 Excel 機器人」，處理幾萬行表格只要零點幾秒；`DataFrame` 就是這個機器人手裡拿著的那張「記憶體內的虛擬大表格」；`numpy` 則是幫 `pandas` 做高速數學運算與標記「空數值（`NaN`）」的底層算盤引擎。
  * **真實意思**：`pandas` 是 Python 核心資料分析套件；`DataFrame` 是其具備列索引與欄位型別的二維表格資料結構；`numpy` 是 Python 科學數值運算基礎套件。
* **`NaN`（Not a Number，非數值 / 缺失數值標記）**
  * **生活比喻**：數學考卷分數欄上的「缺考空白記號」，代表這一格目前沒有有效數字（不能填 `0`，因為缺考跟考 `0` 分是兩回事！）。
  * **真實意思**：浮點數運算標準中用來表示「缺失或無效數值」的特殊標記，在 `pandas` 中用來代表數值欄位的空值。
* **正規表達式（Regular Expression，Python 的 `re` 模組）**
  * **生活比喻**：文字世界裡的「智慧吸塵器濾網」，只要設定好規則（例如「把所有隱形控制字元或連續好幾個空白吸走」），一掃過去整篇文章瞬間變乾淨。
  * **真實意思**：使用特定語法規則來搜尋、比對與替換字串模式的字串處理工具。

**跳過 Phase 3 會發生的真實災難舉例**：
如果不經過 Phase 3 清洗展平，直接拿原始資料硬塞進資料庫與 Power BI：
1. 原始 JSON 裡根本沒有叫做 `city` 的頂層欄位！縣市躲在 `PostalAddress` 裡面的 `City`，一般表格匯入工具只看得到整坨 `{'City': '宜蘭縣', 'CityCode': '10002'...}` 字串，Power BI 完全沒辦法按「新北市、臺南市」分組畫縣市長條圖。
2. 原始 `Description` 裡有大量換行符號與連續空白（例如武陵國家森林遊樂區介紹裡有分段換行與條列符號），若未清理控制字元與換行，部分簡易 CSV 讀取器會把「一段有 5 次換行的景點介紹」誤判成「5 筆壞掉的新景點」，整張表格欄位全部錯位歪掉！

#### (3) 這個 Phase 產生了哪些檔案？

| 檔案名稱 | 存放路徑 | 檔名意思與裡面長什麼樣子 | 給誰用的 | 刪掉它會發生什麼事 |
| :--- | :--- | :--- | :--- | :--- |
| [clean_attractions.py](file:///d:/my_project/ai-travel-advisor-rag/src/clean_attractions.py) | `src/clean_attractions.py` | 清洗景點程式；共 224 行，讀取 `attractions.json`、執行 13 欄位映射展平、文字清理、去重、台灣經緯度範圍檢查、匯出 CSV 並印出完整資料品質體檢報告 | 給開發者在下載完原始 JSON 後執行資料清洗與品質檢查 | 無法把原始 JSON 自動轉換為乾淨的標準 CSV 檔。 |
| [clean_attractions.csv](file:///d:/my_project/ai-travel-advisor-rag/data/processed/clean_attractions.csv) | `data/processed/clean_attractions.csv` | 乾淨景點表格檔；大小 `4.64 MB`（共 5,947 行：第 1 行標題 + 5,946 筆景點），含 `utf-8-sig` 標記與 13 個乾淨平面欄位 | 給 Phase 4 的 `src/load_to_db.py` 讀取寫入資料庫，也可直接用 Excel 或 Power BI 開啟檢視 | `src/load_to_db.py` 執行時會報錯 `FileNotFoundError: 找不到清洗後的 CSV 檔案`，無法入庫。 |

#### (4) [src/clean_attractions.py](file:///d:/my_project/ai-travel-advisor-rag/src/clean_attractions.py) 關鍵程式碼逐段解釋

**A. 文字吸塵器函式 `clean_text`（第 17 到 18 行、第 51 到 58 行）**
```python
CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b\ufeff]")
MULTI_SPACE_RE = re.compile(r"[\r\n\t\u3000 ]+")

def clean_text(value: object) -> str:
    if value is None:
        return ""
    text = str(value)
    text = CONTROL_CHAR_RE.sub("", text)
    text = MULTI_SPACE_RE.sub(" ", text)
    return text.strip()
```
* `if value is None: return ""`：如果原始 JSON 裡某一格是 `null`（Python 讀進來變成 `None`），直接轉成乾淨的空字串 `""`（如果不寫這句，`str(None)` 會變成英文字 `"None"`，害資料庫以為這個景點的票價叫做 `"None"`！）。
* `CONTROL_CHAR_RE.sub("", text)`：把肉眼看不見卻會害資料庫報錯的電腦控制碼（例如 `\x00` 空字元，PostgreSQL 的 `TEXT` 欄位嚴格禁止 `\x00`，碰到會直接報錯拒絕寫入！）與零寬空白（`\u200b`）全部刪除。
* `MULTI_SPACE_RE.sub(" ", text)`：把斷行（`\r\n`）、Tab 鍵（`\t`）、全形空白（`\u3000`）或連續好幾個空白鍵，統一壓縮成「單一一個半形空白」，讓長篇介紹變成乾淨緊湊的一段話。

**B. 雙層縣市鄉鎮尋寶函式 `extract_location_field`（第 61 到 81 行）**
```python
    postal = record.get("PostalAddress")
    if isinstance(postal, dict):
        val = clean_text(postal.get(field_name))
        if val:
            return val

    located_cities = record.get("LocatedCities")
    if isinstance(located_cities, list) and len(located_cities) > 0:
        first_loc = located_cities[0]
        if isinstance(first_loc, dict):
            val = clean_text(first_loc.get(field_name))
            if val:
                return val
    return ""
```
* 這段程式在跟單筆 JSON 字典說話：先去第 1 順位 `PostalAddress`（郵政地址盒子）找 `City` 或 `Town`；如果找到且不是空字串就直接回傳。萬一遇到深山步道沒有門牌地址（`PostalAddress` 是空的），就自動啟動備案去第 2 順位 `LocatedCities`（所在行政區清單）的第 1 筆（`[0]`）裡面找；如果兩邊都沒有，才安全回傳空字串 `""`。

**C. 標籤陣列攤平函式 `flatten_tags`（第 84 到 93 行）**
```python
    return ", ".join(cleaned_tags)
```
* 資料庫的一般文字欄位跟 Power BI 不能直接吃 Python 的陣列 `['賞楓', '雲海']`，所以 `", ".join(...)` 把陣列裡每個標籤用逗號加空白串成一條乾淨字串 `"賞楓, 雲海"`；如果是空陣列 `[]` 就變成空字串 `""`。

**D. 移除無效資料與去重複（第 134 到 143 行）**
```python
    valid_mask = (df["id"] != "") & (df["name"] != "")
    df = df.loc[valid_mask].copy()
    df = df.drop_duplicates(subset=["id"], keep="first").reset_index(drop=True)
```
* `(df["id"] != "") & (df["name"] != "")`：請 `pandas` 逐列檢查「身分證 `id` 不能是空的，**而且**景點名稱 `name` 也不能是空的」，只有兩項都合格的景點才留下來。
* `df.drop_duplicates(subset=["id"], keep="first")`：如果發現兩列擁有完全一模一樣的 `id`，只保留第一次出現的那一筆（`keep="first"`），把後面重複出現的刪掉。

**E. 台灣經緯度合理範圍檢查（第 13 到 14 行、第 146 到 165 行）**
```python
LAT_MIN, LAT_MAX = 21.5, 26.5
LON_MIN, LON_MAX = 118.0, 122.5
...
    valid_coord_mask = (
        df["latitude"].notna()
        & df["longitude"].notna()
        & (df["latitude"] != 0.0)
        & (df["longitude"] != 0.0)
        & df["latitude"].between(LAT_MIN, LAT_MAX, inclusive="both")
        & df["longitude"].between(LON_MIN, LON_MAX, inclusive="both")
    )
    df.loc[~valid_coord_mask, ["latitude", "longitude"]] = np.nan
```
* `pd.to_numeric(..., errors="coerce")`：強制把經緯度轉成小數（浮點數）；萬一裡面混進了英文字或怪符號，`errors="coerce"` 不會讓程式崩潰，而是把它標記成 `NaN`（無效空值）。
* 台灣本島加金門、馬祖、澎湖、蘭嶼、小琉球，全部落在北緯 `21.5° ~ 26.5°`、東經 `118.0° ~ 122.5°` 這個方框內（本次 5,946 筆實測落點為緯度 `21.958724 ~ 26.382987`、經度 `118.169180 ~ 122.004780`，全數合格！）。
* **注意第 164 行的精妙設計**：`df.loc[~valid_coord_mask, ["latitude", "longitude"]] = np.nan`。如果未來政府有一筆新景點把經緯度誤填成 `(0, 0)`，我們**只把它的經緯度兩格清空成 `NaN`，但保留這筆景點本身**！這樣 Power BI 算「全台景點總數」時不會少算它，而畫地圖時則會自動略過空白座標，不會把點畫到幾內亞灣外海去。

#### (5) 這個 Phase 產生的資料長什麼樣子？
以下節錄自 [data/processed/clean_attractions.csv](file:///d:/my_project/ai-travel-advisor-rag/data/processed/clean_attractions.csv) 的真實第 1 行標題列與第 2 行「太平山國家森林遊樂區」清洗後資料（長文字處以括號標註，其餘與檔案一字不差）：

```csv
id,name,city,town,description,latitude,longitude,traffic_info,parking_info,fee_info,service_time,tags,website_url
Attraction_345040000G_000001,太平山國家森林遊樂區,宜蘭縣,大同鄉,蹦蹦車、溫泉、高山湖泊、巨木森林與國寶山毛櫸，鋪成了太平山國家森林遊樂區超過百年歷史的綿長軌跡。 太平山舊稱「眠腦」...（清洗後共 498 字，原本連續兩個空白已被壓縮成單一空白）,24.5574676798311,121.499499620269,［開車前往］從台北出發（經宜蘭交流道）...（共 913 字）,大型車：100元。小型車：100元。機車：20元。,,,"賞楓, 雲海, 檜木原始林, 溫泉, 台灣山毛櫸, 太平山俱樂部, 翠峰湖, 太平山, 蹦蹦車",https://recreation.forest.gov.tw/Forest/RA?typ_id=0100001
```

**清洗後 13 個欄位逐欄對照說明**：
1. `id`：由 `AttractionID` 映射而來的唯一識別碼。
2. `name`：由 `AttractionName` 清理後的景點名稱。
3. `city`：從巢狀 `PostalAddress.City`（或備案 `LocatedCities[0].City`）拆出來的縣市名稱（如 `宜蘭縣`）。
4. `town`：從巢狀 `PostalAddress.Town`（或備案 `LocatedCities[0].Town`）拆出來的鄉鎮市區名稱（如 `大同鄉`）。
5. `description`：清理完連續空白與換行後的純文字景點介紹。
6. `latitude`：確認在 `21.5 ~ 26.5` 之間的緯度小數。
7. `longitude`：確認在 `118.0 ~ 122.5` 之間的經度小數。
8. `traffic_info`：交通路線文字資訊。
9. `parking_info`：停車場與停車費文字資訊。
10. `fee_info`：票價說明（注意上方範例出現連續逗號 `,,,`，代表 `fee_info` 與 `service_time` 這兩格在原始資料裡是空的！）。
11. `service_time`：開放時間說明。
12. `tags`：用逗號串接好的主題標籤字串；因為內容本身含有逗號 `, `，所以 CSV 自動在頭尾加上雙引號 `"賞楓, 雲海, ..."` 包起來，避免逗號被誤認成換下一格！
13. `website_url`：景點官方網址。

#### (6) 這個 Phase 的驗收條件到底在驗什麼？
當 `clean_attractions.py` 印出統計報告顯示「原始 5,946 筆 -> 最終 5,946 筆」、「缺少 city / description / 經緯度皆為 0 筆」、「無 tags 標籤為 5,904 筆」時，背後電腦幫我們確認了 3 件大事：
1. **資料零耗損且高品質**：這批 TDX V2 景點每一筆都有完整縣市、鄉鎮、描述與合格台灣座標。
2. **提前發現資料特徵陷阱**：我們從統計報告提早發現 **5,946 筆裡有高達 5,904 筆沒有填 `tags` 標籤（只有 42 筆有填）**！這項情報價值連城：它提醒我們在 Phase 5 Power BI 做主題分類、以及 Phase 6 做 AI 向量時，絕對不能只靠 `tags` 欄位，必須靠 `name` + `description` 裡面的豐富文字來分析！
3. **檔案大小瘦身與編碼合格**：把不用的照片陣列與冗長巢狀結構拿掉後，檔案從 `13.92 MB` 精簡為 `4.64 MB`，且檔頭已寫入 `EF BB BF`（`utf-8-sig`）防亂碼印章。

#### (7) 這個 Phase 最容易讓新手誤會的 3 個地方
1. **誤會一：「既然這批資料跑出來『去重移除 0 筆、座標異常 0 筆』，那去重跟檢查座標的程式碼就是多寫的廢話，可以刪掉。」**
   * **正確理解**：真實世界的政府開放資料每週都在更新，今天 5,946 筆很乾淨，不代表下個月某個鄉公所新上傳的 50 筆資料不會填錯座標或重複編號。保留這些防呆檢查，才能確保未來每次重跑 ETL 都一樣安全。
2. **誤會二：「座標填錯的景點是壞資料，應該整筆刪掉才乾淨。」**
   * **正確理解**：如果某個知名老街只是承辦人漏填經緯度，整筆刪掉會害「該縣市景點總數」少算，更會害 AI 旅遊顧問完全不知道這條老街的存在！只把錯誤座標設為空值、保留景點文字資料，才是專業的資料工程做法。
3. **誤會三：「存 CSV 用 `utf-8` 跟 `utf-8-sig` 差不多，隨便選一個就好。」**
   * **正確理解**：在 Windows 電腦上直接點兩下用 Excel 開啟純 `utf-8` 的 CSV，所有的中文字都會變成天書亂碼；只有用 `utf-8-sig` 加上 BOM 標記，Excel 與 Power BI 才能自動認出中文。

---

### Phase 4：資料寫入 PostgreSQL（ETL - Load）

#### (1) 這個 Phase 在幹嘛？
在 PostgreSQL 的 `tourism` 倉庫裡按照嚴格圖紙釘好 `attractions` 十四格大貨架，並把 `clean_attractions.csv` 裡的 5,946 筆景點，分 6 批在 0.31 秒內安全上架完畢，而且就算重複執行 10 次也不會產生重複垃圾資料。

#### (2) 為什麼一定要有這個 Phase？跳過會發生什麼具體壞事？
先認識這個階段登場的專有名詞：
* **DDL（Data Definition Language，資料定義語言）**
  * **生活比喻**：在還沒放任何貨物進去之前，先交給木工師傅的「鐵架規格施工圖紙」（規定每一格叫什麼名字、只能放數字還是文字、哪一格當身分證）。
  * **真實意思**：SQL 語言中用來建立、修改或刪除資料表結構的語法（例如 `CREATE TABLE`、`ALTER TABLE`）。
* **主鍵（Primary Key）**
  * **生活比喻**：貨架第一格裝上的「唯一身分證防呆鎖」，系統強制規定這一格**不准空白（`NOT NULL`）**，而且整座貨架上**絕對不准出現兩筆一模一樣的號碼（`UNIQUE`）**。
  * **真實意思**：資料表中用來唯一識別每一列資料的欄位約束條件，資料庫會自動為主鍵建立高速索引（Index）。
* **`NULL`（SQL 資料庫的空值）**
  * **生活比喻**：資料庫格子裡的「官方空白狀態」，代表這一格目前沒有填寫資料（注意：跟填了數字 `0` 或寫了四個英文字母 `"NULL"` 完全不同）。
  * **真實意思**：關聯式資料庫中表示「未知或不存在資料」的特殊標記。
* **冪等（Idempotent）與 Upsert（`ON CONFLICT DO UPDATE`）**
  * **生活比喻**：`冪等` 就像電梯的「關門按鈕」或「電燈的『開』按鈕」，你按 1 次電燈是亮的，你緊張連按 10 次電燈依然是亮的，不會因為多按幾次就把燈泡按爆或變出 10 盞燈。`Upsert`（`Update` 更新 + `Insert` 新增的合體字）就是實現冪等的魔法：搬貨上架時，如果貨架上還沒有這個 `id` 就「直接放上去（Insert）」；如果貨架上已經有同一個 `id` 了，就「把舊資料擦掉換成最新內容（Update）」，既不報錯也不會重複變成兩倍！
  * **真實意思**：`冪等` 指同一操作執行一次與重複執行多次，對系統資料狀態產生的最終結果完全一致；`Upsert` 在 PostgreSQL 中透過 `INSERT ... ON CONFLICT (主鍵) DO UPDATE SET ...` 語法實現。
* **交易（Transaction）**
  * **生活比喻**：銀行轉帳的「同進退保證機制」：從 A 扣錢跟幫 B 加錢綁成同一個包裹，要嘛兩步都成功才算數，萬一中間停電失敗，就全部退回原狀，絕不會發生「錢扣了卻沒入帳」的半調子慘劇。
  * **真實意思**：資料庫將多個讀寫步驟視為單一不可分割的工作單元（具備原子性 Atomicity），在 `SQLAlchemy` 中透過 `with engine.begin() as conn:` 自動管理成功提交（Commit）或失敗回滾（Rollback）。

**跳過 Phase 4（不自己寫建表語法與冪等入庫，或只留 CSV）會發生的真實災難舉例**：
1. 如果只留 CSV 不進 PostgreSQL：到了 Phase 6 要幫 5,946 筆景點加上 `pgvector` 語意向量做 AI 搜尋時，CSV 根本沒有向量搜尋引擎；到了 Phase 10 要紀錄客人的查詢歷史（`query_logs` 資料表）並跟景點表關聯分析時，CSV 也無法做即時寫入與跨表查詢。
2. 如果入庫時偷懶直接用 `pandas` 預設的 `df.to_sql("attractions", engine)` 而不寫明確建表語法：資料庫建出來的 `attractions` 表**會完全沒有主鍵（Primary Key）**！你只要不小心執行兩次程式，資料庫裡的景點就會從 `5,946` 筆暴增成 `11,892` 筆（每個景點都重複兩次），Power BI 畫出來的全台景點數量直接灌水兩倍，AI 推薦出來的 Top 3 景點也會出現兩個一模一樣的太平山！

#### (3) 這個 Phase 產生了哪些檔案？

| 檔案名稱 | 存放路徑 | 檔名意思與裡面長什麼樣子 | 給誰用的 | 刪掉它會發生什麼事 |
| :--- | :--- | :--- | :--- | :--- |
| [schema.sql](file:///d:/my_project/ai-travel-advisor-rag/sql/schema.sql) | `sql/schema.sql` | 資料庫結構圖紙檔；共 25 行，集中記錄 `CREATE EXTENSION IF NOT EXISTS vector;` 與 `CREATE TABLE IF NOT EXISTS attractions (...)` 的完整標準 SQL 語法 | 給開發者查閱資料庫結構、寫技術文件，或在全新資料庫環境手動初始化表格用 | 已入庫的資料庫仍可正常運作，但專案會失去統一記錄資料庫建表語法的規格書。 |
| [load_to_db.py](file:///d:/my_project/ai-travel-advisor-rag/src/load_to_db.py) | `src/load_to_db.py` | 載入資料庫程式；共 203 行，讀取 `clean_attractions.csv`、把 `NaN` 轉為 `None`、執行建表、以每批 1,000 筆執行 `Upsert` 冪等寫入，最後跑 3 個 SQL 查詢驗收 | 給開發者把清洗好的 CSV 寫入或同步更新至 PostgreSQL `tourism` 資料庫 | 已經寫進資料庫的 5,946 筆資料不會消失，但未來重新下載並清洗資料後，將無法自動同步更新進資料庫。 |

#### (4) [src/load_to_db.py](file:///d:/my_project/ai-travel-advisor-rag/src/load_to_db.py) 關鍵程式碼逐段解釋

**A. 跨資料夾借用 `src/db.py` 的連線引擎（第 9 到 14 行）**
```python
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db import get_engine
```
* `sys.path.insert(0, str(PROJECT_ROOT))`：把專案根目錄加進 Python 找工具書的搜尋排行榜第 1 名，這樣第 14 行寫 `from src.db import get_engine`（去 `src` 資料夾裡的 `db.py` 借 `get_engine` 這個函式）就永遠找得到，不用把帳號密碼連線程式碼重複抄一遍！

**B. 把 `pandas` 的 `NaN` 翻譯成資料庫聽得懂的 `None`（第 101 到 109 行）**
```python
def sanitize_value(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, float) and math.isnan(val):
        return None
    if pd.isna(val):
        return None
    return val
```
* `pandas.read_csv` 讀到 CSV 裡面的空白格子（例如太平山沒有填 `fee_info` 與 `service_time`，CSV 裡是 `,,,`）時，`pandas` 會自動把它們填成浮點數的 `NaN`。
* 但如果你把 `NaN` 原封不動傳給 PostgreSQL 的文字欄位或浮點數欄位，會發生怪事：浮點數欄位會真的存進一個叫做 `'NaN'` 的特殊浮點值（在 Power BI 計算平均值時會害整欄算出來變 `NaN`！）。透過 `sanitize_value` 把所有 `NaN` 統一換成 Python 的 `None`，`psycopg` 驅動程式就會把它精準翻譯成標準的 SQL `NULL` 空值！

**C. 建表與每批 1,000 筆交易式 Upsert 寫入（第 151 到 164 行）**
```python
    with engine.begin() as conn:
        conn.execute(text(CREATE_TABLE_SQL))
        upsert_stmt = text(UPSERT_SQL)
        for start_idx in range(0, total_records, BATCH_SIZE):
            batch = records[start_idx : start_idx + BATCH_SIZE]
            conn.execute(upsert_stmt, batch)
```
* 注意這裡用的是 `with engine.begin() as conn:`（比 `db.py` 裡的 `engine.connect()` 更進階）：`begin()` 會自動開啟一個「資料庫交易（Transaction）」。如果寫到第 4,000 筆時突然斷電或資料型態錯誤，PostgreSQL 會自動把前面寫的 3,000 筆全部撤銷歸零，確保資料表永遠維持完整狀態；只有全部 5,946 筆都寫完沒出錯，離開 `with` 區塊的那一瞬間才會正式拍板存檔（Commit）！
* `CREATE TABLE IF NOT EXISTS attractions (...)`：在跟 PostgreSQL 說「如果 `attractions` 貨架還沒蓋，就照這張圖紙蓋一座；如果已經蓋好了，就什麼都別動、不要報錯」。如果漏寫 `IF NOT EXISTS`，第二次執行程式時就會報錯 `DuplicateTable: relation "attractions" already exists`。
* `ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, ...`：在跟 PostgreSQL 說「寫入時如果發現主鍵 `id` 已經存在（發生衝突 `ON CONFLICT`），就改把這筆新送進來的資料（在 PostgreSQL 裡稱作 `EXCLUDED`）覆蓋更新到舊資料的各個欄位上」。注意我們故意**不更新 `created_at`**，並選擇用 `Upsert` 而不是 `TRUNCATE`（整表清空重灌）：這樣以後 Phase 6 我們在 `attractions` 表新增了 `embedding`（AI 向量）欄位後，萬一重新跑一次 `load_to_db.py` 更新景點介紹或票價，原本花好幾分鐘算好的 AI 向量也會安然無恙留在表裡不會被洗掉！
* `BATCH_SIZE = 1000`：把 5,946 筆切成 6 趟卡車（`1000, 1000, 1000, 1000, 1000, 946`）批次送進資料庫，比起一筆一筆送 5,946 次電話，速度從幾十秒縮短到 **0.31 秒**！

#### (5) 這個 Phase 產生的資料長什麼樣子？
以下為我們直接連線進本機 PostgreSQL `tourism` 資料庫，從 `attractions` 資料表實際查出的「太平山國家森林遊樂區」單列真實儲存內容（共 **14 個欄位**）：

```text
id           : 'Attraction_345040000G_000001'
name         : '太平山國家森林遊樂區'
city         : '宜蘭縣'
town         : '大同鄉'
description  : '蹦蹦車、溫泉、高山湖泊、巨木森林與國寶山毛櫸，鋪成了太平山國家森林遊樂區超過百年歷史的綿長...' (共 498 字)
latitude     : 24.5574676798311
longitude    : 121.499499620269
traffic_info : '［開車前往］從台北出發（經宜蘭交流道）：台北→國道5號→宜蘭(交流道)...' (共 913 字)
parking_info : '大型車：100元。小型車：100元。機車：20元。'
fee_info     : NULL  (Python 讀出為 None)
service_time : NULL  (Python 讀出為 None)
tags         : '賞楓, 雲海, 檜木原始林, 溫泉, 台灣山毛櫸, 太平山俱樂部, 翠峰湖, 太平山, 蹦蹦車'
website_url  : 'https://recreation.forest.gov.tw/Forest/RA?typ_id=0100001'
created_at   : 2026-12-12 12:40:02.663963
```
請特別觀察兩個關鍵變化：
1. CSV 裡空白的 `fee_info` 與 `service_time`，進到資料庫後已經變成純正的資料庫空值 `NULL`！
2. 第 14 欄 `created_at` 是 CSV 裡沒有的欄位，由 PostgreSQL 在資料入庫的那一微秒，自動蓋上了時間印章 `2026-12-12 12:40:02.663963`。

#### (6) 這個 Phase 的驗收條件到底在驗什麼？
當 `load_to_db.py` 最後執行 3 句 SQL 驗證查詢並印出結果時：
1. `SELECT COUNT(*) FROM attractions;` 回傳 `5,946`：驗證 CSV 的 5,946 筆資料在寫入過程中**一筆都沒少，也一筆都沒多**，數量百分之百吻合。
2. `SELECT city, COUNT(*) AS cnt FROM attractions GROUP BY city ORDER BY cnt DESC LIMIT 10;` 回傳前 10 名縣市（第 1 名新北市 634 筆、第 2 名臺南市 519 筆、第 3 名新竹縣 499 筆...）：驗證資料庫的分類統計（`GROUP BY`）與排序（`ORDER BY`）在 `city` 欄位上完全正常運作，這其實就是預演了 Phase 5 Power BI「各縣市景點統計圖」背後的運算！
3. `SELECT id, name, city, latitude, longitude FROM attractions LIMIT 3;`：驗證中文字沒有亂碼、經緯度小數點後 13 位精準度沒有被四捨五入截斷。

#### (7) 這個 Phase 最容易讓新手誤會的 3 個地方
1. **誤會一：「用 `SQLAlchemy` 執行完 `INSERT` 指令沒報錯，資料就一定已經存進硬碟了。」**
   * **正確理解**：在 `SQLAlchemy 2.0+` 版本中，如果你用的是 `with engine.connect() as conn:` 而忘記在最後寫 `conn.commit()`，離開 `with` 區塊時它會**自動把你剛寫的資料全部退回取消（Rollback）**，去資料庫查會發現 0 筆！我們在 `load_to_db.py` 用 `with engine.begin() as conn:`，它才會在區塊結束時自動幫你 `commit()` 存檔。
2. **誤會二：「CSV 裡面的空字串跟資料庫的 `NULL` 是一樣的東西。」**
   * **正確理解**：空字串 `''` 代表「這格有填東西，填了一個長度為 0 的文字」；`NULL` 則代表「這格沒有填資料」。在資料庫與 Power BI 裡計算「有幾筆景點沒填票價」時，`COUNT(fee_info)` 會自動略過 `NULL`，但不會略過空字串 `''`，因此把空白轉成 `NULL` 能讓統計更精準。
3. **誤會三：「再跑一次 `python src/load_to_db.py` 會害資料庫裡的景點變成 11,892 筆。」**
   * **正確理解**：因為我們設了 `id TEXT PRIMARY KEY` 搭配 `ON CONFLICT (id) DO UPDATE` 冪等機制，不管你重跑幾次，資料庫裡的總筆數永遠維持精準的 `5,946` 筆。

---

## 三、 11 個核心觀念深度拆解（徹底講透不留死角）

### 1. Virtual Environment（`.venv`）跟電腦原本的 Python 到底有什麼不同？為什麼不能直接裝在電腦上就好？
* **兩者的真實差異**：
  你電腦原本裝在 `C:\Users\s\AppData\Local\Programs\Python\Python311\` 的是「全域（Global）系統 Python」，整台電腦所有沒指定環境的程式都共用它底下的 `Lib\site-packages\` 套件倉庫。而專案底下的 `.venv\` 則是在專案資料夾裡建立了一個**獨立的 `Scripts\python.exe` 與獨立的 `.venv\Lib\site-packages\` 套件倉庫**。
* **直接裝在電腦全域環境會發生的兩大問題**：
  1. **版本打架（相依性衝突）**：假設你去年做的 A 專案必須依賴舊版 `pandas 1.5`（升到新版語法會壞掉），而今天這個旅遊專案安裝了最新的 `pandas 3.1.2`。如果都直接裝在電腦原本的 Python 上，一裝 `3.1.2` 就會把舊的 `1.5` 覆蓋掉，A 專案當場報廢！有了 `.venv`，A 專案的小廚房放 `1.5`，本專案的小廚房放 `3.1.2`，井水不犯河水。
  2. **開不出乾淨採購清單**：如果把所有練習、爬蟲、遊戲套件幾百個全裝在電腦原本的 Python 裡，當你要把這個旅遊專案交給別人或部署上雲端時，你根本分不清楚哪 5 個套件才是這個專案真正需要的；用了 `.venv`，執行 `pip list` 一看乾乾淨淨只有本專案用到的套件。

### 2. [requirements.txt](file:///d:/my_project/ai-travel-advisor-rag/requirements.txt) 裡的每一個套件是做什麼的？沒有它會怎樣？
我們實際安裝的 5 個核心套件（`pip` 安裝時也會自動幫它們帶進 `numpy`、`urllib3`、`certifi` 等底層小零件），各自職責與缺少時的後果如下表：

| 套件名稱（目前安裝版本） | 生活比喻角色 | 真實技術用途 | 缺少它時哪支程式會怎樣報錯 |
| :--- | :--- | :--- | :--- |
| `python-dotenv` (`1.2.4`) | 開啟 `.env` 密碼保險箱的鑰匙工 | 讀取專案根目錄 `.env` 檔案並載入為系統環境變數 | `src/db.py` 與 `src/get_attractions.py` 一啟動立刻報錯 `ModuleNotFoundError: No module named 'dotenv'`，無法讀取金鑰與資料庫密碼。 |
| `requests` (`2.34.2`) | 幫程式上網寄信收包裹的網路郵差 | 發送 HTTP `POST`（取 Token）與 `GET`（抓景點）網路請求並解析 JSON 回應 | `src/get_attractions.py` 報錯 `ModuleNotFoundError: No module named 'requests'`，完全無法連線至 TDX API。 |
| `pandas` (`3.1.2`) | 超高速自動化 Excel 表格整理機器人 | 將展平後的資料轉為 `DataFrame` 進行去重、範圍篩選、統計與讀寫 CSV | `src/clean_attractions.py` 與 `src/load_to_db.py` 報錯 `ModuleNotFoundError: No module named 'pandas'`，無法清洗或讀取 CSV。 |
| `sqlalchemy` (`2.1.10`) | Python 與資料庫之間的總機調度主管 | 管理資料庫連線池（Engine）、安全交易區塊（Transaction）與參數化 SQL 執行 | `src/db.py` 與 `src/load_to_db.py` 報錯 `ModuleNotFoundError: No module named 'sqlalchemy'`，無法建立資料庫引擎。 |
| `psycopg[binary]` (`3.3.10`) | 總機主管手裡真正接通 PostgreSQL 的話筒線（`[binary]` 代表連 C 語言通訊零件都預先編譯打包好，Windows 免另外裝編譯器） | PostgreSQL 專用底層通訊驅動程式，負責將 SQLAlchemy 的指令透過 TCP 5432 埠傳給 PostgreSQL | `SQLAlchemy` 準備建立 `postgresql+psycopg://` 引擎時直接報錯 `ModuleNotFoundError: No module named 'psycopg'`，電話撥不出去。 |

### 3. Docker 跟 `docker-compose.yml` 到底在幫我們做什麼？PostgreSQL 為什麼要用 Docker 裝，而不是直接裝在電腦上？
* **Docker 與 `docker-compose.yml` 的分工**：
  * `Docker` 把一整套「Linux 作業系統精簡層 + PostgreSQL 16 資料庫軟體 + 已經編譯安裝好的 `pgvector` 外掛」全部封裝在一個叫做 `pgvector/pgvector:pg16` 的標準貨櫃屋裡。
  * `docker-compose.yml` 則是一張寫著「用哪個映像檔、開幾號連接埠、預設密碼設多少、資料存哪裡」的文字設定檔，讓開發者只要打一行 `docker compose up -d` 就能照圖施工啟動貨櫃屋。（再次提醒：因為你電腦裡已經有一座正在跑的 `localhost_postgresSql` 貨櫃屋，所以本專案直接共用那座貨櫃屋，專案目錄內沒有 `docker-compose.yml`）。
* **用 Docker 裝 PostgreSQL 比直接裝在 Windows 電腦上的 3 大關鍵優勢**：
  1. **免除 Windows 編譯 `pgvector` 的惡夢**：如果你直接在 Windows 安裝官方版 PostgreSQL，它**沒有內建 `pgvector`**！你必須在 Windows 上安裝龐大的 Visual Studio C++ 編譯器，自己下載 `pgvector` 原始碼手動編譯 `.dll` 檔放進系統資料夾，光環境設定就常讓新手卡關好幾天；而用 Docker 抓 `pgvector/pgvector:pg16` 映像檔，原廠已經在 Linux 貨櫃裡裝好配到好，開機 1 秒直接能用！
  2. **不污染個人電腦系統**：直接裝在 Windows 上會在背景註冊開機常駐服務、寫入系統登錄檔，移除時常留殘骸；Docker 容器不想要時只要關掉容器，Windows 系統乾乾淨淨。
  3. **環境百分之百可複製**：不管你的電腦是 Windows 還是 Mac，只要用同一個 Docker 映像檔，跑起來的 PostgreSQL 與 `pgvector` 版本都一模一樣。

### 4. PostgreSQL、資料庫、資料表、欄位、列，這 5 個東西的關係是什麼？
* **生活比喻（由大到小 5 層結構）**：
  1. **PostgreSQL**：整棟「智慧倉儲物流大樓與管理系統」（在你電腦的 `5432` 號窗口營運）。
  2. **資料庫（Database）**：大樓裡租給不同專題的「獨立上鎖大倉庫房間」。目前這棟大樓裡有你以前建的 `bike_ai_knowledge_assistant` 房間，也有我們在 Phase 1 新開的 `tourism` 觀光專案房間，兩間房裡的東西完全隔離。
  3. **資料表（Table）**：走進 `tourism` 房間後，裡面擺的一座「大型分類鐵貨架」，目前我們蓋好了第一座貨架叫做 `attractions`（未來 Phase 10 還會在同一個房間擺第二座貨架叫做 `query_logs`）。
  4. **欄位（Column）**：貨架從左到右貼上的「14 個直排分類格子標題」（`id`、`name`、`city` ... 到 `created_at`），規定每一格只能放什麼型態的東西。
  5. **列（Row）**：貨架上由上往下數的「每一橫排實際貨物」，每一橫排就是「1 個景點的全部 14 項資料」；目前 `attractions` 貨架上整整齊齊擺了 `5,946` 橫列。
* **真實技術定義**：
  `PostgreSQL` 是資料庫伺服器軟體程序（Server Instance）；一個伺服器程序可管理多個邏輯隔離的 `Database`；每個 `Database` 內包含多張二維結構的 `Table`；`Table` 的垂直維度為定義屬性與資料型別的 `Column`（目前 14 欄），水平維度為代表單一實體紀錄的 `Row`（目前 5,946 列）。

### 5. `pgvector` 在 Phase 0 到 Phase 4 到底有沒有真的被用到？誠實狀態說明
**誠實回答：在 Phase 0 到 Phase 4 裡，`pgvector` 完完全全還沒有開始存資料或做任何運算，它目前處於「已經在 `tourism` 資料庫裡裝好通電、並驗證過版本為 `0.8.5`，但還沒有任何資料表用到它」的待命狀態。**
* 證據就在我們剛檢查的 `attractions` 資料表結構裡：目前 `attractions` 的 14 個欄位型態只有 `TEXT`（文字）、`DOUBLE PRECISION`（雙倍精準浮點數）與 `TIMESTAMP`（時間戳記），**還沒有任何一個欄位的型態是 `vector`**。
* 我們之所以在 Phase 1 就先執行 `CREATE EXTENSION IF NOT EXISTS vector;`，是為了「提前排雷（Fail Fast）」：先確定你的 Docker 容器支援 `pgvector`，免得做完 ETL 跟 Power BI 後，到 Phase 6 要存 AI 語意向量時才發現資料庫不支援而全部重來。真正用到 `pgvector` 是在 Phase 6（新增 `embedding vector(...)` 欄位存入向量）與 Phase 7（用向量距離找出最相似的 Top K 景點）。

### 6. TDX API 到底是什麼？API Key 是鑰匙還是身分證？我們怎麼跟 TDX 要資料，TDX 又怎麼把資料給我們？
* **TDX API 的本質**：交通部把全台灣的公車、台鐵、高鐵、自行車與觀光署景點資料集中整理在雲端主機，並開放標準網址讓核准的程式透過網路自動索取資料。
* **API Key（`TDX_CLIENT_ID` + `TDX_CLIENT_SECRET`）是身分證加印章，用來換取「限時門禁卡（Access Token）」**：
  * `TDX_CLIENT_ID` 像是你的「會員身分證字號」（讓 TDX 知道你是哪位註冊會員，方便計算你的每日額度與每分鐘限速）。
  * `TDX_CLIENT_SECRET` 則是只有你和 TDX 知道的「私密印章密碼」（證明你真的是本人，不是別人冒充你的帳號）。
  * 真正拿去開景點資料大門的「鑰匙」是用這組身分證加印章換回來的 **`Access Token`**！
* **[src/get_attractions.py](file:///d:/my_project/ai-travel-advisor-rag/src/get_attractions.py) 跟 TDX 互動的完整 6 步驟**：
  1. **讀保險箱**：從本機 `.env` 讀出 `TDX_CLIENT_ID` 與 `TDX_CLIENT_SECRET`。
  2. **去櫃檯換門禁卡**：發送 `HTTPS POST` 到認證網址 `.../openid-connect/token`，TDX 驗證通過後回傳效期 24 小時的 `access_token`。
  3. **遞出第 1 張點餐單**：在信封貼上 `Bearer <access_token>`，發送 `HTTPS GET` 到景點網址 `.../Tourism/Attraction?$top=500&$skip=0`。
  4. **收包裹並拆出清單**：TDX 回傳壓縮過的 JSON 包裹 `{"value": [500 筆景點物件]}`，程式把這 500 筆收進 `all_records` 籃子，並用 `seen_ids` 登記身分證防止重複。
  5. **遵守速限翻下一頁**：每次翻頁間隔休息 `1.5` 秒；每滿 5 次請求收到 TDX 的 `HTTP 429` 限速紅燈時，自動讀取 `Retry-After` 秒數休息約 51~52 秒，再繼續往後翻（`$skip=500`, `1000`, ... `5500`），直到 `$skip=5946` 收到 `0` 筆空清單為止。
  6. **打包進貨入庫**：把籃子裡全部 `5,946` 筆景點寫入本機硬碟 `data/raw/attractions.json`。

### 7. [attractions.json](file:///d:/my_project/ai-travel-advisor-rag/data/raw/attractions.json) 跟 [clean_attractions.csv](file:///d:/my_project/ai-travel-advisor-rag/data/processed/clean_attractions.csv) 有什麼不同？為什麼不能直接把 JSON 丟進資料庫就好？

| 比較維度 | `data/raw/attractions.json`（原始檔） | `data/processed/clean_attractions.csv`（清洗檔） |
| :--- | :--- | :--- |
| 結構形狀 | **立體多層巢狀樹狀結構**（盒子裡有盒子與陣列） | **平面二維表格結構**（像 Excel 一樣只有橫列與直欄） |
| 欄位數量與檔案大小 | 每筆 `32` 個欄位，共 `13.92 MB` | 精選展平為 `13` 個欄位，共 `4.64 MB`（體積減少 67%） |
| 縣市與標籤長相 | 縣市藏在 `PostalAddress.City`；標籤是陣列 `["賞楓", "雲海"]` | 縣市直接在頂層 `city` 欄；標籤已串成字串 `"賞楓, 雲海"` |
| 文字與座標品質 | 含連續多餘空白、未經範圍檢驗 | 已壓縮多餘空白與清除控制碼、已通過台灣經緯度框檢驗 |

* **不能直接把原始 JSON 原封不動丟進資料庫表格的 3 個原因**：
  1. **Power BI 與標準 SQL 統計需要平面欄位**：關聯式資料表與 Power BI 圖表需要明確獨立的 `city`、`town`、`latitude`、`longitude` 直欄才能一鍵拉出「縣市長條圖」與「台灣地圖」；如果把整包 JSON 原封不動塞進資料庫一格裡，Power BI 還得寫複雜的拆解步驟才能畫圖。
  2. **冗餘欄位浪費空間與干擾 AI**：原始 JSON 裡有 67% 的容量是幾萬張照片的網址清單（`Images`）、臉書網址（`SocialMediaURLs`）與空白欄位（`Geometry`、`Facilities`）。這些網址塞進後面 RAG 的文字裡不但浪費運算資源，還會干擾 AI 閱讀重點。
  3. **多層來源需要先整合為單一欄位**：有些景點的縣市寫在 `PostalAddress.City`，有些無門牌景點則會寫在 `LocatedCities[0].City`。先在 Python 清洗階段把這兩條路統一整合成單一的 `city` 欄位，後面資料庫查詢與 Power BI 就永遠只要查 `city` 一欄即可！

### 8. 資料清洗到底洗掉了什麼？重複、缺失、格式不統一怎麼決定「刪掉、補上、修改」？不洗直接入庫會出什麼具體問題？
在 [src/clean_attractions.py](file:///d:/my_project/ai-travel-advisor-rag/src/clean_attractions.py) 中，我們針對每一種髒資料設計了明確的處置決策（刪掉、補上回退值、或修改清空）：

1. **無效空殼資料與重複景點 -> 決策：「整筆刪掉」**
   * **實際長相舉例**：假設某筆資料 `AttractionID` 是 `""` 或 `AttractionName` 是 `""`（連名字都沒有的幽靈景點）；或是分頁更新時同一筆 `Attraction_345040000G_000001` 出現了兩次。
   * **為什麼刪掉**：沒有編號就無法當資料庫主鍵，沒有名字就無法推薦給客人；重複出現會導致統計數字灌水。
   * **不清洗直接入庫的後果**：空白 `id` 或重複 `id` 在寫入 PostgreSQL `PRIMARY KEY` 時會直接觸發主鍵違規錯誤（`UniqueViolation` / `NotNullViolation`），導致整批入庫交易失敗中斷！
2. **縣市與鄉鎮位置藏在不同盒子（缺失回退） -> 決策：「自動去備用欄位補上」**
   * **實際長相舉例**：一般建築景點有門牌，縣市在 `PostalAddress: {"City": "宜蘭縣"}`；但跨區自然步道沒有門牌（`PostalAddress: null`），縣市改記在 `LocatedCities: [{"City": "新竹縣", "Town": "五峰鄉"}]`。
   * **為什麼補上**：如果只死板板看 `PostalAddress`，自然步道的 `city` 就會變成空白。程式設計「先找 `PostalAddress`，空了就自動去 `LocatedCities[0]` 補上」，救回無門牌景點的行政區。
   * **不處理直接入庫的後果**：在 Power BI 統計各縣市景點數時，許多森林步道會掉進「（空白）縣市」，且客人在 AI 介面篩選「新竹縣景點」時會搜不到這些步道。
3. **座標異常（超出台灣範圍或填成 `0`） -> 決策：「只修改清空座標為 `NaN`（入庫變 `NULL`），但保留整筆景點」**
   * **實際長相舉例**：政府開放資料常見承辦人尚未測量座標時先填 `PositionLat: 0, PositionLon: 0`，或把經度緯度填反變成 `PositionLat: 121.5, PositionLon: 25.0`（緯度不可能有 121 度！）。
   * **為什麼只改座標不刪景點**：該景點的名稱、縣市與文字介紹依然是真實有用的旅遊知識。
   * **不清洗直接入庫的後果**：Power BI 地圖視覺效果只要看到有一筆座標在 `(0, 0)`（位於非洲西岸幾內亞灣海面上），為了把全台灣的點跟非洲外海那個點同時塞進畫面，**Power BI 地圖會自動縮小成「半個地球世界地圖」**，台灣本島在畫面上縮成芝麻大的一小坨，地圖徹底失去觀賞價值！
4. **文字格式不統一（連續空白、斷行、控制字元、陣列標籤） -> 決策：「修改標準化」**
   * **實際長相舉例**：真實第 1 筆太平山的 `Description` 原文裡，每個段落中間都有連續兩個空白 `"綿長軌跡。  太平山舊稱"`（共 502 字）；第 7 筆武陵的 `Description` 裡有大量段落空白與清單符號；`Tags` 則是陣列 `["賞楓", "雲海"]`。經過 `clean_text` 與 `flatten_tags` 修改後，太平山介紹被整理為乾淨單一空白間隔的 498 字，`Tags` 變成字串 `"賞楓, 雲海, ..."`。
   * **不清洗直接入庫的後果**：若文字夾帶 `\x00` 空字元，PostgreSQL 會直接報錯拒絕寫入；若 `Tags` 沒轉成字串，寫入 `TEXT` 欄位會變成帶中括號與單引號的醜字串 `"['賞楓', '雲海']"`，害 Power BI 標籤分析切出帶引號的髒字。

### 9. 資料入庫時，`pandas` 跟 `SQLAlchemy` 各自在做什麼？完整拆解「CSV 檔 -> `attractions` 資料表」5 步接力賽
把這場接力賽想像成「把紙本名冊搬進銀行地下金庫」：
* **`pandas` 是「讀檔拆箱員」**：只負責在 Python 記憶體裡把硬碟上的 CSV 文字檔讀進來、檢查 13 個欄位有沒有齊全，並拆成一筆一筆的 Python 字典包裹。**`pandas` 在本專案的 `load_to_db.py` 裡完全沒有跟資料庫講半句話！**
* **`SQLAlchemy` 是「金庫押運總指揮」**：負責打開通往 PostgreSQL 的加密交易通道、把 Python 字典包裹填入 SQL `Upsert` 句子的空格裡，再交給底層司機 `psycopg` 送進金庫。

**一步一步看這條路線發生的事**：
1. **第 1 棒（硬碟 `clean_attractions.csv` -> `pandas`）**：`pd.read_csv(csv_path, encoding="utf-8-sig")` 打開硬碟上的 4.64 MB CSV 檔，辨識出開頭的 `utf-8-sig` 中文編碼，把 5,946 行文字解析成記憶體裡的 `DataFrame` 表格，並自動把 `latitude` 與 `longitude` 轉成浮點數、空白格標為 `NaN`。
2. **第 2 棒（`pandas` -> 乾淨的 Python 字典清單）**：`df.to_dict(orient="records")` 把表格拆成 5,946 個 Python 字典，接著 `sanitize_value()` 逐格巡邏，把所有的 `NaN` 換成 Python 的 `None`。
3. **第 3 棒（Python 字典清單 -> `SQLAlchemy`）**：`load_to_db.py` 呼叫 `get_engine()` 取得引擎，開啟 `with engine.begin() as conn:` 交易區塊，先送出 `CREATE TABLE IF NOT EXISTS attractions ...` 確認資料表存在；接著把 5,946 個字典每 `1,000` 個包成一車（`batch`），交給 `conn.execute(text(UPSERT_SQL), batch)`。`SQLAlchemy` 會把字典裡的 `'id'`、`'name'` 安全綁定到 SQL 語句裡的 `:id`、`:name` 參數位置（防止任何惡意符號破壞 SQL 語法，這稱為參數化查詢）。
4. **第 4 棒（`SQLAlchemy` + `psycopg` -> `PostgreSQL` 伺服器）**：底層驅動程式 `psycopg` 將綁定好的批次指令透過本機 TCP `5432` 連接埠傳進 Docker 容器內的 PostgreSQL 伺服器，並將 Python 的 `None` 轉譯為 SQL `NULL`。
5. **第 5 棒（`PostgreSQL` -> `attractions` 資料表永久落盤）**：PostgreSQL 檢查每一筆的主鍵 `id` 與欄位型態，寫入 `attractions` 資料表並自動補上第 14 欄 `created_at` 當下時間；等 6 批（共 5,946 筆）全部成功後，`engine.begin()` 送出 `COMMIT` 指令，資料正式鎖進硬碟！

### 10. `attractions` 資料表是怎麼被建立出來的？14 個欄位的型態、限制與放錯後果全解析
`attractions` 資料表是由 `src/load_to_db.py` 第 153 行執行 `CREATE TABLE IF NOT EXISTS attractions (...)` 建立出來的（建表語法同時完整記錄在 [sql/schema.sql](file:///d:/my_project/ai-travel-advisor-rag/sql/schema.sql)）。下表根據我們剛才實際從 PostgreSQL 系統表 `information_schema.columns` 查出的真實結構，逐一說明全部 **14 個欄位**：

| 順序 | 欄位名稱 | PostgreSQL 資料型態與限制 | 型態白話意思 | 可以放什麼 | 不可以放什麼 / 放錯會怎樣 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `id` | `TEXT PRIMARY KEY`（隱含 `NOT NULL` + `UNIQUE`） | 不限長度的文字，且為整張表的唯一身分證主鍵 | 唯一字串，如 `'Attraction_345040000G_000001'` | **不准放 `NULL` 空值**（報錯 `NotNullViolation`）；若未用 Upsert 而直接塞入重複 `id` 會報錯 `UniqueViolation`。 |
| 2 | `name` | `TEXT NOT NULL` | 不限長度的必填文字 | 景點名稱字串，如 `'太平山國家森林遊樂區'` | **不准放 `NULL` 空值**；若傳入 `None` 會立刻報錯 `null value in column "name" violates not-null constraint`。 |
| 3 | `city` | `TEXT`（允許 `NULL`） | 不限長度的文字 | 縣市名稱字串（如 `'宜蘭縣'`）或 `NULL` | 不可放含 `\x00` 空位元組的壞二進位資料（PostgreSQL 文字欄碰到 `\x00` 會報錯 `CharacterNotInRepertoire`）。 |
| 4 | `town` | `TEXT`（允許 `NULL`） | 不限長度的文字 | 鄉鎮市區字串（如 `'大同鄉'`）或 `NULL` | 同上，若傳入非文字且無法轉字串的複雜物件會由驅動程式報型別錯誤。 |
| 5 | `description` | `TEXT`（允許 `NULL`） | 不限長度的文字（幾十萬字都裝得下） | 景點長篇介紹文字或 `NULL` | 同上（PostgreSQL 的 `TEXT` 沒有字數上限，不用擔心介紹太長被截斷）。 |
| 6 | `latitude` | `DOUBLE PRECISION`（允許 `NULL`） | 64 位元雙倍精準度小數（可精準到小數點後約 15~17 位有效數字） | 緯度小數（如 `24.5574676798311`）或 `NULL` | **不准放中英文字串**！如果塞入 `'宜蘭'` 或 `'未知'`，PostgreSQL 會立刻報錯 `InvalidTextRepresentation: invalid input syntax for type double precision` 並拒絕寫入！ |
| 7 | `longitude` | `DOUBLE PRECISION`（允許 `NULL`） | 64 位元雙倍精準度小數 | 經度小數（如 `121.499499620269`）或 `NULL` | **不准放中英文字串**！塞入文字同樣會觸發 `invalid input syntax for type double precision` 錯誤。 |
| 8 | `traffic_info` | `TEXT`（允許 `NULL`） | 不限長度的文字 | 開車與大眾運輸路線說明文字或 `NULL` | 不可含 `\x00` 空字元。 |
| 9 | `parking_info` | `TEXT`（允許 `NULL`） | 不限長度的文字 | 停車場與收費文字或 `NULL` | 不可含 `\x00` 空字元。 |
| 10 | `fee_info` | `TEXT`（允許 `NULL`） | 不限長度的文字 | 門票收費說明文字或 `NULL` | 不可含 `\x00` 空字元。 |
| 11 | `service_time` | `TEXT`（允許 `NULL`） | 不限長度的文字 | 開放時間文字或 `NULL` | 不可含 `\x00` 空字元。 |
| 12 | `tags` | `TEXT`（允許 `NULL`） | 不限長度的文字 | 逗號分隔的主題標籤字串或 `NULL` | 不可直接塞入未展平的 Python `dict` 物件（驅動程式會報 `ProgrammingError: cannot adapt type`）。 |
| 13 | `website_url` | `TEXT`（允許 `NULL`） | 不限長度的文字 | 官方網站網址字串或 `NULL` | 不可含 `\x00` 空字元。 |
| 14 | `created_at` | `TIMESTAMP DEFAULT CURRENT_TIMESTAMP` | 日期加時間戳記；若寫入時沒指定，自動填入當下系統時間 | 合法日期時間（如 `'2026-12-12 12:40:02'`）或省略讓系統自動填 | **不准放非日期格式的亂字串**（如 `'昨天'`），否則會報錯 `invalid input syntax for type timestamp`。 |

### 11. `latitude`（緯度）跟 `longitude`（經度）在後面 Power BI 畫地圖時扮演的關鍵角色
**核心觀念：`latitude` 與 `longitude` 代表地球球體表面上的精確幾何座標，與人類郵差看的「門牌地址」完全是兩套系統！**
* **生活比喻**：
  想像地球是一顆畫滿橫線與直線的巨大籃球（就像教室裡的地球儀，或是數學課的方格座標紙）：
  * **`latitude`（緯度）** 是「南北向的橫線刻度」：赤道是 `0°`，越往北極數字越大（台灣在赤道北邊，大約落在北緯 `22°` 的屏東墾丁到北緯 `25.3°` 的新北富貴角、馬祖約 `26.3°`）。
  * **`longitude`（經度）** 是「東西向的直線刻度」：通過英國倫敦格林威治的那條線是 `0°`，越往東邊亞洲數字越大（台灣本島與澎湖金門大約落在東經 `118.2°` 到 `122.0°`）。
  只要給電腦 `(緯度 24.557467, 經度 121.499499)` 這組數字，電腦不用查任何地圖字典，在 0.001 秒內就能算出這顆點在地球球面上的唯一精準位置（誤差不到 1 公尺）！
* **為什麼 Power BI 畫地圖不能只靠「地址」或「縣市名稱」**：
  1. **山林與海邊景點根本沒有門牌地址**：台灣有大量瀑布、登山步道、觀景台、海岸濕地（甚至同一條「太平巷」綿延整座山頭幾十公里），只給文字地址，地圖軟體要嘛找不到在哪裡，要嘛把點亂釘在鄉公所門口。
  2. **消弭同名地名誤判**：只給文字地名（例如「大同鄉」、「中山路」、「東山」），全球地圖引擎有時會誤判到其他國家或台灣其他縣市的同名鄉鎮；而給定 `DOUBLE PRECISION` 雙倍精準度的 `latitude` 與 `longitude`，5,946 個景點在 Power BI 地圖上每一顆點都會精準釘在它真正的山頭、湖畔與海岸線上，一顆都不會偏！

---

## 四、 我不確定的地方（誠實揭露清單）

依照規則，以下列出專案環境中並非由我們在 Phase 0 到 Phase 4 親手建立、因此無法從現有專案程式碼中百分之百確認其歷史細節的 2 個地方：

1. **既有 Docker 容器 `localhost_postgresSql` 當初建立時的硬碟掛載路徑（Volume）設定**：
   * 我們透過 `docker ps` 確認這座容器是在 4 個月前建立並穩定運行至今，為了遵守「絕不動到既有容器與其他資料庫」的安全原則，我們沒有對該容器做任何修改。若你未來想備份整個 Docker 資料庫底層檔案，可透過 `docker inspect localhost_postgresSql` 查看它當初設定的 `Mounts` 硬碟路徑。
2. **專案根目錄下的 `.agent/` 空資料夾**：
   * 實際掃描全專案目錄時，根目錄存在一個名為 `.agent` 的空資料夾（裡面有 0 個檔案）。這是開發工具環境自動產生的工作區標記目錄，並非我們在 Phase 0 到 Phase 4 建立的業務資料夾，留著完全不影響任何 Python 程式或資料庫運作。

---

## 五、 最後的自我檢查與 Phase 5 Power BI 就緒評估

### 1. 解說完整性自我檢查表

| 自我檢查項目 | 檢查結果 | 具體核對紀錄 |
| :--- | :--- | :--- |
| Phase 0 到 Phase 4 所有真實檔案是否皆已涵蓋？ | 全數涵蓋（零遺漏） | 已完整講解根目錄（`.git/`、`.venv/`、`.agent/`、[.gitignore](file:///d:/my_project/ai-travel-advisor-rag/.gitignore)、[.env.example](file:///d:/my_project/ai-travel-advisor-rag/.env.example)、`.env`、[requirements.txt](file:///d:/my_project/ai-travel-advisor-rag/requirements.txt)、[main.py](file:///d:/my_project/ai-travel-advisor-rag/main.py)）、`data/`（[raw/.gitkeep](file:///d:/my_project/ai-travel-advisor-rag/data/raw/.gitkeep)、[attractions.json](file:///d:/my_project/ai-travel-advisor-rag/data/raw/attractions.json)、[processed/.gitkeep](file:///d:/my_project/ai-travel-advisor-rag/data/processed/.gitkeep)、[clean_attractions.csv](file:///d:/my_project/ai-travel-advisor-rag/data/processed/clean_attractions.csv)）、`src/`（[db.py](file:///d:/my_project/ai-travel-advisor-rag/src/db.py)、[get_attractions.py](file:///d:/my_project/ai-travel-advisor-rag/src/get_attractions.py)、[clean_attractions.py](file:///d:/my_project/ai-travel-advisor-rag/src/clean_attractions.py)、[load_to_db.py](file:///d:/my_project/ai-travel-advisor-rag/src/load_to_db.py)）、`sql/`（[schema.sql](file:///d:/my_project/ai-travel-advisor-rag/sql/schema.sql)），以及既有保留的 `note/`（3 份檔案）與 `test_connect_TDX/`（2 份檔案），並明確指出 `docker-compose.yml` 未建立的原因。 |
| 所有專有名詞第一次出現時是否皆以「生活比喻 + 真實意思」解釋？ | 全數完成 | 涵蓋 `AI`、`LLM`、`RAG`、`Power BI`、`Streamlit`、`ETL`、`Python`、`Virtual Environment`、`Git`、`GitHub`、`環境變數 / .env`、`終端機`、`pip / 套件`、`Docker / Image / Container / docker-compose.yml`、`連接埠`、`PostgreSQL / 資料庫 / 資料表 / 欄位 / 列`、`SQL`、`pgvector / 向量`、`SQLAlchemy / psycopg`、`autocommit`、`API / TDX API`、`API Key / OAuth2 / Access Token`、`HTTPS / Header / 狀態碼`、`OData / Swagger`、`JSON / 巢狀結構`、`資料清洗 / 展平`、`CSV / UTF-8-SIG`、`pandas / DataFrame / numpy`、`NaN`、`正規表達式`、`DDL`、`主鍵`、`NULL`、`冪等 / Upsert`、`交易`、`latitude / longitude`。 |
| 是否有小學生聽不懂的生硬句子？ | 已完成重寫檢查 | 在檢查草稿時，原本描述 `URL.create` 寫成「避免特殊字元破壞 URI 語法解析」，小學生不易讀懂，已重寫為「萬一你的密碼裡剛好有 `@` 或 `:` 符號，自己拼字串會害電腦認錯網址結構，而 `URL.create` 會自動幫特殊符號做安全編碼」；全文無任何「後續再說明」或「請自行查文件」等留尾巴句型。 |

---

### 2. 現在的專案能不能直接用來做 Phase 5 的 Power BI？
**結論：百分之百可以直接開始做 Phase 5 的 Power BI Dashboard V1！**

#### A. Power BI 連線設定與使用的資料表
打開 `Power BI Desktop` -> 點選「取得資料（Get Data）」-> 選擇「PostgreSQL 資料庫」：
* **伺服器（Server）**：輸入 `localhost:5432`（或伺服器填 `localhost`，進階選項連接埠填 `5432`）
* **資料庫（Database）**：輸入 `tourism`
* **帳號與密碼**：選擇「資料庫（Database）」驗證方式，輸入你在 `.env` 設定的 `DB_USER`（`postgres`）與 `DB_PASSWORD`
* **勾選匯入的資料表**：勾選 `public` 底下的 **`attractions` 資料表**（共 5,946 筆）。

#### B. Phase 5 三大頁面各自對應使用的欄位清單

| Power BI V1 規劃頁面 | 直接拉取的 `attractions` 欄位 | 設定提醒 |
| :--- | :--- | :--- |
| **頁面一：全台景點分布地圖** | 緯度放 `latitude`、經度放 `longitude`、圖例（顏色區分）放 `city`、滑鼠移上去的提示資訊（Tooltips）放 `name` 與 `town` | 請在 Power BI 把 `latitude` 的資料類別標記為「緯度（Latitude）」、`longitude` 標記為「經度（Longitude）」，並確認兩欄在圖表上選「不摘要（Don't summarize）」，才不會被加總成一顆點！ |
| **頁面二：各縣市與鄉鎮景點統計** | X 軸或 Y 軸放 `city`（可往下鑽取至 `town`），數值放 `id` 的「計數（Count）」 | 可搭配篩選器（Slicer）讓使用者點選特定縣市（如新北市 634 筆、臺南市 519 筆）連動地圖縮放。 |
| **頁面三：景點主題種類分析** | 結合 `name`、`description`（與輔助用的 `tags`）建立主題分類欄位，數值放 `id` 的「計數（Count）」 | 請看下方唯一需要注意的補充事項！ |

#### C. 做「頁面三：景點種類分析」時目前還缺的一小塊拼圖與具體解法
這是檢視真實資料後發現的關鍵實務細節，提前告訴你讓你做 Power BI 時不會踩坑：
* **現況缺口**：在 Phase 3 統計報告中我們發現，TDX 原始資料的 `tags` 欄位在 5,946 筆景點裡**有 5,904 筆是空值（只有 42 筆森林遊樂區有填標籤）**，而且我們在 Phase 3 為了精簡欄位，沒有把原始 JSON 裡的數字分類代碼 `AttractionClasses`（如 `[16]`）轉成中文類別名稱帶進資料表。因此，如果你在 Power BI 頁面三直接拉 `tags` 欄位畫圖，會有 99.3% 的景點顯示為「空白」！
* **立即可用的兩種具體解法（二選一即可）**：
  1. **直接在 Power BI 裡面加一個「新增條件資料行（Conditional Column / DAX 計算欄）」**（零程式改動，5 分鐘完成）：在 Power BI 的 Power Query 裡設定關鍵字規則檢查 `name` 與 `description`，例如包含「步道 / 登山 / 森林 / 山」歸類為「山林步道」、包含「海 / 漁港 / 沙灘 / 濕地 / 島」歸類為「海岸海景」、包含「宮 / 廟 / 寺 / 古蹟 / 老街 / 博物館」歸類為「人文古蹟」、包含「公園 / 親子 / 農場 / 觀光工廠」歸類為「親子休閒」，每一筆景點都能立刻分出漂亮的主題類別！
  2. **或者在進入 Phase 5 前，在 Python 清洗階段多加一個 `category`（主題分類）欄位重新執行 `load_to_db.py` 更新入庫**：讓 Python 幫 5,946 筆景點自動貼好主題分類標籤存進資料庫，Power BI 連進來就能直接拉 `category` 欄位畫圓餅圖與長條圖。
