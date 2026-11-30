"""Add script subdirectories to sys.path so unittest discovery resolves imports."""

import sys
from pathlib import Path

SCRIPTS_ROOT = Path(__file__).resolve().parents[1]
for subdir in ("generators", "pipeline", "dashboards"):
    path = str(SCRIPTS_ROOT / subdir)
    if path not in sys.path:
        sys.path.insert(0, path)
