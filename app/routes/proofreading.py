"""Academic Proofreading and Style Polishing API Endpoints."""

from flask import Blueprint, jsonify, request
from app.services.proofreading_service import ProofreadingService
from app.routes.audit import record_audit_entry

proofreading_bp = Blueprint("proofreading", __name__)


@proofreading_bp.route("/api/proofread/modes", methods=["GET"])
def get_modes():
    """Returns available academic proofreading modes."""
    modes_list = []
    for k, v in ProofreadingService.MODES.items():
        modes_list.append({
            "id": k,
            "name": v["name"],
            "en_name": v["en_name"],
            "description": v["desc"]
        })
    return jsonify({"modes": modes_list})


@proofreading_bp.route("/api/proofread/inspect", methods=["POST"])
def inspect_text():
    """Performs academic proofreading, diff generation, and returns editorial insights."""
    payload = request.get_json() or {}
    text = payload.get("text", "").strip()
    mode = payload.get("mode", "tone_precision")
    section_name = payload.get("section_name", "")
    api_key = payload.get("api_key", "").strip()
    passcode = payload.get("passcode", "").strip()
    admin_user = payload.get("admin_user", "").strip()
    admin_pass = payload.get("admin_pass", "").strip()

    if not text:
        return jsonify({"error": "添削対象のテキストが入力されていません。"}), 400

    result = ProofreadingService.proofread(
        text=text,
        mode=mode,
        section_name=section_name,
        api_key=api_key,
        passcode=passcode,
        admin_user=admin_user,
        admin_pass=admin_pass
    )

    if "error" in result:
        return jsonify(result), 400

    # Record action in audit log
    record_audit_entry(
        f"✨ 学術添削実行 ({result.get('mode_name', mode)})",
        f"対象: {section_name or '自由入力テキスト'} (単語数: {result['diff_stats']['orig_words']} → {result['diff_stats']['rev_words']}, 変化: {result['diff_stats']['diff_words']}語)",
        user=admin_user if admin_user else "author"
    )

    return jsonify(result)
