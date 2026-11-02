"""Gemini AI API Endpoints."""

from flask import Blueprint, jsonify, request
from app.services.gemini_service import GeminiService

gemini_bp = Blueprint("gemini", __name__)

@gemini_bp.route("/api/ai/refine", methods=["POST"])
def refine_text():
    payload = request.get_json() or {}
    text = payload.get("text", "").strip()
    mode = payload.get("mode", "ama_polish")
    api_key = payload.get("api_key", "").strip()
    passcode = payload.get("passcode", "").strip()
    admin_user = payload.get("admin_user", "").strip()
    admin_pass = payload.get("admin_pass", "").strip()
    
    if not text:
        return jsonify({"error": "No text provided for refinement"}), 400
        
    result = GeminiService.refine_academic_text(api_key, text, mode, passcode=passcode, admin_user=admin_user, admin_pass=admin_pass)
    return jsonify(result)

@gemini_bp.route("/api/ai/verify_key", methods=["POST"])
def verify_key():
    payload = request.get_json() or {}
    api_key = payload.get("api_key", "").strip()
    
    if not api_key:
        return jsonify({"valid": False, "message": "API key is empty."})
        
    res = GeminiService.call_gemini_api(api_key, "Respond with 'PONG' only.", model="gemini-1.5-flash")
    if "error" in res:
        return jsonify({"valid": False, "message": res["error"]})
    return jsonify({"valid": True, "message": "Gemini 1.5 Flash API connection verified successfully."})

@gemini_bp.route("/api/ai/admin_auth", methods=["POST"])
def admin_auth():
    """Authenticates admin credentials to grant official Admin access to host Gemini key."""
    payload = request.get_json() or {}
    username = payload.get("username", "").strip()
    password = payload.get("password", "").strip()
    import os
    import config

    admin_user = os.environ.get("OMS_ADMIN_USER", "admin")
    expected_pwd = config.AUTH_USERS.get(admin_user)

    is_admin = bool(username == admin_user and expected_pwd and password == expected_pwd)

    if not is_admin:
        return jsonify({
            "valid": False,
            "has_server_key": bool(config.SERVER_GEMINI_API_KEY),
            "message": "❌ 管理者IDまたはパスワードが正しくありません。正規の Admin 権限が必要です。"
        })

    from app.routes.audit import record_audit_entry
    record_audit_entry("👑 Admin ログイン認証成功", f"管理者 [{username}] としてホストAIキーをアンロックしました", user="admin")

    if not config.SERVER_GEMINI_API_KEY:
        return jsonify({
            "valid": True,
            "has_server_key": False,
            "role": "admin",
            "username": admin_user,
            "message": f"👑 Admin 権限を確認しました！（※現在サーバーの環境変数 GEMINI_API_KEY が未設定です。設定するか、方法1の個人キーを入力してください）"
        })

    return jsonify({
        "valid": True,
        "has_server_key": True,
        "role": "admin",
        "username": admin_user,
        "message": f"👑 Admin 権限が確認されました！管理者（{username}）としてホスト提供の Gemini 1.5 を利用できます。"
    })

@gemini_bp.route("/api/ai/verify_passcode", methods=["POST"])
def verify_passcode():
    """Validates the author's authorization passcode to unlock the host-provided Gemini key."""
    payload = request.get_json() or {}
    passcode = payload.get("passcode", "").strip()
    import config
    
    if not config.SERVER_GEMINI_API_KEY:
        return jsonify({
            "valid": False,
            "has_server_key": False,
            "message": "⚠️ サーバーに管理者キーが未設定です。環境変数 GEMINI_API_KEY を設定するか、ご自身の個人キーをご入力ください。"
        })

    if passcode and passcode == config.AI_ACCESS_PASSCODE:
        return jsonify({
            "valid": True,
            "has_server_key": True,
            "message": "✓ 管理者の許可パスコードを確認しました！管理者提供の Gemini 1.5 を利用できます。"
        })

    return jsonify({
        "valid": False,
        "has_server_key": True,
        "message": "❌ パスコードが無効です。管理者（オーナー）から付与された正規のアクセスコードを入力してください。"
    })

@gemini_bp.route("/api/ai/instruction_revise", methods=["POST"])
def instruction_revise():
    """Generates an academic revision based on author's specific instructions/opinion."""
    payload = request.get_json() or {}
    target_text = payload.get("target_text", "").strip()
    user_instruction = payload.get("user_instruction", "").strip()
    section_name = payload.get("section_name", "")
    api_key = payload.get("api_key", "").strip()
    passcode = payload.get("passcode", "").strip()
    admin_user = payload.get("admin_user", "").strip()
    admin_pass = payload.get("admin_pass", "").strip()

    if not target_text or not user_instruction:
        return jsonify({"error": "Target text and user instruction are required."}), 400

    result = GeminiService.revise_with_instruction(api_key, target_text, user_instruction, section_name, passcode=passcode, admin_user=admin_user, admin_pass=admin_pass)
    return jsonify(result)
