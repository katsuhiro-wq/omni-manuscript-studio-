"""Audit Trail and Activity Log Routes."""

import json
import time
from pathlib import Path
from flask import Blueprint, jsonify, request
import config

audit_bp = Blueprint("audit", __name__)
AUDIT_LOG_FILE = config.STORAGE_DIR / "audit_trail.json"

def record_audit_entry(action: str, details: str = "", user: str = "author"):
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    logs = []
    if AUDIT_LOG_FILE.exists():
        try:
            with open(AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
                logs = json.load(f)
        except Exception:
            logs = []
            
    entry = {
        "timestamp": now_str,
        "action": action,
        "user": user,
        "details": details,
        "ip": request.remote_addr if request else "local"
    }
    logs.insert(0, entry) # newest first
    
    # Keep last 500 logs
    logs = logs[:500]
    with open(AUDIT_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)
    return entry

@audit_bp.route("/api/audit/logs", methods=["GET"])
def get_logs():
    if AUDIT_LOG_FILE.exists():
        try:
            with open(AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
                logs = json.load(f)
                return jsonify(logs)
        except Exception:
            pass
    return jsonify([])

@audit_bp.route("/api/audit/log", methods=["POST"])
def log_action():
    payload = request.get_json() or {}
    action = payload.get("action", "General Activity")
    details = payload.get("details", "")
    user = payload.get("user", "user")
    entry = record_audit_entry(action, details, user)
    return jsonify({"status": "recorded", "entry": entry})

@audit_bp.route("/api/audit/export/csv", methods=["GET"])
def export_audit_csv():
    """Exports activity and revision audit trail as CSV."""
    import io
    import csv
    from flask import Response

    logs = []
    if AUDIT_LOG_FILE.exists():
        try:
            with open(AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
                logs = json.load(f)
        except Exception:
            logs = []

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Timestamp", "User", "Action", "Details", "IP Address"])
    for l in logs:
        writer.writerow([l.get("timestamp", ""), l.get("user", ""), l.get("action", ""), l.get("details", ""), l.get("ip", "")])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=oms_audit_trail.csv"}
    )
