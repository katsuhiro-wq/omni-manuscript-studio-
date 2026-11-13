"""Figure Upload and Reference Import Routes for OmniManuscript Studio."""

import os
import shutil
from pathlib import Path
from flask import Blueprint, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename
import config
from app.services.figure_service import FigureService, UPLOADS_DIR
from app.services.project_storage import ProjectStorage
from app.services.gemini_service import GeminiService
from app.services.bibtex_parser import BibTeXParser
from app.routes.manuscript import get_current_manuscript, get_current_references, REFERENCES_FILE, get_current_domain_id

upload_bp = Blueprint("upload", __name__)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@upload_bp.route("/uploads/<path:filename>")
def serve_upload(filename: str):
    """Serves uploaded figure images from active project or shared uploads."""
    domain_id = get_current_domain_id()
    project_up_dir = ProjectStorage.get_uploads_dir(domain_id)
    if (project_up_dir / filename).exists():
        return send_from_directory(str(project_up_dir), filename)
    if (UPLOADS_DIR / filename).exists():
        return send_from_directory(str(UPLOADS_DIR), filename)
    # Check all projects
    for p in (config.STORAGE_DIR / "projects").iterdir():
        if p.is_dir() and (p / "uploads" / filename).exists():
            return send_from_directory(str(p / "uploads"), filename)
    return jsonify({"error": "File not found"}), 404

@upload_bp.route("/api/figures", methods=["GET"])
def get_figures():
    domain_id = get_current_domain_id()
    figs = FigureService.get_figures(domain_id)
    return jsonify(figs)

@upload_bp.route("/api/figures/create_demo", methods=["POST"])
def create_demo_figure():
    """Generates a non-clinical synthetic dummy figure for testing multimodal inspection on demand."""
    domain_id = get_current_domain_id()
    figs = FigureService.create_synthetic_demo_figure(domain_id)
    return jsonify({"status": "success", "figures": figs})

@upload_bp.route("/api/figures/delete", methods=["POST"])
def delete_figure():
    """Deletes a figure by figure_id and re-numbers remaining figures."""
    payload = request.get_json() or {}
    figure_id = payload.get("figure_id")
    if not figure_id:
        return jsonify({"error": "figure_id is required"}), 400
    
    domain_id = get_current_domain_id()
    updated_figs = FigureService.delete_figure(domain_id, figure_id)
    return jsonify({
        "status": "success",
        "message": f"図表 ({figure_id}) をストレージから完全に削除しました。",
        "figures": updated_figs
    })

@upload_bp.route("/api/figures/clear", methods=["POST"])
def clear_figures():
    """Clears all figures and deletes all uploaded image files."""
    domain_id = get_current_domain_id()
    updated_figs = FigureService.clear_all_figures(domain_id)
    return jsonify({
        "status": "success",
        "message": "すべての図表および関連画像ファイルを完全に削除しました。",
        "figures": updated_figs
    })

@upload_bp.route("/api/upload/figure", methods=["POST"])
def upload_figure():
    """Uploads a figure image (PNG/JPG) and registers it into the active manuscript figures."""
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded in 'file' form field"}), 400
        
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400
        
    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid file extension. Allowed: PNG, JPG, JPEG, WEBP"}), 400

    clean_orig_name = secure_filename(file.filename) or "figure.png"
    filename = f"upload_{int(os.times().elapsed)}_{clean_orig_name}"
    domain_id = get_current_domain_id()
    project_up_dir = ProjectStorage.get_uploads_dir(domain_id)
    save_path = project_up_dir / filename
    file.save(str(save_path))
    # Also copy to shared uploads for compatibility
    try:
        shutil.copy(str(save_path), str(UPLOADS_DIR / filename))
    except Exception:
        pass

    title = request.form.get("title", file.filename)
    caption = request.form.get("caption", "新規アップロードされた図表")

    fig_data = {
        "filename": filename,
        "url": f"/uploads/{filename}",
        "title": title,
        "caption": caption
    }
    updated_figs = FigureService.add_figure(domain_id, fig_data)

    return jsonify({
        "status": "success",
        "message": f"図表『{title}』を正常にアップロードしました。",
        "figure": fig_data,
        "figures": updated_figs
    })

@upload_bp.route("/api/figures/audit", methods=["POST"])
def audit_figure():
    """Runs multimodal visual check comparing figure image against Results section text."""
    payload = request.get_json() or {}
    figure_id = payload.get("figure_id")
    api_key = payload.get("api_key", "").strip()
    passcode = payload.get("passcode", "").strip()
    admin_user = payload.get("admin_user", "").strip()
    admin_pass = payload.get("admin_pass", "").strip()
    
    if not figure_id:
        return jsonify({"error": "figure_id is required"}), 400

    resolved_key, _ = GeminiService.resolve_key(
        api_key=api_key, 
        passcode=passcode, 
        admin_user=admin_user, 
        admin_pass=admin_pass
    )

    doc = get_current_manuscript()
    results_sec = next((s for s in doc.get("sections", []) if "result" in s.get("id", "").lower() or "result" in s.get("heading", "").lower()), None)
    results_text = results_sec.get("text", "") if results_sec else ""

    domain_id = get_current_domain_id()
    audit_res = FigureService.audit_figure_against_text(resolved_key, figure_id, results_text, domain_id)
    return jsonify(audit_res)

@upload_bp.route("/api/references/import", methods=["POST"])
def import_references():
    """Imports references from BibTeX (.bib), RIS (.ris), or JSON."""
    raw_text = ""
    if "file" in request.files:
        f = request.files["file"]
        raw_text = f.read().decode("utf-8", errors="ignore")
    else:
        payload = request.get_json() or {}
        raw_text = payload.get("text", "")

    if not raw_text.strip():
        return jsonify({"error": "No reference data provided to import."}), 400

    parsed_refs = BibTeXParser.parse_text(raw_text)
    if not parsed_refs:
        return jsonify({"error": "Failed to parse any valid references. Please ensure standard BibTeX, RIS, or JSON format."}), 400

    domain_id = get_current_domain_id()
    current_refs = ProjectStorage.get_references(domain_id)
    max_id = max([r.get("id", 0) for r in current_refs if isinstance(r.get("id"), int)], default=0)

    added = []
    for r in parsed_refs:
        max_id += 1
        r["id"] = max_id
        current_refs.append(r)
        added.append(r)

    ProjectStorage.save_references(current_refs, domain_id)

    import json
    try:
        with open(REFERENCES_FILE, "w", encoding="utf-8") as f:
            json.dump(current_refs, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    return jsonify({
        "status": "success",
        "message": f"{len(added)} 件の文献を正常にインポートしました。",
        "imported_count": len(added),
        "imported": added,
        "total_references": len(current_refs)
    })
