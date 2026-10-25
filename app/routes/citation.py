"""Citation Audit and Fact-Checking Routes."""

import json
from flask import Blueprint, jsonify, request
from app.services.citation_checker import CitationChecker
from app.services.gemini_service import GeminiService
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
    
    if not claim_sentence or not ref_id:
        return jsonify({"error": "Missing claim_sentence or ref_id parameter"}), 400
        
    refs = get_current_references()
    target_ref = next((r for r in refs if r.get("id") == ref_id), None)
    if not target_ref:
        return jsonify({"error": f"Reference ID [{ref_id}] not found in bibliography"}), 404
        
    verification = GeminiService.verify_citation_claim(api_key, claim_sentence, target_ref)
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

    # Save both
    with open(MANUSCRIPT_FILE, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    with open(REFERENCES_FILE, "w", encoding="utf-8") as f:
        json.dump(new_refs, f, ensure_ascii=False, indent=2)

    return jsonify({
        "status": "success",
        "message": f"Successfully renumbered {len(new_id_map)} citations sequentially (AMA/Vancouver style).",
        "mapping": new_id_map,
        "manuscript": doc,
        "references": new_refs
    })
