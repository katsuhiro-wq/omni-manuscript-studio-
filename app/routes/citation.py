"""Citation Audit and Fact-Checking Routes."""

import json
from flask import Blueprint, jsonify, request, Response
from app.services.citation_checker import CitationChecker
from app.services.gemini_service import GeminiService
from app.services.graph_service import GraphService
from app.services.bibtex_parser import BibTeXParser
from app.services.project_storage import ProjectStorage
from app.routes.manuscript import get_current_manuscript, get_current_references, MANUSCRIPT_FILE, REFERENCES_FILE

citation_bp = Blueprint("citation", __name__)

@citation_bp.route("/api/citation/audit", methods=["POST"])
def audit_citations():
    """Runs a comprehensive structural & sequence audit of manuscript citations."""
    doc = get_current_manuscript()
    refs = get_current_references()
    
    checker = CitationChecker(refs)
    audit_results = checker.perform_full_audit(doc.get("sections", []))
    
    return jsonify(audit_results)

@citation_bp.route("/api/citation/verify_claim", methods=["POST"])
def verify_claim():
    """Grounds a specific manuscript claim against cited reference abstract via Gemini."""
    payload = request.get_json() or {}
    claim_sentence = payload.get("claim_sentence", "").strip()
    ref_id = payload.get("ref_id")
    api_key = payload.get("api_key", "").strip()
    passcode = payload.get("passcode", "").strip()
    admin_user = payload.get("admin_user", "").strip()
    admin_pass = payload.get("admin_pass", "").strip()
    
    if not claim_sentence or not ref_id:
        return jsonify({"error": "Missing claim_sentence or ref_id parameter"}), 400
        
    refs = get_current_references()
    target_ref = next((r for r in refs if r.get("id") == ref_id), None)
    if not target_ref:
        return jsonify({"error": f"Reference ID [{ref_id}] not found in bibliography"}), 404
        
    verification = GeminiService.verify_citation_claim(
        api_key, 
        claim_sentence, 
        target_ref, 
        passcode=passcode, 
        admin_user=admin_user, 
        admin_pass=admin_pass
    )
    return jsonify(verification)

@citation_bp.route("/api/citation/renumber", methods=["POST"])
def renumber_citations():
    """
    Automates AMA/Vancouver renumbering:
    Finds first appearance of each citation in text, re-indexes them sequentially (1, 2, 3...),
    updates all [bracket] markers in sections, and re-sorts the reference library.
    """
    doc = get_current_manuscript()
    refs = get_current_references()
    ref_map = {r["id"]: r for r in refs}
    
    checker = CitationChecker(refs)
    combined_text = "\n\n".join([s.get("text", "") for s in doc.get("sections", [])])
    extracted = checker.parse_citations_from_text(combined_text)
    
    # Establish new mapping: original_id -> new_id
    new_id_map = {}
    next_id = 1
    for item in extracted:
        orig_id = item["ref_id"]
        if orig_id not in new_id_map:
            new_id_map[orig_id] = next_id
            next_id += 1
            
    # Include uncited references at the end
    for r in refs:
        if r["id"] not in new_id_map:
            new_id_map[r["id"]] = next_id
            next_id += 1

    # Replace citations in manuscript sections
    # Use placeholder replacement to prevent cascading collisions (e.g., 1->2 and 2->3)
    def replace_bracket(match):
        inner = match.group(1)
        orig_ids = checker._parse_bracket_content(inner)
        new_ids = [new_id_map.get(i, i) for i in orig_ids]
        new_ids_sorted = sorted(list(set(new_ids)))
        return f"[{', '.join(map(str, new_ids_sorted))}]"

    import re
    bracket_regex = re.compile(r'\[([\d\s,\-]+)\]')
    for section in doc.get("sections", []):
        section["text"] = bracket_regex.sub(replace_bracket, section["text"])

    # Update references list
    new_refs = []
    for orig_id, new_id in sorted(new_id_map.items(), key=lambda x: x[1]):
        if orig_id in ref_map:
            ref_copy = dict(ref_map[orig_id])
            ref_copy["id"] = new_id
            new_refs.append(ref_copy)

    # Save both to ProjectStorage (isolated domain) and legacy files
    domain_id = ProjectStorage.get_active_domain_id()
    ProjectStorage.save_manuscript(doc, domain_id)
    ProjectStorage.save_references(new_refs, domain_id)
    try:
        with open(MANUSCRIPT_FILE, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
        with open(REFERENCES_FILE, "w", encoding="utf-8") as f:
            json.dump(new_refs, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    return jsonify({
        "status": "success",
        "message": f"Successfully renumbered {len(new_id_map)} citations sequentially (AMA/Vancouver style).",
        "mapping": new_id_map,
        "manuscript": doc,
        "references": new_refs
    })

@citation_bp.route("/api/citation/graph", methods=["GET"])
def get_citation_graph():
    """Generates an interactive multi-layer citation network graph data structure."""
    doc = get_current_manuscript()
    refs = get_current_references()
    graph_data = GraphService.build_citation_graph(doc, refs)
    return jsonify(graph_data)

@citation_bp.route("/api/citation/bibtex/import", methods=["POST"])
def import_bibtex():
    """Parses and imports BibTeX/RIS text entries into active reference library."""
    payload = request.get_json() or {}
    bib_text = payload.get("bibtex", "").strip()
    if not bib_text:
        return jsonify({"error": "BibTeX content is empty"}), 400

    parsed_refs = BibTeXParser.parse_text(bib_text)
    if not parsed_refs:
        return jsonify({"error": "No valid BibTeX entries found"}), 400

    current_refs = get_current_references()
    existing_keys = {r.get("key", "").lower() for r in current_refs if r.get("key")}
    existing_dois = {r.get("doi", "").lower() for r in current_refs if r.get("doi")}

    max_id = max([r.get("id", 0) for r in current_refs], default=0)
    added_count = 0

    for item in parsed_refs:
        key = item.get("key", "").lower()
        doi = item.get("doi", "").lower()

        if (key and key in existing_keys) or (doi and doi in existing_dois):
            continue

        max_id += 1
        item["id"] = max_id
        current_refs.append(item)
        added_count += 1
        if key:
            existing_keys.add(key)
        if doi:
            existing_dois.add(doi)

    domain_id = ProjectStorage.get_active_domain_id()
    ProjectStorage.save_references(current_refs, domain_id)
    try:
        with open(REFERENCES_FILE, "w", encoding="utf-8") as f:
            json.dump(current_refs, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    doc = get_current_manuscript()
    graph_data = GraphService.build_citation_graph(doc, current_refs)

    return jsonify({
        "status": "success",
        "message": f"Successfully imported {added_count} reference(s).",
        "added_count": added_count,
        "total_references": len(current_refs),
        "references": current_refs,
        "graph": graph_data
    })

@citation_bp.route("/api/citation/bibtex/export", methods=["GET"])
def export_bibtex():
    """Exports active reference library as formatted BibTeX string or downloadable file."""
    refs = get_current_references()
    bib_content = BibTeXParser.export_bibtex(refs)
    download = request.args.get("download", "false").lower() == "true"

    if download:
        return Response(
            bib_content,
            mimetype="text/plain",
            headers={"Content-Disposition": "attachment; filename=references.bib"}
        )

    return jsonify({
        "status": "success",
        "bibtex": bib_content,
        "total_references": len(refs)
    })
