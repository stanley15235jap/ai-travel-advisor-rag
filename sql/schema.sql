CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS attractions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT,
    town TEXT,
    description TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    traffic_info TEXT,
    parking_info TEXT,
    fee_info TEXT,
    service_time TEXT,
    tags TEXT,
    website_url TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE attractions ADD COLUMN IF NOT EXISTS embedding vector(384);

CREATE INDEX IF NOT EXISTS idx_attractions_embedding_hnsw
    ON attractions USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS idx_attractions_city
    ON attractions (city);

DROP VIEW IF EXISTS vw_attractions_bi;

CREATE OR REPLACE VIEW vw_attractions_bi AS
WITH prepared AS (
    SELECT
        id,
        name,
        city,
        town,
        latitude,
        longitude,
        tags,
        website_url,
        COALESCE(name, '') || ' ' || COALESCE(tags, '') AS title_tags,
        COALESCE(name, '') || ' ' || COALESCE(description, '') || ' ' || COALESCE(tags, '') AS full_text
    FROM attractions
)
SELECT
    id,
    name,
    city,
    town,
    latitude,
    longitude,
    tags,
    website_url,
    CASE
        WHEN latitude IS NOT NULL AND longitude IS NOT NULL THEN 1
        ELSE 0
    END AS has_coordinates,
    CASE
        WHEN title_tags ~ '(溫泉|泡湯|湯屋|冷泉|碳酸泉|硫磺泉)' THEN '溫泉/泡湯'
        WHEN title_tags ~ '(夜景|觀景|夕陽|日出|星空|觀星|景觀台|觀景台|眺望)' THEN '夜景/觀景'
        WHEN title_tags ~ '(海景|海岸|海濱|沙灘|海灘|漁港|燈塔|濕地|海蝕|濱海|離島|潮間帶|觀海|海水浴場|灣|島|嶼)' THEN '海景/海岸'
        WHEN title_tags ~ '(森林|步道|登山|古道|吊橋|瀑布|溪流|神木|巨木|山林|林道|賞楓|國家公園|生態|水庫|湖|潭|埤)' THEN '森林/步道'
        WHEN title_tags ~ '(古蹟|歷史|老街|宮|廟|寺|祠|教堂|眷村|遺址|紀念館|博物館|文化|書院|古厝|大厝|洋樓|牌坊|砲台|故居|寶塔)' THEN '古蹟/歷史'
        WHEN title_tags ~ '(親子|公園|農場|牧場|觀光工廠|遊樂|動物園|水族|自行車|單車|露營|廣場)' THEN '親子/公園'
        WHEN full_text ~ '(溫泉|泡湯|湯屋|冷泉|碳酸泉|硫磺泉)' THEN '溫泉/泡湯'
        WHEN full_text ~ '(夜景|觀景台|夕陽|星空|觀星)' THEN '夜景/觀景'
        WHEN full_text ~ '(海景|海岸|海濱|沙灘|海灘|漁港|燈塔|濕地|海蝕|濱海|潮間帶|觀海|海水浴場)' THEN '海景/海岸'
        WHEN full_text ~ '(森林|步道|登山|古道|吊橋|瀑布|神木|巨木|林道|賞楓|國家公園|自然生態|水庫)' THEN '森林/步道'
        WHEN full_text ~ '(古蹟|歷史|老街|宮|廟|寺|祠|教堂|眷村|遺址|紀念館|博物館|文化園區|書院|古厝|大厝|洋樓|牌坊|砲台|故居)' THEN '古蹟/歷史'
        WHEN full_text ~ '(親子|公園|農場|牧場|觀光工廠|遊樂|動物園|水族|自行車道|露營)' THEN '親子/公園'
        ELSE '其他'
    END AS theme_category,
    CASE
        WHEN full_text ~ '(海景|海岸|海濱|沙灘|海灘|漁港|燈塔|濕地|海蝕|濱海|離島|潮間帶|觀海|海水浴場)' THEN 1
        ELSE 0
    END AS is_seaview,
    CASE
        WHEN full_text ~ '(森林|步道|登山|古道|吊橋|瀑布|溪流|神木|巨木|山林|林道|賞楓|國家公園|自然生態|水庫)' THEN 1
        ELSE 0
    END AS is_forest_trail,
    CASE
        WHEN full_text ~ '(古蹟|歷史|老街|宮|廟|寺|祠|教堂|眷村|遺址|紀念館|博物館|文化園區|書院|古厝|大厝|洋樓|牌坊|砲台|故居|寶塔)' THEN 1
        ELSE 0
    END AS is_historic,
    CASE
        WHEN full_text ~ '(溫泉|泡湯|湯屋|冷泉|碳酸泉|硫磺泉)' THEN 1
        ELSE 0
    END AS is_hotspring,
    CASE
        WHEN full_text ~ '(親子|公園|農場|牧場|觀光工廠|遊樂|動物園|水族|自行車道|單車|露營|廣場)' THEN 1
        ELSE 0
    END AS is_family,
    CASE
        WHEN full_text ~ '(夜景|觀景|夕陽|日出|星空|觀星|景觀台|觀景台|眺望)' THEN 1
        ELSE 0
    END AS is_nightview
FROM prepared;

CREATE TABLE IF NOT EXISTS query_logs (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    query_text TEXT NOT NULL,
    city_filter TEXT,
    top_k INTEGER,
    use_rag BOOLEAN,
    matched_attraction_ids TEXT[] DEFAULT '{}'::TEXT[],
    matched_attraction_names TEXT[] DEFAULT '{}'::TEXT[],
    hit_count INTEGER,
    llm_model TEXT,
    llm_response TEXT,
    retrieval_ms DOUBLE PRECISION,
    generation_ms DOUBLE PRECISION,
    status TEXT NOT NULL CHECK (status IN ('success', 'error', 'empty')),
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS idx_query_logs_created_at
    ON query_logs (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_query_logs_status
    ON query_logs (status);

DROP VIEW IF EXISTS vw_query_logs_bi;

CREATE OR REPLACE VIEW vw_query_logs_bi AS
SELECT
    id,
    created_at,
    (created_at AT TIME ZONE 'Asia/Taipei')::DATE AS query_date,
    EXTRACT(HOUR FROM (created_at AT TIME ZONE 'Asia/Taipei'))::INTEGER AS query_hour,
    query_text,
    COALESCE(NULLIF(BTRIM(city_filter), ''), '不限縣市') AS city_filter,
    top_k,
    use_rag,
    CASE
        WHEN COALESCE(use_rag, FALSE) THEN 1
        ELSE 0
    END AS use_rag_flag,
    COALESCE(array_to_string(matched_attraction_ids, ', '), '') AS matched_attraction_ids_text,
    COALESCE(array_to_string(matched_attraction_names, ', '), '') AS matched_attraction_names_text,
    COALESCE(hit_count, 0) AS hit_count,
    CASE
        WHEN COALESCE(hit_count, 0) > 0 THEN 1
        ELSE 0
    END AS has_hit_flag,
    CASE
        WHEN query_text ~ '(長輩|老人|銀髮|父母|爸媽|阿公|阿嬤|輪椅|無障礙|平緩|不累|輕鬆走)' THEN '長輩/無障礙'
        WHEN query_text ~ '(親子|小孩|兒童|小朋友|家庭|溜滑梯|放電|推車|動物園|水族|農場|牧場|觀光工廠)' THEN '親子/家庭'
        WHEN query_text ~ '(溫泉|泡湯|湯屋|冷泉|碳酸泉|硫磺泉)' THEN '溫泉/泡湯'
        WHEN query_text ~ '(夜景|夕陽|日落|日出|星空|觀星|觀景|看海吹風)' THEN '夜景/夕陽'
        WHEN query_text ~ '(海景|看海|海岸|海邊|沙灘|海灘|漁港|燈塔|濱海|離島|吹海風|海風|浪)' THEN '海景/海岸'
        WHEN query_text ~ '(登山|爬山|森林|步道|古道|山林|神木|吊橋|瀑布|露營|健行|吸收芬多精)' THEN '登山/森林'
        WHEN query_text ~ '(古蹟|歷史|老街|博物館|文化|廟|寺|宮|眷村|書院|古厝|洋樓|紀念館|鐵道)' THEN '古蹟/文化'
        ELSE '其他'
    END AS query_theme,
    llm_model,
    llm_response,
    COALESCE(retrieval_ms, 0.0) AS retrieval_ms,
    COALESCE(generation_ms, 0.0) AS generation_ms,
    ROUND((COALESCE(retrieval_ms, 0.0) + COALESCE(generation_ms, 0.0))::NUMERIC, 2)::DOUBLE PRECISION AS total_latency_ms,
    status,
    CASE
        WHEN status = 'error' THEN 1
        ELSE 0
    END AS is_error_flag,
    error_message
FROM query_logs;
