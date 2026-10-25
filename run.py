#!/usr/bin/env python3
"""Root-level launcher for OmniManuscript Studio (OMS)."""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.main import create_app
import config

if __name__ == "__main__":
    app = create_app()
    print("=" * 60)
    print(f"🚀 OmniManuscript Studio is running!")
    print(f"👉 Open in browser: http://localhost:{config.PORT}")
    print("=" * 60)
    app.run(host=config.HOST, port=config.PORT, debug=False)
