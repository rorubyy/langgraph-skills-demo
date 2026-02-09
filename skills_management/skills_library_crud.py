"""
Skills Library CRUD 操作

使用 PostgreSQL 直接操作 skills_library 表
"""

import zipfile
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
import psycopg2
from psycopg2.extras import RealDictCursor, Json
from langgraph.store.postgres import PostgresStore

from .models import (
    SkillLibraryItem,
    SkillLibraryDetail,
    SkillLibraryFile,
)


def _extract_description(content_lines: list) -> Optional[str]:
    """從 SKILL.md 內容提取 description，支持 YAML front matter 和 Markdown 標題兩種格式"""
    if not content_lines:
        return None

    # YAML front matter 格式: --- \n description: xxx \n ---
    if content_lines[0].strip() == "---":
        for line in content_lines[1:]:
            stripped = line.strip()
            if stripped == "---":
                break
            if stripped.startswith("description:"):
                return stripped[len("description:"):].strip()
        return None

    # Markdown 標題格式: # xxx
    first_line = content_lines[0].strip()
    return first_line.lstrip('#').strip() or None


class SkillsLibraryManager:
    """Skills Library 管理器（操作 skills_library 表）"""

    def __init__(self, db_conn_string: str, store: PostgresStore):
        """
        初始化

        Args:
            db_conn_string: PostgreSQL 連接字符串
            store: PostgresStore 實例（用於複製到 Assistant namespace）
        """
        self.db_conn_string = db_conn_string
        self.store = store

    def _get_connection(self):
        """獲取資料庫連接"""
        return psycopg2.connect(self.db_conn_string)

    def create_skill_from_zip(
        self,
        zip_file: bytes,
        skill_name_override: Optional[str] = None
    ) -> SkillLibraryDetail:
        """
        從 ZIP 文件創建 Skill 並存入 skills_library 表

        ZIP 結構：
        skill_name/
        ├── SKILL.md
        └── references/
            └── *.py

        Args:
            zip_file: ZIP 文件的 bytes
            skill_name_override: 覆蓋 skill 名稱

        Returns:
            創建的 Skill 詳細資訊
        """
        now = datetime.now(timezone.utc).isoformat()

        with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp_file:
            tmp_file.write(zip_file)
            tmp_path = tmp_file.name

        try:
            with zipfile.ZipFile(tmp_path, 'r') as zf:
                # 找到根目錄
                root_dirs = set()
                for name in zf.namelist():
                    if "/" in name:
                        root_dirs.add(name.split("/")[0])

                if len(root_dirs) == 0:
                    raise ValueError("ZIP 文件必須包含一個根目錄（skill_name/）")
                if len(root_dirs) > 1:
                    raise ValueError(f"ZIP 文件只能包含一個根目錄，但找到了 {len(root_dirs)} 個")

                skill_name = skill_name_override or list(root_dirs)[0]
                root_dir = list(root_dirs)[0]

                # 檢查 SKILL.md 是否存在
                skill_md_path = f"{root_dir}/SKILL.md"
                if skill_md_path not in zf.namelist():
                    raise ValueError(f"找不到 {skill_md_path}")

                # 讀取所有文件並插入到 skills_library 表
                files_created = []
                description = None

                with self._get_connection() as conn:
                    with conn.cursor() as cur:
                        for file_info in zf.filelist:
                            if file_info.is_dir():
                                continue

                            # 讀取文件內容
                            with zf.open(file_info.filename) as f:
                                content_text = f.read().decode('utf-8')

                            # 計算相對路徑
                            rel_path = file_info.filename[len(root_dir)+1:]
                            if not rel_path:
                                continue

                            # 構建 key（完整路徑）
                            key = f"/skills/base/{skill_name}/{rel_path}"

                            # 構建 value（匹配 PostgresStore 格式）
                            content_lines = content_text.splitlines()
                            value = {
                                "content": content_lines,
                                "created_at": now,
                                "modified_at": now,
                            }

                            file_type = None
                            if rel_path == "SKILL.md":
                                file_type = "skill_md"
                                description = _extract_description(content_lines)

                            elif rel_path.startswith("references/"):
                                file_type = "reference"

                            # 插入到 skills_library 表
                            cur.execute(
                                """
                                INSERT INTO skills_library
                                (skill_name, key, value, description, file_type)
                                VALUES (%s, %s, %s, %s, %s)
                                ON CONFLICT (key) DO UPDATE
                                SET value = EXCLUDED.value,
                                    description = EXCLUDED.description,
                                    updated_at = NOW()
                                RETURNING id
                                """,
                                (skill_name, key, Json(value), description, file_type)
                            )

                            file_id = cur.fetchone()[0]

                            files_created.append(SkillLibraryFile(
                                id=file_id,
                                skill_name=skill_name,
                                key=key,
                                value=value,
                                description=description,
                                file_type=file_type,
                                created_at=datetime.now(timezone.utc),
                                updated_at=datetime.now(timezone.utc)
                            ))

                        conn.commit()

                return SkillLibraryDetail(
                    skill_name=skill_name,
                    description=description,
                    files=files_created,
                    file_count=len(files_created),
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc)
                )

        finally:
            Path(tmp_path).unlink(missing_ok=True)

    def list_skills(self) -> List[SkillLibraryItem]:
        """
        列出所有 Skills（從 skills_summary 視圖）

        Returns:
            Skills 列表
        """
        with self._get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT *
                    FROM skills_summary
                    ORDER BY skill_name
                    """
                )

                results = cur.fetchall()

                return [
                    SkillLibraryItem(
                        skill_name=row['skill_name'],
                        description=row['description'],
                        file_count=row['file_count'],
                        files=row['files'],
                        created_at=row['created_at'],
                        updated_at=row['updated_at']
                    )
                    for row in results
                ]

    def get_skill(self, skill_name: str) -> Optional[SkillLibraryDetail]:
        """
        獲取單個 Skill 的詳細資訊

        Args:
            skill_name: Skill 名稱

        Returns:
            Skill 詳細資訊，如果不存在則返回 None
        """
        with self._get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT *
                    FROM skills_library
                    WHERE skill_name = %s
                    ORDER BY key
                    """,
                    (skill_name,)
                )

                results = cur.fetchall()

                if not results:
                    return None

                files = [
                    SkillLibraryFile(
                        id=row['id'],
                        skill_name=row['skill_name'],
                        key=row['key'],
                        value=row['value'],
                        description=row['description'],
                        file_type=row['file_type'],
                        created_at=row['created_at'],
                        updated_at=row['updated_at']
                    )
                    for row in results
                ]

                # 從 SKILL.md 提取 description
                description = None
                for file in files:
                    if file.file_type == "skill_md":
                        description = file.description
                        break

                return SkillLibraryDetail(
                    skill_name=skill_name,
                    description=description,
                    files=files,
                    file_count=len(files),
                    created_at=min(f.created_at for f in files),
                    updated_at=max(f.updated_at for f in files)
                )

    def update_skill_file(
        self,
        skill_name: str,
        file_path: str,
        new_content: str
    ) -> bool:
        """
        更新 Skill 的單個文件

        Args:
            skill_name: Skill 名稱
            file_path: 文件路徑（相對於 skill，例如 "SKILL.md"）
            new_content: 新內容

        Returns:
            是否成功更新
        """
        key = f"/skills/base/{skill_name}/{file_path}"
        now = datetime.now(timezone.utc).isoformat()

        content_lines = new_content.splitlines()
        value = {
            "content": content_lines,
            "modified_at": now,
        }

        # 提取 description
        description = _extract_description(content_lines) if file_path == "SKILL.md" else None

        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE skills_library
                    SET value = value || %s::jsonb,
                        description = COALESCE(%s, description),
                        updated_at = NOW()
                    WHERE skill_name = %s AND key = %s
                    """,
                    (Json(value), description, skill_name, key)
                )

                conn.commit()
                return cur.rowcount > 0

    def delete_skill(self, skill_name: str) -> bool:
        """
        刪除 Skill（刪除所有相關文件）

        Args:
            skill_name: Skill 名稱

        Returns:
            是否成功刪除
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE FROM skills_library
                    WHERE skill_name = %s
                    """,
                    (skill_name,)
                )

                conn.commit()
                return cur.rowcount > 0

    def enable_skill(self, skill_name: str) -> int:
        """
        啟用 Skill（複製到 filesystem namespace，無 assistant_id）

        Args:
            skill_name: Skill 名稱

        Returns:
            複製的文件數量
        """
        skill = self.get_skill(skill_name)
        if not skill:
            raise ValueError(f"Skill not found: {skill_name}")

        count = 0
        for file in skill.files:
            self.store.put(
                namespace=("filesystem",),
                key=file.key,
                value=file.value
            )
            count += 1

        return count

    def disable_skill(self, skill_name: str) -> int:
        """
        停用 Skill（從 filesystem namespace 刪除，無 assistant_id）

        Args:
            skill_name: Skill 名稱

        Returns:
            刪除的文件數量
        """
        search_results = self.store.search(("filesystem",))

        count = 0
        for item in search_results:
            if item.key.startswith(f"/skills/base/{skill_name}/"):
                self.store.delete(("filesystem",), item.key)
                count += 1

        return count

    def enable_skill_for_assistant(
        self,
        skill_name: str,
        assistant_id: str
    ) -> int:
        """
        為 Assistant 啟用 Skill（從 skills_library 複製到 PostgresStore）

        Args:
            skill_name: Skill 名稱
            assistant_id: Assistant ID

        Returns:
            複製的文件數量
        """
        # 從 skills_library 讀取所有文件
        skill = self.get_skill(skill_name)
        if not skill:
            raise ValueError(f"Skill not found: {skill_name}")

        # 複製到 PostgresStore
        count = 0
        for file in skill.files:
            self.store.put(
                namespace=(assistant_id, "filesystem"),
                key=file.key,
                value=file.value
            )
            count += 1

        return count

    def disable_skill_for_assistant(
        self,
        skill_name: str,
        assistant_id: str
    ) -> int:
        """
        為 Assistant 停用 Skill（從 PostgresStore 刪除）

        Args:
            skill_name: Skill 名稱
            assistant_id: Assistant ID

        Returns:
            刪除的文件數量
        """
        # 查找所有相關文件
        search_results = self.store.search((assistant_id, "filesystem"))

        count = 0
        for item in search_results:
            # 檢查 key 是否屬於這個 skill
            if item.key.startswith(f"/skills/base/{skill_name}/"):
                self.store.delete((assistant_id, "filesystem"), item.key)
                count += 1

        return count
