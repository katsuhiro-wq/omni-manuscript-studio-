"""Application Factory and Entry Point for OmniManuscript Studio (OMS)."""

import os
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from flask import Flask, render_template, send_from_directory, request, Response
import config
from app.routes.manuscript import manuscript_bp
from app.routes.citation import citation_bp
from app.routes.gemini import gemini_bp
from app.routes.audit import audit_bp, record_audit_entry
from app.routes.export import export_bp
from app.routes.upload import upload_bp
from app.routes.proofreading import proofreading_bp
from app.routes.code_inspector import code_inspector_bp
from app.routes.table import table_bp

def check_basic_auth():
    """Optional basic authentication check."""
    if config.DISABLE_AUTH:
        return True
    auth = request.authorization
    if not auth:
        return False
    expected_pwd = config.AUTH_USERS.get(auth.username)
    return expected_pwd is not None and expected_pwd == auth.password

def authenticate_response():
    return Response(
        "OmniManuscript Studio: Authentication Required.\n",
        401,
        {"WWW-Authenticate": 'Basic realm="OmniManuscript Studio Login"'}
    )

def create_app():
    app = Flask(
        __name__,
        template_folder=str(config.BASE_DIR / "app" / "templates"),
        static_folder=str(config.BASE_DIR / "app" / "static")
    )
    
    # Global Request Authentication & Audit Logger
    @app.before_request
    def before_request():
        if not request.path.startswith("/static/"):
            if not check_basic_auth():
                return authenticate_response()

    # Register Blueprints
    app.register_blueprint(manuscript_bp)
    app.register_blueprint(citation_bp)
    app.register_blueprint(gemini_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(proofreading_bp)
    app.register_blueprint(code_inspector_bp)
    app.register_blueprint(table_bp)

    @app.route("/")
    def index():
        user = request.authorization.username if request.authorization else "guest"
        record_audit_entry("Web Session Opened", "User accessed OMS dashboard", user=user)
        return render_template("index.html")

    return app

if __name__ == "__main__":
    app = create_app()
    print("=" * 65)
    print(f"🚀 OmniManuscript Studio is running!")
    print(f"👉 Open in browser: http://localhost:{config.PORT}")
    print(f"🔄 Hot Reload: {'ENABLED' if config.DEBUG else 'DISABLED'}")
    print("=" * 65)
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
