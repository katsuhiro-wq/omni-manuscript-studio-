"""Export and Bibliographic External API Routes."""

import json
import time
from flask import Blueprint, jsonify, request, Response, send_file
from app.services.export_service import ExportService
from app.services.figure_service import FigureService
from app.services.pubmed_service import PubMedService
from app.services.citation_checker import CitationChecker
from app.services.project_storage import ProjectStorage
from app.routes.manuscript import get_current_manuscript, get_current_references, get_current_domain_id

export_bp = Blueprint("export", __name__)

@export_bp.route("/api/export/docx", methods=["GET"])
def export_docx():
    """Generates and serves Word (.docx) manuscript with embedded figures."""
    mode = request.args.get("mode", "bilingual")
    doc = get_current_manuscript()
    refs = get_current_references()
    domain_id = get_current_domain_id()
    figs = FigureService.get_figures(domain_id)
    
    bio = ExportService.generate_docx(doc, refs, figures=figs, mode=mode)
    filename = "manuscript_verified.docx"
    
    return send_file(
        bio,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        as_attachment=True,
        download_name=filename
    )

@export_bp.route("/api/export/markdown", methods=["GET"])
def export_markdown():
    mode = request.args.get("mode", "bilingual")
    doc = get_current_manuscript()
    refs = get_current_references()
    domain_id = get_current_domain_id()
    figs = FigureService.get_figures(domain_id)
    
    md_content = ExportService.generate_markdown(doc, refs, figures=figs, mode=mode)
    filename = "manuscript_verified.md"
    
    return Response(
        md_content,
        mimetype="text/markdown",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@export_bp.route("/api/export/html", methods=["GET"])
def export_html():
    """Renders complete standalone academic paper with inline Base64 figures."""
    mode = request.args.get("mode", "bilingual")
    doc = get_current_manuscript()
    refs = get_current_references()
    domain_id = get_current_domain_id()
    figs = FigureService.get_figures(domain_id)
    
    html_content = ExportService.generate_manuscript_html(doc, refs, figures=figs, mode=mode)
    return Response(html_content, mimetype="text/html")

@export_bp.route("/api/export/certificate", methods=["GET"])
def export_certificate():
    doc = get_current_manuscript()
    refs = get_current_references()
    
    checker = CitationChecker(refs)
    audit_report = checker.perform_full_audit(doc.get("sections", []))
    
    html_content = ExportService.generate_audit_certificate_html(doc, refs, audit_report)
    return Response(html_content, mimetype="text/html")

@export_bp.route("/api/references/pubmed_lookup", methods=["POST"])
def lookup_pubmed():
    payload = request.get_json() or {}
    pmid = payload.get("pmid", "").strip()
    if not pmid:
        return jsonify({"error": "PMID is required"}), 400
    res = PubMedService.lookup_pmid(pmid)
    return jsonify(res)

@export_bp.route("/api/references/crossref_lookup", methods=["POST"])
def lookup_crossref():
    payload = request.get_json() or {}
    doi = payload.get("doi", "").strip()
    if not doi:
        return jsonify({"error": "DOI is required"}), 400
    res = PubMedService.lookup_doi(doi)
    return jsonify(res)

@export_bp.route("/api/references/pubmed_search", methods=["POST"])
def search_pubmed():
    payload = request.get_json() or {}
    query = payload.get("query", "").strip()
    if not query:
        return jsonify({"error": "Search query is required"}), 400
    results = PubMedService.search_pubmed(query, max_results=5)
    return jsonify(results)

@export_bp.route("/api/export/oms", methods=["GET"])
def export_oms():
    """Exports full zero-trust manuscript project (.oms / JSON) containing manuscript, references, and figures."""
    doc = get_current_manuscript()
    refs = get_current_references()
    domain_id = get_current_domain_id()
    figs = FigureService.get_figures(domain_id)
    tables = ProjectStorage.get_tables(domain_id)
    
    project_data = {
        "format": "omni_manuscript_project",
        "version": "1.1",
        "domain": domain_id,
        "exported_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "manuscript": doc,
        "references": refs,
        "figures": figs,
        "tables": tables
    }
    
    json_bytes = json.dumps(project_data, ensure_ascii=False, indent=2).encode("utf-8")
    filename = f"manuscript_project_{domain_id}.oms"
    
    return Response(
        json_bytes,
        mimetype="application/json",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

