# AI 旅遊顧問與觀光分析平台（ai-travel-advisor-rag）

整合交通部觀光署 TDX 開放資料、Python 資料工程（ETL）、PostgreSQL 16 + `pgvector` 語意檢索、Google Gemini 檢索增強生成（RAG）、Streamlit 互動式前端與 Power BI 商業智慧分析的全端資料與 AI 應用專案。

使用者可透過自然語言輸入旅遊需求（例如：「想找海景放鬆的地方，不開車怎麼去？」或「看夕陽吹海風、不用開車」），由 `pgvector` 從全台灣 22 縣市共 5,946 筆真實景點中檢索語意最相近的候選清單，交由 Gemini 模型在嚴格防幻覺約束下產出包含推薦理由、交通規劃、門票預算與順遊路線的顧問建議，同時將前端互動查詢行為即時寫入資料庫供 Power BI 進行營運遙測與熱門趨勢分析。

---

## 一、 核心亮點

1. **端到端資料工程管線（ETL）**：實作 TDX OAuth2 認證、HTTP `429` `Retry-After` 限流自動退避分頁下載、32 項巢狀欄位清洗展平、台灣經緯度邊界檢核，以及 `ON CONFLICT (id) DO UPDATE` 批次冪等寫入。
2. **本機多語系向量檢索（Semantic Search）**：使用 `paraphrase-multilingual-MiniLM-L12-v2` 產生 384 維 L2 正規化向量並建立 PostgreSQL HNSW 餘弦相似度索引，結合 `hnsw.iterative_scan = 'strict_order'` 解決縣市條件篩選下的後過濾截斷問題，單次檢索耗時約 18 至 65 毫秒。
3. **防幻覺 RAG 旅遊顧問與優雅降級**：將空值欄位明確標示為「資料未提供」再注入 Prompt，約束 Gemini 模型禁止捏造票價與公車班次；支援終端機 API Key 遮罩請求／回傳／Token 用量日誌，並於外部 API 異常時明確呈現錯誤細節且優雅降級保留地圖與檢索清單。
4. **雙欄互動地圖與雙向詳情彈窗**：前端採用深色科幻 HUD 儀表板設計，左欄配置 `620px` 直向三層 PyDeck 互動地圖（柔光環、高對比核心圓點、SDF 深色描邊 `#排名` 文字層與雙軸動態縮放），右欄配置「向量檢索參考來源」精簡索引卡；點擊地圖圓點或右側卡片皆可開啟共用詳情彈窗，並提供 Google Maps 路線導航與 `.md` 行程單一鍵下載。
5. **雙主題 Power BI 商業與行為分析（V1 + V2）**：於 PostgreSQL 建立 `vw_attractions_bi`（全台觀光資源主題結構）與 `vw_query_logs_bi`（AI 查詢行為、熱門主題與回應延遲遙測）雙檢視表，單一 `.pbix` 報表整合 4 大分析分頁與 20 個視覺化圖表元件。
6. **雲端與空白資料庫一鍵建置同步（Admin Sync）**：支援本地 Docker 與雲端 Neon Serverless PostgreSQL（自動啟用 `sslmode=require`、`channel_binding` 與 PgBouncer `-pooler` 相容設定，並同時支援 `.env` 與 `st.secrets`）；面對全新空白資料庫首頁可優雅降級顯示，並於側邊欄提供密碼保護的一鍵同步按鈕，自動盤點與建立全部資料表、檢視表、索引及同步 TDX 與 384 維向量。
7. **自動化單元測試覆蓋**：內建 8 組 `unittest` 測試模組（共 42 項測試案例），涵蓋管理員同步與空白庫降級、檢視表分類邏輯、向量維度與正規化、語意搜尋縣市正規化、RAG Prompt 與例外處理、行程單匯出格式、查詢日誌隔離回滾測試，以及 Streamlit `AppTest` 無頭整合測試。

---

## 二、 系統架構圖

以下架構圖呈現「離線資料與向量建置」、「線上語意檢索與 RAG 問答」及「Power BI 雙維度分析」三條核心資料流：

```mermaid
flowchart TD
    subgraph Offline["1. 離線資料工程與向量建置 (ETL + Embedding)"]
        TDX["TDX 觀光景點 OData V2 API"] -->|"OAuth2 + 429 Retry-After 分頁下載"| RawJSON["data/raw/attractions.json (5,946 筆)"]
        RawJSON -->|"clean_attractions.py 清洗展平與座標檢核"| CleanCSV["data/processed/clean_attractions.csv (13 欄位)"]
        CleanCSV -->|"load_to_db.py 批次冪等 Upsert"| PGAttr["PostgreSQL: public.attractions"]
        PGAttr -->|"embed_attractions.py 384 維編碼與 HNSW 索引"| PGVec["attractions.embedding vector(384)"]
    end

    subgraph Online["2. 線上語意檢索與 RAG 旅遊顧問 (Streamlit + Gemini)"]
        User["使用者 (瀏覽器介面)"] -->|"輸入自然語言需求 / 縣市 / Top K"| UI["app.py (Streamlit 科幻 HUD 介面)"]
        UI -->|"semantic_search.py (iterative_scan)"| PGVec
        PGVec -->|"回傳 Top K 景點與餘弦相似度"| UI
        UI -->|"rag_advisor.py 防幻覺 Prompt 組裝"| Gemini["Google Gemini API (gemini-3.5-flash)"]
        Gemini -->|"回傳四大段落旅遊建議與 Token 用量"| UI
        RawJSON -.->|"map_builder.py 快取補齊門牌地址"| UI
        UI -->|"PyDeck 直向地圖 / 詳情彈窗 / Google Maps 導航 / .md 匯出"| User
        UI -->|"query_logger.py 防重複簽章寫入"| PGLogs["PostgreSQL: public.query_logs"]
    end

    subgraph BI["3. 觀光資源與 AI 行為分析 (Power BI V1 + V2)"]
        PGAttr -->|"create_bi_views.py 兩階段關鍵字分類"| ViewV1["檢視表: public.vw_attractions_bi"]
        PGLogs -->|"query_logger.py 台灣時區與 8 類主題歸納"| ViewV2["檢視表: public.vw_query_logs_bi"]
        ViewV1 --> PBI["Power BI Desktop (powerbi/travel_advisor_v1.pbix)"]
        ViewV2 --> PBI
    end
```

---

## 三、 技術棧與關鍵工程實作細節

### 1. 技術棧總覽

| 架構層級 | 採用技術與套件 | 版本／規格說明 |
| :--- | :--- | :--- |
| 程式語言與環境 | Python、`.venv`、`python-dotenv` | Python 3.11+，透過 `.env` 集中管理金鑰與資料庫連線參數 |
| 資料擷取與清洗 | `requests`、`pandas` | OAuth2 Token 交換、OData `$top` / `$skip` 分頁、UTF-8-SIG 匯出 |
| 關聯式與向量資料庫 | Docker、PostgreSQL 16、`pgvector` | `pgvector/pgvector:pg16`，啟用 `vector` 擴充套件與 HNSW 索引 |
| 資料存取層 | `SQLAlchemy`、`psycopg[binary]` | 共用連線池（`pool_pre_ping=True`）與 `register_vector` 型別註冊 |
| 語意嵌入模型 | `sentence-transformers`（PyTorch） | `paraphrase-multilingual-MiniLM-L12-v2`（384 維，自動偵測 GPU / CPU） |
| 大型語言模型（LLM） | `google-genai` | 預設 `gemini-3.5-flash`（可由環境變數 `GEMINI_MODEL` 切換） |
| 前端互動介面 | `streamlit`、`pydeck` | Streamlit 1.68+、`@st.dialog` 彈窗、`PyDeck` 三層 WebGL 互動地圖 |
| 商業智慧分析 | Power BI Desktop | 連線本地 PostgreSQL 讀取 `vw_attractions_bi` 與 `vw_query_logs_bi` |

### 2. 關鍵工程設計細節

* **ETL 冪等寫入與異常座標保留策略**：`src/clean_attractions.py` 依 `AttractionID` 去重並清理不可見控制字元；針對超出台灣合理範圍（緯度 `21.5 ~ 26.5`、經度 `118.0 ~ 122.5`）或為 `0` 的座標轉為空值 `NULL`，但保留該筆景點主檔供總量統計。`src/load_to_db.py` 採用每批 `1,000` 筆之 `ON CONFLICT (id) DO UPDATE` 確保重複執行不產生主鍵衝突。
* **128 Token 截斷視窗特徵排序與斷點續傳**：考量多語系 MiniLM 模型預設 `max_seq_length = 128`，`src/embed_attractions.py` 將高鑑別度之「景點名稱」與「縣市鄉鎮」置於語意文本最前端，並針對佔 `99.29%`（5,904 筆）無原生標籤的紀錄動態省略空標籤區段，避免浪費前段 Token 額度；寫入時僅撈取 `WHERE embedding IS NULL` 紀錄進行批次正規化編碼，支援中斷續傳與模型維度防呆檢查。
* **HNSW 條件篩選補償與縣市名稱正規化**：在 `pgvector` HNSW 索引下附加 `WHERE city = :city` 時，預設固定候選池大小易導致結果不足 `Top K`。`src/semantic_search.py` 於查詢交易內設定 `SET LOCAL hnsw.iterative_scan = 'strict_order';` 確保嚴格依相似度補足筆數；同時實作 `normalize_city()` 將「台」正規化為「臺」並支援 18 個無歧義兩字縣市簡稱（排除具市／縣歧義之「新竹」、「嘉義」）。
* **RAG 防幻覺約束、安全終端機日誌與優雅降級**：`src/rag_advisor.py` 將空值欄位統一轉換為「資料未提供」，搭配 `temperature = 0.2` 與明確 `SYSTEM_INSTRUCTION` 強制輸出四大繁體中文段落；檢索結果為 `0` 筆時直接短路返回不消耗 API 配額。每次實際呼叫 Gemini API 時，終端機自動印出遮罩後金鑰、完整 Prompt、耗時、Token 用量（`usage_metadata`）與完整回覆（內建 Windows `cp950` 編碼容錯保護）；命中 10 分鐘快取時則輸出 `[RAG Cache Hit]` 提示。若發生金鑰或配額例外，畫面與終端機同步顯示 `[例外型別] 完整錯誤訊息`，並保留下方地圖與檢索清單正常操作。
* **PyDeck 點位聯動防重彈狀態機**：`src/map_builder.py` 與 `app.py` 啟用 `st.pydeck_chart(..., on_select="rerun", selection_mode="single-object")`，並透過 `resolve_map_selection()` 比對 `handled_map_selection_token` 簽章，解決 `PyDeck` 唯讀選取狀態在關閉 `@st.dialog` 彈窗或切換 RAG 開關後重複觸發彈窗的問題，同時保留使用者手動縮放與拖曳的地圖視角。
* **查詢遙測 `query_logs` 防重複寫入與例外隔離**：`src/query_logger.py` 透過 `(query, city, top_k, use_rag)` 組合簽章攔截 Streamlit 元件互動引發的無效 Rerun 重複寫入；所有資料庫寫入均封裝於獨立例外保護區塊，若記錄失敗僅於 `sys.stderr` 輸出警告而不中斷使用者介面。

---

## 四、 專案目錄結構

```text
ai-travel-advisor-rag/
├── .streamlit/
│   └── config.toml                 # Streamlit 深色科幻主題配色與全域基準字級設定
├── data/
│   ├── raw/                        # 存放 TDX 原始下載 JSON（attractions.json 已由 .gitignore 排除）
│   └── processed/                  # 存放清洗展平後 CSV（clean_attractions.csv 已由 .gitignore 排除）
├── docs/
│   ├── architecture_index.md       # 專案程式模組符號與資料庫物件索引
│   └── images/                     # 預留存放 Streamlit 與 Power BI 儀表板展示截圖
├── powerbi/
│   └── travel_advisor_v1.pbix      # Power BI 觀光資源與 AI 查詢行為分析報表（含 V1 + V2 共 4 分頁）
├── sql/
│   └── schema.sql                  # PostgreSQL 資料表、向量索引與雙 BI 檢視表完整 DDL
├── src/
│   ├── __init__.py
│   ├── db.py                       # 資料庫、向量與 Gemini 環境設定讀取及 SQLAlchemy 共用連線池
│   ├── get_attractions.py          # Phase 2：TDX OAuth2 認證與全量景點分頁下載腳本
│   ├── clean_attractions.py        # Phase 3：巢狀 JSON 欄位展平、文字清理與台灣座標範圍檢核
│   ├── load_to_db.py               # Phase 4：PostgreSQL attractions 資料表建置與批次冪等 Upsert
│   ├── create_bi_views.py          # Phase 5：建立與驗證 Power BI V1 檢視表 vw_attractions_bi
│   ├── embed_attractions.py        # Phase 6：多語系語意文本組裝、批次向量化與 HNSW 索引建置
│   ├── semantic_search.py          # Phase 7：pgvector 餘弦相似度檢索與縣市名稱正規化模組
│   ├── rag_advisor.py              # Phase 9：防幻覺 Prompt 組裝、Gemini API 呼叫與終端機日誌模組
│   ├── query_logger.py             # Phase 10：查詢日誌 query_logs 寫入與 vw_query_logs_bi 建置模組
│   ├── admin_sync.py               # 雲端／本地管理員密碼驗證、空白資料庫探測與四階段一鍵建置同步模組
│   ├── map_builder.py              # 前端輔助：PyDeck 三層發光地圖、直向動態縮放、地址查表與選取狀態機
│   └── itinerary_export.py         # 前端輔助：Google Maps 路線導航網址生成與 Markdown 行程單匯出
├── tests/
│   ├── __init__.py
│   ├── test_admin_sync.py          # Neon SSL 設定、雲端 Secrets、空白庫探測與四階段同步順序測試
│   ├── test_bi_views.py            # vw_attractions_bi 兩階段主題分類與欄位型別測試
│   ├── test_embeddings.py          # 語意文本組裝、384 維向量長度正規化與入庫狀態測試
│   ├── test_semantic_search.py     # 台／臺縣市正規化、相似度排序與縣市過濾測試
│   ├── test_rag_advisor.py         # 防幻覺 Prompt、API 金鑰遮罩、cp950 編碼容錯與異常處理測試
│   ├── test_itinerary_export.py    # Google Maps 導航連結與 Markdown 行程單匯出格式測試
│   ├── test_query_logs.py          # query_logs 暫存表回滾、台灣時區換算與 8 類主題分類測試
│   └── test_streamlit_app.py       # Streamlit AppTest 無頭整合測試（彈窗、地圖、快取、防重彈與日誌）
├── .env.example                    # 環境變數設定範本（不含真實密碼與金鑰）
├── .gitignore                      # Git 忽略規則設定
├── app.py                          # Streamlit 旅遊顧問主應用程式入口
├── main.py                         # Phase 0 環境驗證入口腳本
├── requirements.txt                # Python 相依套件清單
└── README.md                       # 專案說明文件
```

---

## 五、 本地端安裝與執行指南

### 1. 環境需求與虛擬環境建立

請準備 **Python 3.11 或 3.12** 以及已安裝 `pgvector` 擴充套件的 **PostgreSQL 16**（建議使用官方 Docker 映像檔 `pgvector/pgvector:pg16`）：

```powershell
# 若本機尚未啟動含 pgvector 的 PostgreSQL 16 容器，可使用以下 Docker 指令啟動：
docker run -d --name pgvector-tourism -e POSTGRES_PASSWORD=your_db_password -p 5432:5432 pgvector/pgvector:pg16

# 建立並啟用 Python 虛擬環境（Windows PowerShell）
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 安裝專案相依套件
pip install -r requirements.txt
```

### 2. 設定環境變數（`.env`）

請將根目錄的 `.env.example` 複製為 `.env`，並填入您的真實金鑰與資料庫密碼：

```powershell
Copy-Item .env.example .env
```

`.env` 設定欄位說明（參照 `.env.example`）：

```env
TDX_CLIENT_ID=您的_TDX_Client_ID
TDX_CLIENT_SECRET=您的_TDX_Client_Secret
DATABASE_URL=
DB_HOST=localhost
DB_PORT=5432
DB_NAME=tourism
DB_USER=postgres
DB_PASSWORD=您的_PostgreSQL_密碼
DB_SSLMODE=
DB_CHANNEL_BINDING=
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
EMBEDDING_DIM=384
GEMINI_API_KEY=您的_Google_AI_Studio_API_Key
GEMINI_MODEL=gemini-3.5-flash
ADMIN_SYNC_PASSCODE=您的_管理員同步密碼
```

### 3. 資料庫初始化、ETL 與向量建置流程

請確保 PostgreSQL 中已建立名為 `tourism` 的資料庫並啟用 `CREATE EXTENSION IF NOT EXISTS vector;`，接著依序執行以下資料管線腳本：

```powershell
# Step 1：測試資料庫連線與 pgvector 擴充套件狀態
python src/db.py

# Step 2：從 TDX API 下載全台觀光景點原始資料至 data/raw/attractions.json
python src/get_attractions.py

# Step 3：清洗並展平資料至 data/processed/clean_attractions.csv
python src/clean_attractions.py

# Step 4：建置 attractions 資料表並批次 Upsert 5,946 筆景點資料
python src/load_to_db.py

# Step 5：建立 Power BI V1 分析檢視表 vw_attractions_bi
python src/create_bi_views.py

# Step 6：執行 384 維語意向量編碼並建立 HNSW 索引（支援斷點續傳）
python src/embed_attractions.py

# Step 7：初始化查詢行為日誌表 query_logs 與 Power BI V2 檢視表 vw_query_logs_bi
python src/query_logger.py
```

（選用）命令列單獨實測語意檢索與 Gemini RAG 生成：

```powershell
python src/semantic_search.py
python src/rag_advisor.py
```

### 4. 啟動 Streamlit 網頁應用程式

```powershell
streamlit run app.py
```

啟動後於瀏覽器開啟 `http://localhost:8501`，即可操作語意檢索、AI 旅遊顧問建議、互動地圖點位詳情彈窗與行程單下載，並可同步於啟動服務的終端機視窗檢視遮罩後的 Gemini API 請求與回傳日誌。

### 5. 執行完整單元測試

專案內所有單元測試與 Streamlit `AppTest` 無頭測試皆已做好暫存表交易回滾與 Mock 隔離，執行測試不會污染正式 `query_logs` 資料表，亦不消耗外部 Gemini API 配額：

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

---

## 六、 Power BI 觀光資源與 AI 行為分析儀表板（V1 + V2）

專案目錄下的 `powerbi/travel_advisor_v1.pbix`（`1920 × 1080` 畫布，Fluent 2 主題）直接連線至 PostgreSQL `tourism` 資料庫的 `public.vw_attractions_bi` 與 `public.vw_query_logs_bi` 兩個檢視表，共包含 **4 大分析分頁、20 個視覺化元件**：

| 分頁順序與名稱 | 對應階段與資料檢視表 | 報表內建視覺化元件與分析維度 |
| :--- | :--- | :--- |
| **分頁 1：景點空間分布地圖** | Power BI V1（`public.vw_attractions_bi`） | 1. **全台觀光景點空間分布地圖（`map`）**：以 `longitude`、`latitude` 繪製座標，依 `theme_category` 分色，懸停工具提示顯示 `city` 與 `name`。<br>2. **選擇縣市篩選器（`listSlicer`）**：依 `city` 動態過濾地圖。<br>3. **資料數 KPI 卡片（`cardVisual`）**：統計當前篩選範圍內的不重複景點數。 |
| **分頁 2：各縣市景點統計** | Power BI V1（`public.vw_attractions_bi`） | 1. **各縣市景點數量排行（`clusteredBarChart`）**：依 `city` 呈現全台 22 縣市景點資源排行。<br>2. **選擇主題篩選器（`listSlicer`）**：依 7 大 `theme_category` 交叉篩選各縣市特定主題景點量。 |
| **分頁 3：景點種類與主題分析** | Power BI V1（`public.vw_attractions_bi`） | 1. **景點主題結構分析（`donutChart`）**：呈現 7 大主分類佔比結構。<br>2. **6 張多標籤主題指標卡（`cardVisual`）**：分別加總 `is_seaview`（海景相關景點）、`is_forest_trail`（森林相關景點）、`is_historic`（古蹟相關景點）、`is_hotspring`（溫泉相關景點）、`is_family`（親子相關景點）、`is_nightview`（夜景相關景點）多重特徵筆數。 |
| **分頁 4：行為分析** | Power BI V2（`public.vw_query_logs_bi`） | 1. **5 張系統營運遙測 KPI 卡（`cardVisual`）**：`總查詢次數`、`RAG 顧問啟用率`（`use_rag_flag` 平均值）、`平均回應速度（毫秒）`（`total_latency_ms` 平均值）、`API 異常率`（`is_error_flag` 平均值）、`有效命中率`（`has_hit_flag` 平均值）。<br>2. **熱門搜尋主題分布（`donutChart`）**：依 8 類 `query_theme` 統計旅客提問偏好。<br>3. **熱門搜尋縣市排行（`barChart`）**：依 `city_filter` 統計熱門指定旅遊縣市。<br>4. **查詢日誌明細表（`tableEx`）**：完整列出台灣本地 `日期`、`查詢問題`、`縣市`、`主題`、`命中數`、`命中景點清單` 與 `status`。 |

### 系統畫面與 Power BI 儀表板展示預覽

> 截圖與匯出報表建議放置於 `docs/images/` 目錄下，對應檔名放入後即可直接於 GitHub 頁面呈現：

#### 1. Streamlit 科幻 HUD 介面與互動詳情彈窗
* 介面首頁與 AI 顧問建議：`![Streamlit RAG 主畫面](docs/images/streamlit_hud_main.png)`
* 地圖圓點點擊與景點詳情彈窗：`![景點詳情彈窗](docs/images/streamlit_detail_dialog.png)`

#### 2. Power BI 觀光資源與查詢行為分析儀表板
* 分頁 1 景點空間分布地圖：`![Power BI 景點空間分布地圖](docs/images/powerbi_page1_map.png)`
* 分頁 2 各縣市景點統計：`![Power BI 各縣市景點統計](docs/images/powerbi_page2_city_ranking.png)`
* 分頁 3 景點種類與主題分析：`![Power BI 景點種類與主題分析](docs/images/powerbi_page3_themes.png)`
* 分頁 4 AI 系統查詢行為分析：`![Power BI AI 行為分析](docs/images/powerbi_page4_query_behavior.png)`
* PDF 完整靜態報表預留連結：`[檢視 Power BI 完整匯出報表 (PDF)](docs/images/travel_advisor_dashboard.pdf)`

---

## 七、 資料來源聲明

本專案觀光景點原始資料取自中華民國交通部觀光署「TDX 運輸資料流通服務平臺（Transport Data eXchange）」開放資料介面，僅供資料工程、向量檢索與生成式 AI 技術展示與學習用途。
