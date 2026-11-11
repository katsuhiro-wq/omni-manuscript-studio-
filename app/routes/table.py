"""Academic Table Generation and Numerical Cross-Audit API Endpoints."""

from flask import Blueprint, jsonify, request
from app.services.table_service import TableService
from app.routes.audit import record_audit_entry

table_bp = Blueprint("table", __name__)


@table_bp.route("/api/table/sample", methods=["GET"])
def get_sample_table():
    """Returns sample academic table CSV for the active domain."""
    domain = request.args.get("domain", "medical")
    sample = TableService.SAMPLE_TABLES.get(domain, TableService.SAMPLE_TABLES["medical"])
    return jsonify({
        "domain": domain,
        "sample": sample
    })


@table_bp.route("/api/table/process", methods=["POST"])
def process_table_endpoint():
    """Parses raw CSV and generates publication-grade 3-line tables (HTML/Markdown/LaTeX)."""
    payload = request.get_json() or {}
    csv_text = payload.get("csv", "").strip()
    caption = payload.get("caption", "Table 1")
    footnote = payload.get("footnote", "").strip()
    manuscript_text = payload.get("manuscript_text", "")

    if not csv_text:
        return jsonify({"error": "表データ（CSV）が入力されていません。"}), 400

    try:
        result = TableService.process_table(
            raw_csv=csv_text,
            caption=caption,
            manuscript_text=manuscript_text,
            footnote=footnote
        )

        record_audit_entry(
            f"📊 学術表生成＆数値監査 ({caption})",
            f"列数: {result['col_count']}, 行数: {result['row_count']}, 本文数値突合: {len(result['alignment_notes'])}件",
            user="author"
        )

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"CSV解析エラー: {str(e)}"}), 400


@table_bp.route("/api/tables", methods=["GET"])
def get_tables_endpoint():
    """Returns the registered tables for the active domain."""
    from app.services.project_storage import ProjectStorage
    domain_id = request.args.get("domain_id")
    tables = ProjectStorage.get_tables(domain_id)
    return jsonify(tables)


@table_bp.route("/api/tables/save", methods=["POST"])
def save_tables_endpoint():
    """Saves registered tables for the active domain."""
    from app.services.project_storage import ProjectStorage
    payload = request.get_json() or {}
    tables = payload.get("tables", [])
    domain_id = payload.get("domain_id")
    ProjectStorage.save_tables(tables, domain_id)
    return jsonify({"status": "success", "tables": tables})
