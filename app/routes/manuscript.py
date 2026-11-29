"""Manuscript, Reference, and Multi-Domain Management Routes."""

import re
import json
from pathlib import Path
from flask import Blueprint, jsonify, request
import config
from app.services.project_storage import ProjectStorage, BUILTIN_DOMAINS
from app.services.table_service import TableService

manuscript_bp = Blueprint("manuscript", __name__)

DOMAINS_DIR = config.DATA_DIR / "domains"
ACTIVE_DOMAIN_FILE = config.STORAGE_DIR / "active_domain.txt"
MANUSCRIPT_FILE = config.STORAGE_DIR / "active_manuscript.json"
REFERENCES_FILE = config.STORAGE_DIR / "active_references.json"
AVAILABLE_DOMAINS = BUILTIN_DOMAINS


def get_all_domains():
    return ProjectStorage.get_all_domains()


def get_current_domain_id():
    return ProjectStorage.get_active_domain_id()


def set_current_domain_id(domain_id: str):
    ProjectStorage.set_active_domain_id(domain_id)


def get_current_manuscript():
    return ProjectStorage.get_manuscript()


def get_current_references():
    return ProjectStorage.get_references()


@manuscript_bp.route("/api/domains", methods=["GET"])
def list_domains():
    all_domains = ProjectStorage.get_all_domains()
    current_id = ProjectStorage.get_active_domain_id()
    return jsonify({
        "current_domain": current_id,
        "domains": all_domains
    })


@manuscript_bp.route("/api/domain/switch", methods=["POST"])
def switch_domain():
    payload = request.get_json() or {}
    domain_id = payload.get("domain_id", "medical")
    all_domains = ProjectStorage.get_all_domains()
    target_meta = next((d for d in all_domains if d["id"] == domain_id), None)
    if not target_meta:
        return jsonify({"error": f"Unknown domain: {domain_id}"}), 400

    ProjectStorage.set_active_domain_id(domain_id)
    doc = ProjectStorage.get_manuscript(domain_id)
    refs = ProjectStorage.get_references(domain_id)
    tables = ProjectStorage.get_tables(domain_id)
    figures = ProjectStorage.get_figures(domain_id)

    # Maintain legacy shared files for backward compatibility with export
    try:
        with open(MANUSCRIPT_FILE, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
        with open(REFERENCES_FILE, "w", encoding="utf-8") as f:
            json.dump(refs, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    return jsonify({
        "status": "switched",
        "domain": target_meta,
        "manuscript": doc,
        "references": refs,
        "tables": tables,
        "figures": figures
    })


@manuscript_bp.route("/api/manuscript", methods=["GET"])
def get_manuscript():
    data = ProjectStorage.get_manuscript()
    return jsonify(data)


@manuscript_bp.route("/api/manuscript/save", methods=["POST"])
def save_manuscript():
    payload = request.get_json() or {}
    sections = payload.get("sections")
    if not sections:
        return jsonify({"error": "No sections provided"}), 400

    doc = ProjectStorage.get_manuscript()
    doc["sections"] = sections
    if "title" in payload:
        doc["title"] = payload["title"]
    if "title_ja" in payload:
        doc["title_ja"] = payload["title_ja"]
    if "annotations" in payload:
        doc["annotations"] = payload["annotations"]

    ProjectStorage.save_manuscript(doc)

    # Legacy copy for export
    try:
        with open(MANUSCRIPT_FILE, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    from app.routes.audit import record_audit_entry
    ann_count = len(doc.get("annotations", []))
    record_audit_entry("原稿保存 (Save Manuscript)", f"セクション数: {len(sections)}, 登録校正マーキング: {ann_count}件", user="author")

    return jsonify({"status": "saved", "message": "原稿が正常に保存されました。"})


@manuscript_bp.route("/api/references", methods=["GET"])
def get_references():
    refs = ProjectStorage.get_references()
    return jsonify(refs)


@manuscript_bp.route("/api/references/add", methods=["POST"])
def add_reference():
    """Adds a single reference item to active project library."""
    item = request.get_json() or {}
    if not item or not (item.get("title") or item.get("doi") or item.get("pmid")):
        return jsonify({"error": "有効な文献情報（タイトル、DOI、PMIDのいずれか）が必要です。"}), 400

    domain_id = ProjectStorage.get_active_domain_id()
    current_refs = ProjectStorage.get_references(domain_id)

    # Check for duplicate by DOI or PMID or Title
    target_doi = (item.get("doi") or "").strip().lower()
    target_pmid = str(item.get("pmid") or "").strip()
    target_title = (item.get("title") or "").strip().lower()

    duplicate = None
    for r in current_refs:
        r_doi = (r.get("doi") or "").strip().lower()
        r_pmid = str(r.get("pmid") or "").strip()
        r_title = (r.get("title") or "").strip().lower()

        if target_doi and r_doi == target_doi:
            duplicate = r
            break
        if target_pmid and r_pmid == target_pmid:
            duplicate = r
            break
        if target_title and r_title == target_title:
            duplicate = r
            break

    if duplicate:
        return jsonify({
            "status": "exists",
            "message": f"この文献は既にライブラリに登録されています（ID: {duplicate.get('id', '?')}）",
            "reference": duplicate,
            "total_references": len(current_refs)
        }), 200

    # Assign new ID
    max_id = max([r.get("id", 0) for r in current_refs if isinstance(r.get("id"), int)], default=0)
    new_ref = dict(item)
    new_ref["id"] = max_id + 1

    current_refs.append(new_ref)
    ProjectStorage.save_references(current_refs, domain_id)

    # Legacy copy for export
    try:
        with open(REFERENCES_FILE, "w", encoding="utf-8") as f:
            json.dump(current_refs, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    from app.routes.audit import record_audit_entry
    ref_title = new_ref.get("title", "")
    record_audit_entry("📚 文献追加 (Add Reference)", f"タイトル: {ref_title[:50]} (ID: {new_ref['id']})", user="author")

    return jsonify({
        "status": "success",
        "message": f"文献「{ref_title}」を正常にライブラリへ追加しました。",
        "reference": new_ref,
        "total_references": len(current_refs)
    }), 201


@manuscript_bp.route("/api/manuscript/reset_sample", methods=["POST"])
def reset_to_sample():
    """Resets active manuscript and references to current domain's pristine defaults."""
    domain_id = ProjectStorage.get_active_domain_id()
    if domain_id == "custom":
        # Purge custom imported project and revert back to medical default
        custom_dir = ProjectStorage.get_project_dir("custom")
        if custom_dir.exists():
            import shutil
            shutil.rmtree(custom_dir, ignore_errors=True)
        ProjectStorage.set_active_domain_id("medical")
        domain_id = "medical"

    p_dir = ProjectStorage.get_project_dir(domain_id)
    source_dir = DOMAINS_DIR / domain_id
    if (source_dir / "manuscript.json").exists():
        import shutil
        shutil.copy(source_dir / "manuscript.json", p_dir / "manuscript.json")
    if (source_dir / "references.json").exists():
        import shutil
        shutil.copy(source_dir / "references.json", p_dir / "references.json")

    doc = ProjectStorage.get_manuscript(domain_id)
    refs = ProjectStorage.get_references(domain_id)

    return jsonify({"status": "reset", "message": f"{domain_id} の初期デモデータを復元しました。", "manuscript": doc, "references": refs})


@manuscript_bp.route("/api/manuscript/text_mining", methods=["GET"])
def get_text_mining_analysis():
    """Performs deep text mining, readability assessment, and unanchored claims audit."""
    from app.services.text_mining_service import TextMiningService
    doc = ProjectStorage.get_manuscript()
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
        tables = parsed.get("tables", [])

        if apply_immediately:
            ProjectStorage.save_custom_project(filename, doc, refs, tables=tables)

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


@manuscript_bp.route("/api/manuscript/swap-assets", methods=["POST"])
def swap_assets():
    """Swaps any two registered tables or figures across titles, in-text citations, anchors, and metadata."""
    data = request.get_json() or {}
    asset_type = (data.get("asset_type") or "table").lower()
    item_a = int(data.get("item_a", data.get("table_a", 1)))
    item_b = int(data.get("item_b", data.get("table_b", 2)))
    swap_positions = bool(data.get("swap_positions", False))
    domain_id = ProjectStorage.get_active_domain_id()

    if item_a == item_b:
        return jsonify({"error": "入替元と入替先には異なる番号を指定してください。"}), 400

    curr_manuscript = get_current_manuscript()
    if not curr_manuscript:
        return jsonify({"error": "原稿データが見つかりません。"}), 404

    tables = ProjectStorage.get_tables(domain_id)
    figures = ProjectStorage.get_figures(domain_id)

    if asset_type == "figure":
        from app.services.figure_service import FigureService
        updated = FigureService.swap_manuscript_figures(
            curr_manuscript,
            fig_a=item_a,
            fig_b=item_b,
            swap_positions=swap_positions
        )
        ProjectStorage.save_manuscript(updated, domain_id)

        # Legacy active copy for export compatibility
        try:
            with open(MANUSCRIPT_FILE, "w", encoding="utf-8") as f:
                json.dump(updated, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

        # Swap metadata in ProjectStorage figures
        f_a = next((f for f in figures if f.get("number") == f"Figure {item_a}"), None)
        f_b = next((f for f in figures if f.get("number") == f"Figure {item_b}"), None)
        if f_a and f_b:
            f_a["number"], f_b["number"] = f"Figure {item_b}", f"Figure {item_a}"
            if f_a.get("title"):
                f_a["title"] = re.sub(rf'^Figure\s+{item_a}\.', f'Figure {item_b}.', f_a["title"])
            if f_b.get("title"):
                f_b["title"] = re.sub(rf'^Figure\s+{item_b}\.', f'Figure {item_a}.', f_b["title"])
            figures.sort(key=lambda x: int(re.search(r'\d+', x.get("number", "0")).group(0)) if re.search(r'\d+', x.get("number", "0")) else 999)
            ProjectStorage.save_figures(figures, domain_id)

        from app.routes.audit import record_audit_entry
        record_audit_entry(
            "図番号・参照相互スワップ (Swap Figure References)",
            f"Figure {item_a} と Figure {item_b} の見出し・本文言及・アンカーを相互入替しました。",
            user="author"
        )

        return jsonify({
            "status": "success",
            "message": f"Figure {item_a} と Figure {item_b} を完全に入れ替えました（本文言及・見出し・アンカーも連動更新）。",
            "asset_type": "figure",
            "item_a": item_a,
            "item_b": item_b,
            "manuscript": updated,
            "figures": figures,
            "tables": tables
        })

    else:
        updated = TableService.swap_manuscript_tables(
            curr_manuscript,
            table_a=item_a,
            table_b=item_b,
            swap_positions=swap_positions
        )
        ProjectStorage.save_manuscript(updated, domain_id)

        # Legacy active copy for export compatibility
        try:
            with open(MANUSCRIPT_FILE, "w", encoding="utf-8") as f:
                json.dump(updated, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

        # Swap metadata in ProjectStorage tables
        t_a = next((t for t in tables if t.get("number") == f"Table {item_a}" or (t.get("title") or "").startswith(f"Table {item_a}.")), None)
        t_b = next((t for t in tables if t.get("number") == f"Table {item_b}" or (t.get("title") or "").startswith(f"Table {item_b}.")), None)
        if t_a and t_b:
            t_a["number"], t_b["number"] = f"Table {item_b}", f"Table {item_a}"
            t_a["title"] = re.sub(rf'^Table\s+{item_a}\.', f'Table {item_b}.', t_a.get("title", ""))
            t_b["title"] = re.sub(rf'^Table\s+{item_b}\.', f'Table {item_a}.', t_b.get("title", ""))
            if t_a.get("markdown"):
                t_a["markdown"] = re.sub(rf'\*\*Table\s+{item_a}\.', f'**Table {item_b}.', t_a["markdown"])
            if t_b.get("markdown"):
                t_b["markdown"] = re.sub(rf'\*\*Table\s+{item_b}\.', f'**Table {item_a}.', t_b["markdown"])
            tables.sort(key=lambda x: int(re.search(r'\d+', x.get("number", "0")).group(0)) if re.search(r'\d+', x.get("number", "0")) else 999)
            ProjectStorage.save_tables(tables, domain_id)

        from app.routes.audit import record_audit_entry
        record_audit_entry(
            "表番号・参照相互スワップ (Swap Table References)",
            f"Table {item_a} と Table {item_b} の表見出し・本文言及・アンカーを相互入替しました。",
            user="author"
        )

        return jsonify({
            "status": "success",
            "message": f"Table {item_a} と Table {item_b} を完全に入れ替えました（本文言及・表見出しも連動更新）。",
            "asset_type": "table",
            "item_a": item_a,
            "item_b": item_b,
            "manuscript": updated,
            "tables": tables,
            "figures": figures
        })


@manuscript_bp.route("/api/manuscript/swap-tables", methods=["POST"])
def swap_tables():
    """Backwards-compatible wrapper calling swap_assets for tables."""
    return swap_assets()

