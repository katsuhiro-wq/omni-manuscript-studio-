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
    
    if not text:
        return jsonify({"error": "No text provided for refinement"}), 400
        
    result = GeminiService.refine_academic_text(api_key, text, mode)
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
