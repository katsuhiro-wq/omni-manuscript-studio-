"""Manuscript, Reference, and Multi-Domain Management Routes."""

import json
import shutil
from pathlib import Path
from flask import Blueprint, jsonify, request
import config

manuscript_bp = Blueprint("manuscript", __name__)

DOMAINS_DIR = config.DATA_DIR / "domains"
ACTIVE_DOMAIN_FILE = config.STORAGE_DIR / "active_domain.txt"
MANUSCRIPT_FILE = config.STORAGE_DIR / "active_manuscript.json"
REFERENCES_FILE = config.STORAGE_DIR / "active_references.json"
CUSTOM_MANUSCRIPT_FILE = config.STORAGE_DIR / "custom_manuscript.json"
CUSTOM_REFERENCES_FILE = config.STORAGE_DIR / "custom_references.json"
CUSTOM_META_FILE = config.STORAGE_DIR / "custom_meta.json"

AVAILABLE_DOMAINS = [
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

def get_all_domains():
    """Returns available domains including any user-imported custom manuscript."""
    domains = list(AVAILABLE_DOMAINS)
    if CUSTOM_MANUSCRIPT_FILE.exists():
        custom_name = "heart_disease_manuscript.md"
        if CUSTOM_META_FILE.exists():
            try:
                with open(CUSTOM_META_FILE, "r", encoding="utf-8") as f:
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

def get_current_domain_id():
    all_domains = get_all_domains()
    if ACTIVE_DOMAIN_FILE.exists():
        try:
            with open(ACTIVE_DOMAIN_FILE, "r", encoding="utf-8") as f:
                d = f.read().strip()
                if any(x["id"] == d for x in all_domains):
                    return d
        except Exception:
            pass
    return all_domains[0]["id"] if all_domains else "medical"

def set_current_domain_id(domain_id: str):
    with open(ACTIVE_DOMAIN_FILE, "w", encoding="utf-8") as f:
        f.write(domain_id)

def get_current_manuscript():
    domain_id = get_current_domain_id()
    if domain_id == "custom" and CUSTOM_MANUSCRIPT_FILE.exists():
        try:
            with open(CUSTOM_MANUSCRIPT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    if MANUSCRIPT_FILE.exists():
        try:
            with open(MANUSCRIPT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    domain_file = DOMAINS_DIR / domain_id / "manuscript.json"
    if domain_file.exists():
        with open(domain_file, "r", encoding="utf-8") as f:
            return json.load(f)
    with open(config.DATA_DIR / "sample_manuscript.json", "r", encoding="utf-8") as f:
        return json.load(f)

def get_current_references():
    domain_id = get_current_domain_id()
    if domain_id == "custom" and CUSTOM_REFERENCES_FILE.exists():
        try:
            with open(CUSTOM_REFERENCES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    if REFERENCES_FILE.exists():
        try:
            with open(REFERENCES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    domain_file = DOMAINS_DIR / domain_id / "references.json"
    if domain_file.exists():
        with open(domain_file, "r", encoding="utf-8") as f:
            return json.load(f)
    with open(config.DATA_DIR / "references" / "sample_library.json", "r", encoding="utf-8") as f:
        return json.load(f)

@manuscript_bp.route("/api/domains", methods=["GET"])
def list_domains():
    all_domains = get_all_domains()
    current_id = get_current_domain_id()
    return jsonify({
        "current_domain": current_id,
        "domains": all_domains
    })

@manuscript_bp.route("/api/domain/switch", methods=["POST"])
def switch_domain():
    payload = request.get_json() or {}
    domain_id = payload.get("domain_id", "medical")
    all_domains = get_all_domains()
    target_meta = next((d for d in all_domains if d["id"] == domain_id), None)
    if not target_meta:
        return jsonify({"error": f"Unknown domain: {domain_id}"}), 400
        
    set_current_domain_id(domain_id)
    
    if domain_id == "custom":
        if CUSTOM_MANUSCRIPT_FILE.exists():
            shutil.copy(CUSTOM_MANUSCRIPT_FILE, MANUSCRIPT_FILE)
        if CUSTOM_REFERENCES_FILE.exists():
            shutil.copy(CUSTOM_REFERENCES_FILE, REFERENCES_FILE)
    else:
        # Copy fresh domain files into active storage
        domain_dir = DOMAINS_DIR / domain_id
        if (domain_dir / "manuscript.json").exists():
            shutil.copy(domain_dir / "manuscript.json", MANUSCRIPT_FILE)
        if (domain_dir / "references.json").exists():
            shutil.copy(domain_dir / "references.json", REFERENCES_FILE)

    doc = get_current_manuscript()
    refs = get_current_references()

    return jsonify({
        "status": "switched",
        "domain": target_meta,
        "manuscript": doc,
        "references": refs
    })

@manuscript_bp.route("/api/manuscript", methods=["GET"])
def get_manuscript():
    data = get_current_manuscript()
    return jsonify(data)

@manuscript_bp.route("/api/manuscript/save", methods=["POST"])
def save_manuscript():
    payload = request.get_json() or {}
    sections = payload.get("sections")
    if not sections:
        return jsonify({"error": "No sections provided"}), 400
        
    doc = get_current_manuscript()
    doc["sections"] = sections
    if "title" in payload:
        doc["title"] = payload["title"]
    if "title_ja" in payload:
        doc["title_ja"] = payload["title_ja"]
    if "annotations" in payload:
        doc["annotations"] = payload["annotations"]

    with open(MANUSCRIPT_FILE, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)

    from app.routes.audit import record_audit_entry
    ann_count = len(doc.get("annotations", []))
    record_audit_entry("原稿保存 (Save Manuscript)", f"セクション数: {len(sections)}, 登録校正マーキング: {ann_count}件", user="author")

    return jsonify({"status": "saved", "message": "原稿が正常に保存されました。"})

@manuscript_bp.route("/api/references", methods=["GET"])
def get_references():
    refs = get_current_references()
    return jsonify(refs)

@manuscript_bp.route("/api/manuscript/reset_sample", methods=["POST"])
def reset_to_sample():
    """Resets active manuscript and references to current domain's pristine defaults."""
    domain_id = get_current_domain_id()
    domain_dir = DOMAINS_DIR / domain_id
    if (domain_dir / "manuscript.json").exists():
        shutil.copy(domain_dir / "manuscript.json", MANUSCRIPT_FILE)
    if (domain_dir / "references.json").exists():
        shutil.copy(domain_dir / "references.json", REFERENCES_FILE)

    doc = get_current_manuscript()
    refs = get_current_references()

    return jsonify({"status": "reset", "message": f"{domain_id} の初期デモデータを復元しました。", "manuscript": doc, "references": refs})

@manuscript_bp.route("/api/manuscript/text_mining", methods=["GET"])
def get_text_mining_analysis():
    """Performs deep text mining, readability assessment, and unanchored claims audit."""
    from app.services.text_mining_service import TextMiningService
    doc = get_current_manuscript()
    analysis = TextMiningService.analyze_manuscript(doc)
    return jsonify(analysis)

@manuscript_bp.route("/api/manuscript/import", methods=["POST"])
def import_document():
    """Parses and imports external manuscript files (.oms, .json, .docx, .md, .txt) with zero-trust local isolation."""
    from app.services.import_service import ImportService
    from app.routes.audit import record_audit_entry

    if "file" not in request.files:
        return jsonify({"error": "アップロードされたファイルが見つかりません。"}), 400

    uploaded_file = request.files["file"]
    filename = uploaded_file.filename or ""
    content_bytes = uploaded_file.read()

    if not content_bytes:
        return jsonify({"error": "ファイルが空です。"}), 400

    ext = Path(filename).suffix.lower()
    apply_immediately = request.form.get("apply", "true").lower() in ("true", "1", "yes")

    try:
        if ext in (".oms", ".json"):
            parsed = ImportService.parse_oms_project(content_bytes)
        elif ext == ".docx":
            parsed = ImportService.parse_docx(content_bytes)
        elif ext in (".md", ".txt"):
            parsed = ImportService.parse_markdown(content_bytes)
        else:
            return jsonify({"error": f"未対応のファイル形式です ({ext})。対応形式: .oms, .docx, .md, .txt, .json"}), 400

        doc = parsed.get("manuscript", {})
        refs = parsed.get("references", [])
        doc["source_filename"] = filename
        doc["is_custom_import"] = True

        if apply_immediately:
            # Save to active storage and custom slots
            with open(MANUSCRIPT_FILE, "w", encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False, indent=2)
            with open(CUSTOM_MANUSCRIPT_FILE, "w", encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False, indent=2)

            if refs:
                with open(REFERENCES_FILE, "w", encoding="utf-8") as f:
                    json.dump(refs, f, ensure_ascii=False, indent=2)
                with open(CUSTOM_REFERENCES_FILE, "w", encoding="utf-8") as f:
                    json.dump(refs, f, ensure_ascii=False, indent=2)

            with open(CUSTOM_META_FILE, "w", encoding="utf-8") as f:
                json.dump({"filename": filename, "title": doc.get("title", filename)}, f, ensure_ascii=False, indent=2)

            set_current_domain_id("custom")

            sec_count = len(doc.get("sections", []))
            ref_count = len(refs)
            record_audit_entry(
                "外部資料インポート (Import External Document)",
                f"ファイル: {filename} ({ext}), セクション: {sec_count}件, 文献: {ref_count}件",
                user="author"
            )

        return jsonify({
            "status": "success",
            "message": f"{filename} を正常に読み込みました (セクション: {len(doc.get('sections', []))}件, 文献: {len(refs)}件)。",
            "filename": filename,
            "manuscript": doc,
            "references": refs,
            "applied": apply_immediately
        })

    except Exception as e:
        return jsonify({"error": f"ファイル解析エラー: {str(e)}"}), 500

