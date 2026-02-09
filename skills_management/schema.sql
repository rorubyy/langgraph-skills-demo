-- ============================================================================
-- Skills Management Database Schema
-- ============================================================================
--
-- 設計理念：
-- 1. Skills Table 統一管理所有可用的 Skills（Skills Library）
-- 2. 用戶可以 CRUD Skills：新增、查看、修改、刪除
-- 3. 用戶勾選 Skill 時，從 Skills Table 複製到 PostgresStore
-- 4. 結構完全匹配 PostgresStore，方便複製
--
-- ============================================================================

-- ============================================================================
-- Skills Library Table（匹配 PostgresStore 結構）
-- ============================================================================

CREATE TABLE IF NOT EXISTS skills_library (
    -- 主鍵
    id SERIAL PRIMARY KEY,

    -- Skill 識別（用於分組和查詢）
    skill_name VARCHAR(255) NOT NULL,
    -- 例如: "create-diary-entry", "reflect-on-diaries"

    -- Key（對應 PostgresStore 的 key）
    key TEXT NOT NULL UNIQUE,
    -- 例如: "/skills/base/create-diary-entry/SKILL.md"
    --      "/skills/base/create-diary-entry/references/example.py"

    -- Value（對應 PostgresStore 的 value，JSONB 格式）
    value JSONB NOT NULL,
    -- 結構: {
    --   "content": ["line1", "line2", ...],
    --   "created_at": "2026-01-14T07:12:06.754414+00:00",
    --   "modified_at": "2026-01-14T07:12:06.754414+00:00"
    -- }

    -- 元數據（方便查詢和顯示）
    description TEXT,
    -- 從 SKILL.md 第一行提取，方便顯示在列表中

    file_type VARCHAR(50),
    -- 文件類型標記: "skill_md", "reference", etc.

    -- 時間戳（表層級）
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================================
-- 索引優化
-- ============================================================================

-- 根據 skill_name 查詢（列出某個 skill 的所有文件）
CREATE INDEX idx_skills_library_skill_name
ON skills_library(skill_name);

-- 根據 key 查詢（唯一索引）
CREATE UNIQUE INDEX idx_skills_library_key
ON skills_library(key);

-- 根據 file_type 過濾
CREATE INDEX idx_skills_library_file_type
ON skills_library(file_type)
WHERE file_type IS NOT NULL;

-- JSONB 內容搜索（如果需要全文搜索）
CREATE INDEX idx_skills_library_content
ON skills_library USING GIN ((value -> 'content'));

-- ============================================================================
-- 自動更新 updated_at 觸發器
-- ============================================================================

CREATE OR REPLACE FUNCTION update_skills_library_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    -- 同時更新 value 中的 modified_at
    NEW.value = jsonb_set(
        NEW.value,
        '{modified_at}',
        to_jsonb(NOW()::text)
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_skills_library_updated_at
    BEFORE UPDATE ON skills_library
    FOR EACH ROW
    EXECUTE FUNCTION update_skills_library_updated_at();

-- ============================================================================
-- 實用視圖
-- ============================================================================

-- 視圖：Skills 摘要（按 skill_name 分組）
CREATE OR REPLACE VIEW skills_summary AS
SELECT
    skill_name,
    COUNT(*) as file_count,
    MAX(CASE WHEN file_type = 'skill_md' THEN description END) as description,
    MIN(created_at) as created_at,
    MAX(updated_at) as updated_at,
    array_agg(key ORDER BY key) as files
FROM skills_library
GROUP BY skill_name
ORDER BY skill_name;

-- 視圖：只顯示主文件（SKILL.md）
CREATE OR REPLACE VIEW skills_main_files AS
SELECT
    skill_name,
    key,
    value,
    description,
    created_at,
    updated_at
FROM skills_library
WHERE key LIKE '%/SKILL.md'
ORDER BY skill_name;

-- ============================================================================
-- 輔助函數
-- ============================================================================

-- 函數：提取 content 的第一行（通常是標題）
CREATE OR REPLACE FUNCTION extract_first_line(skill_value JSONB)
RETURNS TEXT AS $$
DECLARE
    content_array JSONB;
    first_line TEXT;
BEGIN
    content_array := skill_value -> 'content';
    IF jsonb_array_length(content_array) > 0 THEN
        first_line := content_array ->> 0;
        -- 移除 markdown 標題符號
        first_line := regexp_replace(first_line, '^#+\s*', '');
        first_line := regexp_replace(first_line, '^---\s*', '');
        RETURN trim(first_line);
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- 函數：從 Skills Library 複製到 PostgresStore
CREATE OR REPLACE FUNCTION copy_skill_to_assistant(
    p_skill_name VARCHAR(255),
    p_assistant_id VARCHAR(255)
)
RETURNS INTEGER AS $$
DECLARE
    v_namespace TEXT;
    v_count INTEGER := 0;
    v_record RECORD;
BEGIN
    -- 構建 namespace
    v_namespace := p_assistant_id || '.filesystem';

    -- 複製所有相關文件到 store 表（假設 store 表存在）
    FOR v_record IN
        SELECT key, value
        FROM skills_library
        WHERE skill_name = p_skill_name
    LOOP
        -- 這裡需要實際的 PostgresStore 表名
        -- INSERT INTO store (namespace, key, value, created_at, updated_at)
        -- VALUES (v_namespace, v_record.key, v_record.value, NOW(), NOW())
        -- ON CONFLICT (namespace, key) DO UPDATE
        -- SET value = EXCLUDED.value, updated_at = NOW();

        v_count := v_count + 1;
    END LOOP;

    RETURN v_count;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 註解說明
-- ============================================================================

COMMENT ON TABLE skills_library IS 'Skills Library - 統一管理所有可用的 Skills';
COMMENT ON COLUMN skills_library.skill_name IS 'Skill 名稱，用於分組（例如: create-diary-entry）';
COMMENT ON COLUMN skills_library.key IS '文件路徑，對應 PostgresStore 的 key';
COMMENT ON COLUMN skills_library.value IS 'JSONB 值，格式與 PostgresStore 完全一致';
COMMENT ON COLUMN skills_library.description IS 'Skill 描述，方便在 UI 中顯示';
COMMENT ON COLUMN skills_library.file_type IS '文件類型：skill_md, reference 等';

-- ============================================================================
-- 範例資料
-- ============================================================================

-- INSERT INTO skills_library (skill_name, key, value, description, file_type)
-- VALUES (
--     'create-diary-entry',
--     '/skills/base/create-diary-entry/SKILL.md',
--     '{
--         "content": ["# Create Diary Entry", "記錄當前對話的關鍵經驗"],
--         "created_at": "2026-01-14T07:12:06.754414+00:00",
--         "modified_at": "2026-01-14T07:12:06.754414+00:00"
--     }'::jsonb,
--     'Create Diary Entry - 記錄當前對話的關鍵經驗',
--     'skill_md'
-- );
