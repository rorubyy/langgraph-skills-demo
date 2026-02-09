"""
Pydantic 模型定義
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class SkillBase(BaseModel):
    """Skill 基礎模型"""
    name: str = Field(..., description="Skill 名稱")
    description: Optional[str] = Field(None, description="Skill 描述")


class SkillCreate(SkillBase):
    """建立 Skill 的請求模型"""
    pass


class SkillUpdate(BaseModel):
    """更新 Skill 的請求模型"""
    name: Optional[str] = Field(None, description="新的 Skill 名稱")
    description: Optional[str] = Field(None, description="新的描述")
    content: Optional[str] = Field(None, description="SKILL.md 的新內容")


class SkillFile(BaseModel):
    """Skill 檔案資訊"""
    path: str = Field(..., description="檔案路徑")
    content: str = Field(..., description="檔案內容")
    created_at: str = Field(..., description="建立時間")
    modified_at: str = Field(..., description="修改時間")


class SkillResponse(SkillBase):
    """Skill 回應模型"""
    files: List[SkillFile] = Field(default_factory=list, description="Skill 相關檔案")
    created_at: Optional[str] = None
    modified_at: Optional[str] = None

    class Config:
        from_attributes = True


class SkillListItem(BaseModel):
    """Skill 列表項目"""
    name: str
    description: Optional[str] = None
    file_count: int = Field(default=0, description="檔案數量")
    created_at: Optional[str] = None
    modified_at: Optional[str] = None


class SkillListResponse(BaseModel):
    """Skill 列表回應"""
    total: int = Field(..., description="總數")
    skills: List[SkillListItem] = Field(..., description="Skill 列表")


class MessageResponse(BaseModel):
    """通用訊息回應"""
    message: str
    detail: Optional[dict] = None


# ============================================================================
# Skills Library 相關模型（匹配 skills_library 表）
# ============================================================================

class SkillLibraryFile(BaseModel):
    """Skills Library 中的單一文件"""
    id: int
    skill_name: str
    key: str  # 文件路徑，例如: /skills/base/create-diary-entry/SKILL.md
    value: Dict[str, Any]  # JSONB 值: {"content": [...], "created_at": "...", "modified_at": "..."}
    description: Optional[str] = None
    file_type: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SkillLibraryItem(BaseModel):
    """Skills Library 列表項目（摘要）"""
    skill_name: str
    description: Optional[str] = None
    file_count: int = Field(default=0, description="檔案數量")
    files: List[str] = Field(default_factory=list, description="文件路徑列表")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class SkillLibraryDetail(BaseModel):
    """Skills Library 詳細資訊（包含所有文件）"""
    skill_name: str
    description: Optional[str] = None
    files: List[SkillLibraryFile] = Field(default_factory=list, description="所有文件")
    file_count: int = Field(default=0, description="檔案數量")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class SkillLibraryListResponse(BaseModel):
    """Skills Library 列表回應"""
    total: int = Field(..., description="總 Skills 數量")
    skills: List[SkillLibraryItem] = Field(..., description="Skills 列表")


class SkillEnableRequest(BaseModel):
    """啟用 Skill 的請求"""
    assistant_id: str = Field(..., description="Assistant ID")
    skill_name: str = Field(..., description="要啟用的 Skill 名稱")


class SkillEnableResponse(BaseModel):
    """啟用 Skill 的回應"""
    message: str
    assistant_id: str
    skill_name: str
    files_copied: int = Field(..., description="複製的檔案數量")
    namespace: str = Field(..., description="目標 namespace")


class SkillToggleResponse(BaseModel):
    """啟用/停用 Skill 的回應（無 assistant_id，直接放 filesystem）"""
    message: str
    skill_name: str
    files_copied: int = Field(..., description="複製/刪除的檔案數量")
    namespace: str = Field(default="filesystem", description="目標 namespace")
