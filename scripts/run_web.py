from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> int:
    try:
        import uvicorn
    except ImportError:
        print("Missing dependency: uvicorn. Run: pip install -r requirements.txt", file=sys.stderr)
        return 1

    uvicorn.run("web_app.main:app", host="127.0.0.1", port=8000, reload=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

