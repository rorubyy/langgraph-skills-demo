# Skills Management API

DeepAgents Skills 管理系統 - 統一管理和部署 Skills 的 CRUD API

## 🎯 架構設計

```
┌──────────────────────────────────────────┐
│        Skills Library (SQL 表)           │
│    統一管理所有可用的 Skills            │
│                                          │
│  - 查看所有 Skills                       │
│  - 上傳新 Skill (ZIP)                    │
│  - 更新 Skill                            │
│  - 刪除 Skill                            │
└──────────────────────────────────────────┘
              ↓
    用戶勾選 Skill (checkbox)
              ↓
    複製到 Assistant 的 PostgresStore
              ↓
┌──────────────────────────────────────────┐
│    PostgresStore                         │
│    namespace=(assistant_id.filesystem)   │
│                                          │
│    Deep Agent 的 StoreBackend(rt) 讀取   │
└──────────────────────────────────────────┘
```

### 核心特性

✅ **解耦合設計**：Skills 與 Assistant 完全分離
✅ **統一管理**：所有 Skills 在 SQL 表中集中管理
✅ **零修改部署**：不需要修改 Deep Agent 或 StoreBackend
✅ **靈活控制**：每個 Assistant 可選擇啟用的 Skills
✅ **RESTful API**：標準 HTTP API，易於集成

## 📦 安裝與設定

### 1. 安裝依賴

```bash
cd skills_customization/skills_management
pip install fastapi uvicorn psycopg2-binary python-multipart langgraph
```

### 2. 建立資料庫表

執行 SQL schema：

```bash
psql -h <host> -U <user> -d <database> -f schema.sql
# psql -h active.aiengineerdev.service.paas.wistron.com -p 15237 -U dxlab -d postgres -f schema.sql
```


或在 Python 中執行：

```python
import psycopg2

conn = psycopg2.connect("postgresql://user:pass@host/db")
with conn.cursor() as cur:
    cur.execute(open('schema.sql').read())
conn.commit()
```

### 3. 設定環境變數

創建 `.env` 文件：

```bash
# PostgreSQL 連接字符串
POSTGRES_URI=postgresql://user:password@host:port/database

# API 設定
API_HOST=0.0.0.0
API_PORT=8000
```

### 4. 啟動 API

```bash
python -m skills_management.api
```

或使用 uvicorn：

```bash
uvicorn skills_management.api:app --host 0.0.0.0 --port 8000 --reload
```

訪問 API 文檔：http://localhost:8000/docs

## 🚀 API 使用指南

### Skills Library 管理

#### 1. 列出所有 Skills

```bash
curl http://localhost:8000/skills
```

**回應：**
```json
{
  "total": 2,
  "skills": [
    {
      "skill_name": "create-diary-entry",
      "description": "記錄當前對話的關鍵經驗",
      "file_count": 2,
      "files": [
        "/skills/base/create-diary-entry/SKILL.md",
        "/skills/base/create-diary-entry/references/example.md"
      ],
      "created_at": "2026-01-14T07:12:06.754414+00:00",
      "updated_at": "2026-01-14T07:12:06.754414+00:00"
    }
  ]
}
```

#### 2. 查看單個 Skill

```bash
curl http://localhost:8000/skills/create-diary-entry
```

**回應：**
```json
{
  "skill_name": "create-diary-entry",
  "description": "記錄當前對話的關鍵經驗",
  "file_count": 2,
  "files": [
    {
      "id": 1,
      "skill_name": "create-diary-entry",
      "key": "/skills/base/create-diary-entry/SKILL.md",
      "value": {
        "content": ["# Create Diary Entry", "..."],
        "created_at": "2026-01-14T07:12:06.754414+00:00",
        "modified_at": "2026-01-14T07:12:06.754414+00:00"
      },
      "description": "記錄當前對話的關鍵經驗",
      "file_type": "skill_md",
      "created_at": "2026-01-14T07:12:06.754414+00:00",
      "updated_at": "2026-01-14T07:12:06.754414+00:00"
    }
  ]
}
```

#### 3. 上傳新 Skill (ZIP)

準備 ZIP 文件，結構如下：

```
my-skill/
├── SKILL.md
└── references/
    └── example.py
```

上傳：

```bash
curl -X POST http://localhost:8000/skills \
  -F "file=@my-skill.zip" \
  -F "skill_name=my-skill"  # 可選，覆蓋 ZIP 內的資料夾名
```

**回應：**
```json
{
  "skill_name": "my-skill",
  "description": "My Custom Skill",
  "file_count": 2,
  "files": [...]
}
```

#### 4. 更新 Skill 文件

```bash
curl -X PUT "http://localhost:8000/skills/my-skill/files/SKILL.md" \
  -F "content=# Updated Skill\n\nNew content here..."
```

**回應：**
```json
{
  "message": "文件 'SKILL.md' 已成功更新",
  "detail": {
    "skill_name": "my-skill",
    "file_path": "SKILL.md"
  }
}
```

#### 5. 刪除 Skill

```bash
curl -X DELETE http://localhost:8000/skills/my-skill
```

**回應：**
```json
{
  "message": "Skill 'my-skill' 已成功刪除",
  "detail": {
    "skill_name": "my-skill"
  }
}
```

### Assistant Skills 管理

#### 6. 為 Assistant 啟用 Skill（勾選）

```bash
curl -X POST "http://localhost:8000/assistants/fe096781-5601-53d2-b2f6-0d3403f7e9ca/skills/create-diary-entry"
```

**這會做什麼？**
- 從 skills_library 表讀取 `create-diary-entry` 的所有文件
- 複製到 PostgresStore 的 `fe096781-5601-53d2-b2f6-0d3403f7e9ca.filesystem` namespace
- Deep Agent 現在可以通過 `StoreBackend(rt)` 讀取這個 Skill

**回應：**
```json
{
  "message": "Skill 'create-diary-entry' 已成功啟用",
  "assistant_id": "fe096781-5601-53d2-b2f6-0d3403f7e9ca",
  "skill_name": "create-diary-entry",
  "files_copied": 2,
  "namespace": "fe096781-5601-53d2-b2f6-0d3403f7e9ca.filesystem"
}
```

#### 7. 為 Assistant 停用 Skill（取消勾選）

```bash
curl -X DELETE "http://localhost:8000/assistants/fe096781-5601-53d2-b2f6-0d3403f7e9ca/skills/create-diary-entry"
```

**這會做什麼？**
- 從 PostgresStore 的 `fe096781-5601-53d2-b2f6-0d3403f7e9ca.filesystem` namespace 刪除該 Skill 的所有文件

**回應：**
```json
{
  "message": "Skill 'create-diary-entry' 已成功停用",
  "detail": {
    "assistant_id": "fe096781-5601-53d2-b2f6-0d3403f7e9ca",
    "skill_name": "create-diary-entry",
    "files_deleted": 2
  }
}
```

## 🔧 進階使用

### Python SDK 示例

```python
import requests

BASE_URL = "http://localhost:8000"

# 列出所有 Skills
response = requests.get(f"{BASE_URL}/skills")
skills = response.json()
print(f"Total skills: {skills['total']}")

# 上傳新 Skill
with open("my-skill.zip", "rb") as f:
    files = {"file": f}
    data = {"skill_name": "my-skill"}
    response = requests.post(f"{BASE_URL}/skills", files=files, data=data)
    print(response.json())

# 為 Assistant 啟用 Skill
assistant_id = "fe096781-5601-53d2-b2f6-0d3403f7e9ca"
skill_name = "my-skill"
response = requests.post(f"{BASE_URL}/assistants/{assistant_id}/skills/{skill_name}")
print(response.json())
```

### 前端集成示例 (React)

```typescript
// Skills Library 列表
const SkillsList = () => {
  const [skills, setSkills] = useState([]);

  useEffect(() => {
    fetch('http://localhost:8000/skills')
      .then(res => res.json())
      .then(data => setSkills(data.skills));
  }, []);

  return (
    <div>
      {skills.map(skill => (
        <SkillCard key={skill.skill_name} skill={skill} />
      ))}
    </div>
  );
};

// 啟用/停用 Skill checkbox
const SkillCheckbox = ({ assistantId, skillName, enabled }) => {
  const handleToggle = async (checked) => {
    const url = `http://localhost:8000/assistants/${assistantId}/skills/${skillName}`;

    if (checked) {
      // 啟用
      await fetch(url, { method: 'POST' });
    } else {
      // 停用
      await fetch(url, { method: 'DELETE' });
    }
  };

  return (
    <input
      type="checkbox"
      checked={enabled}
      onChange={(e) => handleToggle(e.target.checked)}
    />
  );
};
```

## 📊 資料庫架構

### skills_library 表

| 欄位 | 類型 | 說明 |
|------|------|------|
| id | SERIAL | 主鍵 |
| skill_name | VARCHAR(255) | Skill 名稱（例如: create-diary-entry） |
| key | TEXT | 文件路徑（唯一，例如: /skills/base/xxx/SKILL.md） |
| value | JSONB | 文件內容 `{"content": [...], "created_at": "...", "modified_at": "..."}` |
| description | TEXT | Skill 描述 |
| file_type | VARCHAR(50) | 文件類型（skill_md, reference） |
| created_at | TIMESTAMP | 建立時間 |
| updated_at | TIMESTAMP | 更新時間 |

### PostgresStore (LangGraph)

| 欄位 | 類型 | 說明 |
|------|------|------|
| namespace | TEXT | 命名空間（例如: fe096781-5601-53d2-b2f6-0d3403f7e9ca.filesystem） |
| key | TEXT | 文件路徑 |
| value | JSONB | 文件內容 |
| created_at | TIMESTAMP | 建立時間 |
| updated_at | TIMESTAMP | 更新時間 |

## 🐛 故障排除

### 問題 1：API 啟動失敗

**錯誤：**
```
psycopg2.OperationalError: could not connect to server
```

**解決：**
- 檢查 `POSTGRES_URI` 環境變數是否正確
- 確認 PostgreSQL 服務是否運行
- 檢查防火牆設定

### 問題 2：上傳 ZIP 失敗

**錯誤：**
```
ValueError: ZIP 文件必須包含一個根目錄
```

**解決：**
確保 ZIP 結構正確：
```
✅ 正確:
my-skill/
├── SKILL.md
└── references/

❌ 錯誤:
SKILL.md  # 缺少根目錄
references/
```

### 問題 3：Deep Agent 無法讀取 Skill

**檢查清單：**
1. 確認已啟用 Skill：`POST /assistants/{id}/skills/{name}`
2. 檢查 Assistant ID 是否正確
3. 驗證 namespace 格式：`{assistant_id}.filesystem`
4. 檢查 `app.py` 中的 `skills=["/skills/base/"]` 配置

## 📝 TODO

- [ ] 添加 Skill 版本控制
- [ ] 支持 Skill 依賴管理
- [ ] 添加 Skill 使用統計
- [ ] 實現 Skill 市場/商城
- [ ] 添加權限控制（RBAC）
- [ ] 支持 Skill 標籤和搜索

## 🤝 貢獻

歡迎提交 Issue 和 Pull Request！

## 📄 授權

MIT License
