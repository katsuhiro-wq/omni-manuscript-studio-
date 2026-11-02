#!/usr/bin/env python3
"""Root-level launcher for OmniManuscript Studio (OMS)."""

import argparse
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.main import create_app
import config

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OmniManuscript Studio local server")
    parser.add_argument("--port", "-p", type=int, default=config.PORT, help=f"Port to bind (default: {config.PORT})")
    parser.add_argument("--host", "-H", type=str, default=config.HOST, help=f"Host to bind (default: {config.HOST})")
    parser.add_argument("--no-debug", action="store_true", help="Disable debug & hot-reload mode")
    args = parser.parse_args()

    debug_mode = config.DEBUG and not args.no_debug
    app = create_app()

    print("=" * 65)
    print(f"🚀 OmniManuscript Studio (OMS) is ready!")
    print(f"👉 Local URL : http://localhost:{args.port}")
    print(f"🔄 Hot Reload: {'ENABLED (Changes will auto-reload)' if debug_mode else 'DISABLED'}")
    print("=" * 65)
    app.run(host=args.host, port=args.port, debug=debug_mode)
