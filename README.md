# Skill Customization

Skills 管理和展示系統，包含 Backend API 和 Frontend UI。

## 📋 系統架構

```
skill_customization/
├── studio/              # LangGraph Agent Backend
├── skills_management/   # Skills 管理 API
├── frontend/           # Next.js Frontend UI
└── skills/             # Skills 資料目錄
```

## 🚀 快速開始

### 1️⃣ 啟動 Backend

#### LangGraph Agent API

```bash
# 進入 studio 目錄
cd studio

# 建立 Docker Image（替換 IMAGENAME 為你想要的名稱，例如：skill-demo:1.0）
langgraph build -t <IMAGENAME>

# 修改 docker-compose.yaml 中的 image 名稱
# 將 line 11 的 "image: skill-demo:1.0" 改為你的 <IMAGENAME>

# 啟動服務
docker compose up

# 或背景執行
docker compose up -d
```

**服務位址：** http://localhost:8124

#### Skills Management API

```bash
# 返回專案根目錄
cd ..

# 啟動 API（需要先安裝依賴）
python -m uvicorn skills_management.api:app --host 0.0.0.0 --port 8000 --reload```

**服務位址：** http://localhost:8000
**API 文件：** http://localhost:8000/docs

### 2️⃣ 啟動 Frontend

```bash
# 進入 frontend 目錄
cd frontend

# 安裝依賴（首次執行）
npm install

# 啟動開發伺服器
npm run dev
```

**服務位址：** http://localhost:3000

## 🔧 環境變數設定

### Backend (.env)

在 `studio/` 目錄下需要 `.env` 檔案：

```env
POSTGRES_URI=postgresql://user:password@host:port/database
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=your-api-key
MODEL_NAME=gpt-4
LANGSMITH_API_KEY=your-langsmith-key
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=your-project
```

### Frontend (.env.local)

在 `frontend/` 目錄下可選擇性設定 `.env.local`：

```env
NEXT_PUBLIC_SKILLS_API=http://localhost:8000
```

## 📦 主要功能

### Skills Management API
- 📁 上傳和管理 Skills（ZIP 檔案）
- 📝 查看 Skills 詳細資訊
- ✏️ 編輯 Skills 檔案內容
- 🗑️ 刪除 Skills

### Frontend UI
- 📚 瀏覽 Skills 列表
- 🔍 展開查看檔案清單
- 👁️ 點擊檔案查看完整內容
- 🎨 現代化 UI 設計

## 🛠️ 常用指令

### Backend

```bash
# 重新建立 Image
cd studio
langgraph build -t skill-demo:1.0 .

# 重啟服務
docker compose restart

# 查看 logs
docker compose logs -f

# 停止服務
docker compose down
```

### Frontend

```bash
# 開發模式
npm run dev

# 建立生產版本
npm run build

# 啟動生產版本
npm start
```

## 📝 注意事項

1. **Image 名稱一致性：** 確保 `langgraph build` 的 `-t` 參數和 `docker-compose.yaml` 中的 `image` 名稱一致
2. **Port 衝突：** 確認 8124（LangGraph）、8000（Skills API）、3000（Frontend）port 沒有被占用
3. **環境變數：** 啟動前確認所有必要的環境變數都已設定

## 📄 License

MIT
