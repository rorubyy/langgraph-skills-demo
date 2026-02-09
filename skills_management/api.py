"""
Skills Management API - FastAPI 應用

架構：
1. Skills Library：統一管理所有 Skills（skills_library 表）
2. Assistant Skills：當用戶勾選時，從 Skills Library 複製到 PostgresStore
"""

import os
from typing import Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from langgraph.store.postgres import PostgresStore

from .skills_library_crud import SkillsLibraryManager
from .models import (
    SkillLibraryListResponse,
    SkillLibraryDetail,
    SkillEnableResponse,
    SkillToggleResponse,
    MessageResponse
)


# 全局變數
store: Optional[PostgresStore] = None
skills_manager: Optional[SkillsLibraryManager] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """應用生命週期管理"""
    global store, skills_manager

    # 啟動時初始化
    conn_string = os.getenv(
        "POSTGRES_URI",
        "postgresql://dxlab:wistron888@active.aiengineerdev.service.paas.wistron.com:15237/langchain"
    )

    # 正確使用上下文管理器
    store_cm = PostgresStore.from_conn_string(conn_string)
    store = store_cm.__enter__()
    store.setup()  # 初始化資料庫 table

    skills_manager = SkillsLibraryManager(conn_string, store)

    print("=" * 70)
    print("  Skills Management API 啟動")
    print(f"  PostgreSQL: {conn_string.split('@')[1] if '@' in conn_string else 'connected'}")
    print("  架構: Skills Library (SQL 表) + Assistant Skills (PostgresStore)")
    print("=" * 70)

    yield

    # 關閉時清理
    try:
        store_cm.__exit__(None, None, None)
    except Exception as e:
        print(f"⚠️  關閉 store 時發生錯誤: {e}")
    print("\n✅ Skills Management API 已關閉")


# 建立 FastAPI 應用
app = FastAPI(
    title="Skills Management API",
    description="管理 DeepAgents Skills 的 CRUD API",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """API 根路徑"""
    return {
        "message": "Skills Management API v2.0",
        "version": "2.0.0",
        "architecture": {
            "skills_library": "SQL 表統一管理所有 Skills",
            "assistant_skills": "用戶勾選後複製到 PostgresStore"
        },
        "endpoints": {
            "skills_library": {
                "list": "GET /skills",
                "get": "GET /skills/{skill_name}",
                "create": "POST /skills (multipart/form-data with zip file)",
                "update": "PUT /skills/{skill_name}/files/{file_path}",
                "delete": "DELETE /skills/{skill_name}"
            },
            "assistant_skills": {
                "enable": "POST /assistants/{assistant_id}/skills/{skill_name}",
                "disable": "DELETE /assistants/{assistant_id}/skills/{skill_name}"
            },
            "health": "GET /health"
        }
    }


@app.get("/health")
async def health():
    """健康檢查"""
    return {"status": "ok", "service": "skills-management-api", "version": "2.0.0"}


# ============================================================================
# Skills Library 管理 API
# ============================================================================

@app.get("/skills", response_model=SkillLibraryListResponse)
async def list_skills():
    """
    列出所有 Skills（從 skills_library 表）

    Returns:
        所有 Skills 的列表
    """
    try:
        skills = skills_manager.list_skills()
        return SkillLibraryListResponse(
            total=len(skills),
            skills=skills
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"列出 skills 失敗: {str(e)}")


@app.get("/skills/{skill_name}", response_model=SkillLibraryDetail)
async def get_skill(skill_name: str):
    """
    取得單一 Skill 的完整資訊

    Args:
        skill_name: Skill 名稱

    Returns:
        Skill 的完整資訊（包含所有文件）
    """
    try:
        skill = skills_manager.get_skill(skill_name)
        if not skill:
            raise HTTPException(status_code=404, detail=f"Skill not found: {skill_name}")
        return skill
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"取得 skill 失敗: {str(e)}")


@app.post("/skills", response_model=SkillLibraryDetail, status_code=201)
async def create_skill(
    file: UploadFile = File(..., description="ZIP 檔案（包含 skill_name/SKILL.md 結構）"),
    skill_name: Optional[str] = Form(None, description="覆蓋 skill 名稱（可選）")
):
    """
    從 ZIP 檔案建立新的 Skill（存入 skills_library 表）

    ZIP 檔案結構應該是:
    ```
    skill_name/
    ├── SKILL.md
    └── references/
        └── *.md
    ```

    Args:
        file: ZIP 檔案
        skill_name: 覆蓋的 skill 名稱（可選）

    Returns:
        建立的 Skill 資訊
    """
    # 檢查檔案類型
    if not file.filename.endswith('.zip'):
        raise HTTPException(status_code=400, detail="檔案必須是 .zip 格式")

    try:
        # 讀取 ZIP 檔案
        zip_bytes = await file.read()

        # 建立 skill
        skill = skills_manager.create_skill_from_zip(
            zip_file=zip_bytes,
            skill_name_override=skill_name
        )

        return skill

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"建立 skill 失敗: {str(e)}")


@app.put("/skills/{skill_name}/files/{file_path:path}", response_model=MessageResponse)
async def update_skill_file(
    skill_name: str,
    file_path: str,
    content: str = Form(..., description="新的文件內容")
):
    """
    更新 Skill 的單個文件

    Args:
        skill_name: Skill 名稱
        file_path: 文件路徑（相對於 skill，例如 "SKILL.md" 或 "references/example.py"）
        content: 新的文件內容

    Returns:
        更新結果訊息
    """
    try:
        success = skills_manager.update_skill_file(
            skill_name=skill_name,
            file_path=file_path,
            new_content=content
        )

        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"File not found: {skill_name}/{file_path}"
            )

        return MessageResponse(
            message=f"文件 '{file_path}' 已成功更新",
            detail={"skill_name": skill_name, "file_path": file_path}
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新文件失敗: {str(e)}")


@app.delete("/skills/{skill_name}", response_model=MessageResponse)
async def delete_skill(skill_name: str):
    """
    刪除 Skill（從 skills_library 表刪除）

    會刪除該 skill 的所有相關檔案（包括 SKILL.md 和 references）

    Args:
        skill_name: Skill 名稱

    Returns:
        刪除結果訊息
    """
    try:
        success = skills_manager.delete_skill(skill_name)
        if not success:
            raise HTTPException(status_code=404, detail=f"Skill not found: {skill_name}")

        return MessageResponse(
            message=f"Skill '{skill_name}' 已成功刪除",
            detail={"skill_name": skill_name}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"刪除 skill 失敗: {str(e)}")


# ============================================================================
# Skills 啟用/停用 API（直接放 filesystem，無 assistant_id）
# ============================================================================

@app.post("/skills/{skill_name}/enable", response_model=SkillToggleResponse, status_code=201)
async def enable_skill(skill_name: str):
    """
    啟用 Skill（從 skills_library 複製到 PostgresStore 的 filesystem namespace）
    """
    try:
        files_copied = skills_manager.enable_skill(skill_name=skill_name)

        return SkillToggleResponse(
            message=f"Skill '{skill_name}' 已成功啟用",
            skill_name=skill_name,
            files_copied=files_copied,
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"啟用 skill 失敗: {str(e)}")


@app.delete("/skills/{skill_name}/disable", response_model=SkillToggleResponse)
async def disable_skill(skill_name: str):
    """
    停用 Skill（從 PostgresStore 的 filesystem namespace 刪除）
    """
    try:
        files_deleted = skills_manager.disable_skill(skill_name=skill_name)

        if files_deleted == 0:
            raise HTTPException(
                status_code=404,
                detail=f"Skill '{skill_name}' 目前未啟用"
            )

        return SkillToggleResponse(
            message=f"Skill '{skill_name}' 已成功停用",
            skill_name=skill_name,
            files_copied=files_deleted,
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"停用 skill 失敗: {str(e)}")


# ============================================================================
# Assistant Skills 管理 API（啟用/停用 Skills）
# ============================================================================

@app.post(
    "/assistants/{assistant_id}/skills/{skill_name}",
    response_model=SkillEnableResponse,
    status_code=201
)
async def enable_skill_for_assistant(assistant_id: str, skill_name: str):
    """
    為 Assistant 啟用 Skill（從 skills_library 複製到 PostgresStore）

    這是用戶「勾選」Skill 時觸發的操作。
    會將 Skill 的所有文件從 skills_library 表複製到 PostgresStore 的
    (assistant_id.filesystem) namespace，這樣 Deep Agent 就能讀取。

    Args:
        assistant_id: Assistant ID
        skill_name: 要啟用的 Skill 名稱

    Returns:
        啟用結果
    """
    try:
        files_copied = skills_manager.enable_skill_for_assistant(
            skill_name=skill_name,
            assistant_id=assistant_id
        )

        return SkillEnableResponse(
            message=f"Skill '{skill_name}' 已成功啟用",
            assistant_id=assistant_id,
            skill_name=skill_name,
            files_copied=files_copied,
            namespace=f"{assistant_id}.filesystem"
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"啟用 skill 失敗: {str(e)}")


@app.delete(
    "/assistants/{assistant_id}/skills/{skill_name}",
    response_model=MessageResponse
)
async def disable_skill_for_assistant(assistant_id: str, skill_name: str):
    """
    為 Assistant 停用 Skill（從 PostgresStore 刪除）

    這是用戶「取消勾選」Skill 時觸發的操作。
    會從 PostgresStore 的 (assistant_id.filesystem) namespace 刪除該 Skill 的所有文件。

    Args:
        assistant_id: Assistant ID
        skill_name: 要停用的 Skill 名稱

    Returns:
        停用結果
    """
    try:
        files_deleted = skills_manager.disable_skill_for_assistant(
            skill_name=skill_name,
            assistant_id=assistant_id
        )

        if files_deleted == 0:
            raise HTTPException(
                status_code=404,
                detail=f"Skill '{skill_name}' is not enabled for assistant '{assistant_id}'"
            )

        return MessageResponse(
            message=f"Skill '{skill_name}' 已成功停用",
            detail={
                "assistant_id": assistant_id,
                "skill_name": skill_name,
                "files_deleted": files_deleted
            }
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"停用 skill 失敗: {str(e)}")


# ============================================================================
# 錯誤處理
# ============================================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """處理 HTTP 異常"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """處理一般異常"""
    return JSONResponse(
        status_code=500,
        content={"error": f"Internal server error: {str(exc)}"}
    )


# ============================================================================
# 主程式
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    # 從環境變數讀取設定
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))

    print(f"\n🚀 啟動 Skills Management API v2.0")
    print(f"   Host: {host}")
    print(f"   Port: {port}")
    print(f"   Docs: http://{host}:{port}/docs")
    print()

    uvicorn.run(app, host=host, port=port)
