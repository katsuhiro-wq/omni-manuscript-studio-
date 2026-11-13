"""Project-Isolated Storage Manager for OmniManuscript Studio (OMS).
Provides complete sandboxed isolation for manuscripts, references, and figures per domain/project.
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional
import config

PROJECTS_DIR = config.STORAGE_DIR / "projects"
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)

ACTIVE_DOMAIN_FILE = config.STORAGE_DIR / "active_domain.txt"
DOMAINS_SOURCE_DIR = config.DATA_DIR / "domains"

BUILTIN_DOMAINS = [
    {
        "id": "medical",
        "name": "🩺 医療・臨床AI",
        "subtitle": "シャント音響解析＆狭窄予測（TRIPODガイドライン照合）",
        "description": "臨床予測モデルの透明性とエビデンス照合。数値・期間の誤引用やガイドライン違反を監査。"
    },
    {
        "id": "ai_ml",
        "name": "🤖 AI・機械学習",
        "subtitle": "マルチモーダル推論＆SOTAベンチマークスコア照合",
        "description": "NeurIPS/ICML等のAI論文におけるベンチマーク（DocVQA等）のスコア改ざん・プロンプト条件の不一致を監査。"
    },
    {
        "id": "legal",
        "name": "⚖️ 法務・特許",
        "subtitle": "生成AI学習とフェアユース判例・知財コンプライアンス",
        "description": "準備書面や特許明細書における架空判例（ハルシネーション）や判示趣旨の歪曲引用を防止。"
    }
]


class ProjectStorage:
    """Manages independent filesystem workspaces for each manuscript domain/project."""

    @classmethod
    def get_project_dir(cls, domain_id: str) -> Path:
        """Returns the isolated workspace directory for a project, creating/initializing it if needed."""
        import re
        if not domain_id or not re.match(r'^[a-zA-Z0-9_-]+$', str(domain_id)):
            raise ValueError(f"Invalid domain_id: {domain_id}")

        p_dir = PROJECTS_DIR / domain_id
        if not p_dir.exists():
            p_dir.mkdir(parents=True, exist_ok=True)
            (p_dir / "uploads").mkdir(parents=True, exist_ok=True)

            # Initialize built-in domains from source seed
            source_dir = DOMAINS_SOURCE_DIR / domain_id
            if (source_dir / "manuscript.json").exists():
                shutil.copy(source_dir / "manuscript.json", p_dir / "manuscript.json")
            elif (config.DATA_DIR / "sample_manuscript.json").exists():
                shutil.copy(config.DATA_DIR / "sample_manuscript.json", p_dir / "manuscript.json")

            if (source_dir / "references.json").exists():
                shutil.copy(source_dir / "references.json", p_dir / "references.json")
            elif (config.DATA_DIR / "references" / "sample_library.json").exists():
                shutil.copy(config.DATA_DIR / "references" / "sample_library.json", p_dir / "references.json")

            if not (p_dir / "figures.json").exists():
                with open(p_dir / "figures.json", "w", encoding="utf-8") as f:
                    json.dump([], f)

            if not (p_dir / "tables.json").exists():
                from app.services.table_service import TableService
                default_tables = TableService.get_default_tables(domain_id)
                with open(p_dir / "tables.json", "w", encoding="utf-8") as f:
                    json.dump(default_tables, f, ensure_ascii=False, indent=2)

        # Ensure subdirectories exist
        (p_dir / "uploads").mkdir(parents=True, exist_ok=True)
        return p_dir

    @classmethod
    def get_all_domains(cls) -> List[Dict[str, Any]]:
        """Returns all domains including custom imported projects."""
        domains = list(BUILTIN_DOMAINS)
        custom_dir = PROJECTS_DIR / "custom"
        if custom_dir.exists() and (custom_dir / "manuscript.json").exists():
            custom_name = "heart_disease_manuscript.md"
            meta_file = custom_dir / "meta.json"
            if meta_file.exists():
                try:
                    with open(meta_file, "r", encoding="utf-8") as f:
                        meta = json.load(f)
                        custom_name = meta.get("filename", custom_name)
                except Exception:
                    pass
            domains.insert(0, {
                "id": "custom",
                "name": f"📄 {custom_name}（インポート原稿）",
                "subtitle": "外部インポートされたカスタム論文原稿",
                "description": "ユーザーが読み込んだ作業中論文原稿。他のプリセットと自由に行き来可能。",
                "is_custom": True
            })
        return domains

    @classmethod
    def get_active_domain_id(cls) -> str:
        """Returns the currently active domain ID."""
        all_domains = cls.get_all_domains()
        if ACTIVE_DOMAIN_FILE.exists():
            try:
                with open(ACTIVE_DOMAIN_FILE, "r", encoding="utf-8") as f:
                    active = f.read().strip()
                    if any(d["id"] == active for d in all_domains):
                        return active
            except Exception:
                pass
        return all_domains[0]["id"] if all_domains else "medical"

    @classmethod
    def set_active_domain_id(cls, domain_id: str):
        """Sets the currently active domain ID."""
        with open(ACTIVE_DOMAIN_FILE, "w", encoding="utf-8") as f:
            f.write(domain_id)

    @classmethod
    def get_manuscript(cls, domain_id: Optional[str] = None) -> Dict[str, Any]:
        """Loads manuscript for specified or active domain."""
        did = domain_id or cls.get_active_domain_id()
        p_dir = cls.get_project_dir(did)
        m_file = p_dir / "manuscript.json"
        if m_file.exists():
            try:
                with open(m_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"title": "Untitled", "sections": []}

    @classmethod
    def save_manuscript(cls, doc: Dict[str, Any], domain_id: Optional[str] = None):
        """Saves manuscript to specified or active domain."""
        did = domain_id or cls.get_active_domain_id()
        p_dir = cls.get_project_dir(did)
        with open(p_dir / "manuscript.json", "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)

    @classmethod
    def get_references(cls, domain_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Loads references for specified or active domain."""
        did = domain_id or cls.get_active_domain_id()
        p_dir = cls.get_project_dir(did)
        r_file = p_dir / "references.json"
        if r_file.exists():
            try:
                with open(r_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    @classmethod
    def save_references(cls, refs: List[Dict[str, Any]], domain_id: Optional[str] = None):
        """Saves references to specified or active domain."""
        did = domain_id or cls.get_active_domain_id()
        p_dir = cls.get_project_dir(did)
        with open(p_dir / "references.json", "w", encoding="utf-8") as f:
            json.dump(refs, f, ensure_ascii=False, indent=2)

    @classmethod
    def get_figures(cls, domain_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Loads figures list for specified or active domain."""
        did = domain_id or cls.get_active_domain_id()
        p_dir = cls.get_project_dir(did)
        f_file = p_dir / "figures.json"
        if f_file.exists():
            try:
                with open(f_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    @classmethod
    def save_figures(cls, figures: List[Dict[str, Any]], domain_id: Optional[str] = None):
        """Saves figures list for specified or active domain."""
        did = domain_id or cls.get_active_domain_id()
        p_dir = cls.get_project_dir(did)
        with open(p_dir / "figures.json", "w", encoding="utf-8") as f:
            json.dump(figures, f, ensure_ascii=False, indent=2)

    @classmethod
    def get_tables(cls, domain_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Loads tables list for specified or active domain, initializing with domain defaults if missing."""
        did = domain_id or cls.get_active_domain_id()
        p_dir = cls.get_project_dir(did)
        t_file = p_dir / "tables.json"
        if t_file.exists():
            try:
                with open(t_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        from app.services.table_service import TableService
        default_tables = TableService.get_default_tables(did)
        cls.save_tables(default_tables, did)
        return default_tables

    @classmethod
    def save_tables(cls, tables: List[Dict[str, Any]], domain_id: Optional[str] = None):
        """Saves tables list for specified or active domain."""
        did = domain_id or cls.get_active_domain_id()
        p_dir = cls.get_project_dir(did)
        with open(p_dir / "tables.json", "w", encoding="utf-8") as f:
            json.dump(tables, f, ensure_ascii=False, indent=2)

    @classmethod
    def get_uploads_dir(cls, domain_id: Optional[str] = None) -> Path:
        """Returns the isolated uploads directory for a domain."""
        did = domain_id or cls.get_active_domain_id()
        p_dir = cls.get_project_dir(did)
        up_dir = p_dir / "uploads"
        up_dir.mkdir(parents=True, exist_ok=True)
        return up_dir

    @classmethod
    def save_custom_project(cls, filename: str, doc: Dict[str, Any], refs: List[Dict[str, Any]], tables: Optional[List[Dict[str, Any]]] = None):
        """Saves imported external document into the custom project slot."""
        custom_dir = cls.get_project_dir("custom")
        doc["source_filename"] = filename
        doc["is_custom_import"] = True

        with open(custom_dir / "meta.json", "w", encoding="utf-8") as f:
            json.dump({"filename": filename, "title": doc.get("title", filename)}, f, ensure_ascii=False, indent=2)

        with open(custom_dir / "manuscript.json", "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)

        if refs:
            with open(custom_dir / "references.json", "w", encoding="utf-8") as f:
                json.dump(refs, f, ensure_ascii=False, indent=2)

        if tables:
            with open(custom_dir / "tables.json", "w", encoding="utf-8") as f:
                json.dump(tables, f, ensure_ascii=False, indent=2)
        elif not (custom_dir / "tables.json").exists():
            from app.services.table_service import TableService
            default_tables = TableService.get_default_tables("custom")
            with open(custom_dir / "tables.json", "w", encoding="utf-8") as f:
                json.dump(default_tables, f, ensure_ascii=False, indent=2)

        cls.set_active_domain_id("custom")

        # Synchronize legacy active files immediately for instant availability across export & tools
        try:
            with open(config.STORAGE_DIR / "active_manuscript.json", "w", encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False, indent=2)
            if refs:
                with open(config.STORAGE_DIR / "active_references.json", "w", encoding="utf-8") as f:
                    json.dump(refs, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
