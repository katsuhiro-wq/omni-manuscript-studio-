"""Code Quality, Syntax Error, and Academic Reproducibility API Endpoints."""

from flask import Blueprint, jsonify, request
from app.services.code_inspector_service import CodeInspectorService
from app.routes.audit import record_audit_entry

code_inspector_bp = Blueprint("code_inspector", __name__)


@code_inspector_bp.route("/api/code/sample", methods=["GET"])
def get_sample_code():
    """Returns sample scientific code based on active domain."""
    domain = request.args.get("domain", "medical")
    sample = CodeInspectorService.SAMPLE_CODES.get(domain, CodeInspectorService.SAMPLE_CODES["medical"])
    return jsonify({
        "domain": domain,
        "sample": sample
    })


@code_inspector_bp.route("/api/code/inspect", methods=["POST"])
def inspect_code_endpoint():
    """Analyzes scientific code for syntax errors, data leakage, and reproducibility."""
    payload = request.get_json() or {}
    code_text = payload.get("code", "").strip()
    filename = payload.get("filename", "script.py")
    manuscript_text = payload.get("manuscript_text", "")
    api_key = payload.get("api_key", "").strip()
    passcode = payload.get("passcode", "").strip()
    admin_user = payload.get("admin_user", "").strip()
    admin_pass = payload.get("admin_pass", "").strip()

    if not code_text:
        return jsonify({"error": "検証対象のコードが入力されていません。"}), 400

    result = CodeInspectorService.inspect_code(
        code_text=code_text,
        filename=filename,
        manuscript_text=manuscript_text,
        api_key=api_key,
        passcode=passcode,
        admin_user=admin_user,
        admin_pass=admin_pass
    )

    if "error" in result:
        return jsonify(result), 400

    # Record in audit log
    verdict = result.get("ai_review", {}).get("overall_verdict", "INSPECTED")
    record_audit_entry(
        f"💻 コード再現性・構文監査 ({filename})",
        f"判定: {verdict} (構文: {'正常' if result['is_syntax_valid'] else 'エラー'}, 指摘: {len(result['findings'])}件)",
        user=admin_user if admin_user else "author"
    )

    return jsonify(result)
