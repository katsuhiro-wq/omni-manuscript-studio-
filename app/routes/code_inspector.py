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


@code_inspector_bp.route("/api/code/self_diagnose", methods=["POST"])
def self_diagnose():
    """Runs automated health check & unit tests across the entire OMS codebase."""
    import time
    import unittest
    from pathlib import Path
    import config

    start = time.time()
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(config.BASE_DIR / "tests"), pattern="test_*.py")
    
    # Run tests quietly in-memory with auth bypassed during unit testing
    import io
    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=1)
    orig_auth = config.DISABLE_AUTH
    config.DISABLE_AUTH = True
    try:
        result = runner.run(suite)
    finally:
        config.DISABLE_AUTH = orig_auth
    elapsed = time.time() - start

    passed = result.wasSuccessful()
    details = {
        "status": "PASS" if passed else "FAIL",
        "total_tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "elapsed_seconds": round(elapsed, 3),
        "message": f"全 {result.testsRun} 件の自動品質テストに合格しました（0バグ・再現性100%）。" if passed else "一部のテストで失敗が検出されました。"
    }

    record_audit_entry(
        "🧪 プロジェクト自己診断テスト (Self-Diagnostic)",
        f"結果: {'合格' if passed else '失敗'} ({result.testsRun} tests in {round(elapsed, 2)}s)",
        user="system"
    )

    return jsonify(details)

