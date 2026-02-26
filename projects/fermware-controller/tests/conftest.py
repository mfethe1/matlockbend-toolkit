"""Pytest configuration.

This repo uses a src/ layout. In many environments (including ad-hoc runs), the
package isn't installed in editable mode, so we add src/ to sys.path to make
imports like `import fermware` work.

If you *do* use editable installs (recommended), this is harmless.
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
