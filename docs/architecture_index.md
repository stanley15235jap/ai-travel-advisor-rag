# 專案架構與模組索引

## 一、 程式模組與符號索引

| 領域職責 | 檔案路徑 | 核心符號入口 |
| :--- | :--- | :--- |
| Streamlit 科幻 HUD 介面、RAG 前端與管理員同步面板 | `app.py` | `ALL_CITIES_OPTION`、`EXAMPLE_QUERIES`、`HUD_STYLESHEET`、`HUD_DIALOG_CONTENT`、`get_app_resources`、`load_city_options`、`load_cached_address_map`、`fetch_cached_rag_advice`、`format_field_value`、`apply_example_query`、`submit_manual_query`、`trigger_admin_sync`、`show_system_hud_dialog`、`show_attraction_detail_dialog` |
| 管理員密碼驗證、空白庫探測與四階段一鍵建置同步模組 | `src/admin_sync.py` | `DatabaseReadiness`、`SchemaObjectStatus`、`SyncSummary`、`verify_admin_passcode`、`check_database_readiness`、`ensure_vector_extension`、`inspect_and_ensure_schema_objects`、`run_full_sync_pipeline` |
| PyDeck 發光點位、點位選取狀態機與地址對照模組 | `src/map_builder.py` | `CORE_LAYER_ID`、`MIN_MAP_ZOOM`、`MAX_MAP_ZOOM`、`load_street_address_map`、`format_attraction_address`、`resolve_map_selection`、`prepare_map_points`、`compute_map_view_state`、`build_attractions_deck` |
| 行程 Markdown 匯出與 Google Maps 導航網址模組 | `src/itinerary_export.py` | `TAIPEI_TZ`、`build_google_maps_url`、`build_itinerary_markdown` |
| 資料庫（含 Neon SSL / Secrets）、向量與 Gemini 設定及連線池 | `src/db.py` | `DbConfig`、`EmbeddingConfig`、`GeminiConfig`、`get_config_value`、`resolve_default_sslmode`、`get_db_config`、`get_embedding_config`、`get_gemini_config`、`get_admin_sync_passcode`、`get_engine`、`get_shared_engine`、`dispose_shared_engine`、`test_connection` |
| TDX 景點資料擷取（Extract） | `src/get_attractions.py` | `get_access_token`、`fetch_all_attractions`、`save_raw_json` |
| 景點資料清洗與展平（Transform） | `src/clean_attractions.py` | `clean_text`、`extract_location_field`、`flatten_record`、`transform_attractions_records` |
| 景點資料批次入庫（Load） | `src/load_to_db.py` | `CREATE_TABLE_SQL`、`UPSERT_SQL`、`dataframe_to_db_records`、`load_csv_records`、`upsert_attractions_records`、`main` |
| Power BI V1 分析檢視表建置 | `src/create_bi_views.py` | `BI_VIEW_NAME`、`build_bi_view_ddl`、`create_bi_view`、`fetch_bi_view_stats`、`get_powerbi_connection_info` |
| 景點語意向量化與索引建置 | `src/embed_attractions.py` | `HNSW_INDEX_NAME`、`detect_device`、`load_embedding_model`、`compose_attraction_text`、`encode_texts`、`ensure_embedding_column`、`embed_pending_attractions`、`ensure_hnsw_index` |
| pgvector 語意搜尋模組 | `src/semantic_search.py` | `RESULT_FIELDS`、`TAIWAN_CITY_ORDER`、`CITY_ABBREVIATION_MAP`、`normalize_city`、`list_available_cities`、`get_cached_embedding_model`、`search_attractions` |
| RAG 旅遊顧問檢索增強生成模組 | `src/rag_advisor.py` | `SYSTEM_INSTRUCTION`、`format_context_field`、`format_api_error_detail`、`mask_api_key`、`safe_console_print`、`build_rag_prompt`、`call_gemini_generate`、`generate_travel_advice` |
| 查詢日誌記錄與 Power BI V2 檢視表模組 | `src/query_logger.py` | `QUERY_LOGS_TABLE`、`QUERY_LOGS_BI_VIEW`、`QUERY_THEME_CATEGORIES`、`normalize_city_filter`、`build_query_signature`、`build_query_logs_table_ddl`、`build_query_logs_view_ddl`、`init_query_logs_table`、`log_query_event`、`get_powerbi_v2_connection_info` |
| 管理員同步、SSL 設定與空白資料庫降級單元測試 | `tests/test_admin_sync.py` | `TestAdminSync` |
| BI V1 檢視表與連線設定單元測試 | `tests/test_bi_views.py` | `TestBiViews` |
| 語意向量化與索引單元測試 | `tests/test_embeddings.py` | `TestEmbeddings` |
| 語意搜尋與縣市篩選單元測試 | `tests/test_semantic_search.py` | `TestSemanticSearch` |
| RAG 旅遊顧問單元測試 | `tests/test_rag_advisor.py` | `TestRagAdvisor` |
| 行程匯出與導航連結單元測試 | `tests/test_itinerary_export.py` | `TestItineraryExport` |
| 查詢日誌與 BI V2 檢視表單元測試 | `tests/test_query_logs.py` | `TestQueryLogs` |
| Streamlit 彈窗、PyDeck 地圖、管理員同步與日誌整合測試 | `tests/test_streamlit_app.py` | `TestStreamlitApp` |

## 二、 資料庫物件與結構來源

| 物件類型 | 物件名稱 | 單一事實來源 |
| :--- | :--- | :--- |
| PostgreSQL Extension | `vector` | `sql/schema.sql`、`src/admin_sync.py::ensure_vector_extension` |
| 資料表（Table） | `public.attractions` | `sql/schema.sql`、`src/load_to_db.py::CREATE_TABLE_SQL` |
| 向量欄位（Column） | `public.attractions.embedding`（`vector(384)`） | `sql/schema.sql`、`src/embed_attractions.py::ensure_embedding_column` |
| 向量索引（HNSW Index） | `public.idx_attractions_embedding_hnsw` | `sql/schema.sql`、`src/embed_attractions.py::ensure_hnsw_index` |
| 縣市索引（B-tree Index） | `public.idx_attractions_city` | `sql/schema.sql`、`src/admin_sync.py::inspect_and_ensure_schema_objects` |
| 檢視表（View - Power BI V1） | `public.vw_attractions_bi` | `sql/schema.sql`、`src/create_bi_views.py::build_bi_view_ddl` |
| 資料表（Table - 查詢行為日誌） | `public.query_logs` | `sql/schema.sql`、`src/query_logger.py::build_query_logs_table_ddl` |
| 日誌時間與狀態索引（B-tree Index） | `public.idx_query_logs_created_at`、`public.idx_query_logs_status` | `sql/schema.sql`、`src/query_logger.py::build_query_logs_table_ddl` |
| 檢視表（View - Power BI V2） | `public.vw_query_logs_bi` | `sql/schema.sql`、`src/query_logger.py::build_query_logs_view_ddl` |

## 三、 外部環境與資料路徑契約

| 項目 | 路徑或介面位置 |
| :--- | :--- |
| 環境變數範本 | `.env.example` |
| Python 套件相依清單 | `requirements.txt` |
| Streamlit 深色科幻主題與字級設定檔 | `.streamlit/config.toml` |
| 前端本地預設服務端點 | `http://localhost:8501` |
| TDX OpenAPI V3 規格 | `note/swagger-V3-0aed433a-9e95-404d-974c-4e70e29ae460.json` |
| Power BI 觀光資源與行為分析報表（V1 + V2） | `powerbi/travel_advisor_v1.pbix` |
| 專案作品集說明文件與展示截圖目錄 | `README.md`、`docs/images/` |
| 原始擷取資料輸出 | `data/raw/attractions.json` |
| 清洗展平資料輸出 | `data/processed/clean_attractions.csv` |
