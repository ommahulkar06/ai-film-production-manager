"""Test isolation.

These environment variables are set before any app module is imported so the
suite always runs against a throwaway SQLite database in demo mode. Live Gemini
calls are never made unless a test explicitly opts in with
``RUN_GEMINI_LIVE_TEST=true`` (and a real key is present).
"""

import os
import tempfile
from pathlib import Path

_LIVE = os.environ.get("RUN_GEMINI_LIVE_TEST", "").strip().lower() == "true"

_TMP_ROOT = Path(tempfile.gettempdir())
_DB_PATH = _TMP_ROOT / f"filmpt_test_{os.getpid()}.db"
_CHECKPOINT_PATH = _TMP_ROOT / f"filmpt_test_{os.getpid()}.checkpoints.db"

for _path in (_DB_PATH, _CHECKPOINT_PATH):
    try:
        _path.unlink()
    except FileNotFoundError:
        pass
    except OSError:
        pass

if not _LIVE:
    os.environ["DEMO_MODE"] = "true"
    os.environ["LLM_PROVIDER"] = "demo"
    os.environ["GEMINI_API_KEY"] = ""
    os.environ["LLM_API_KEY"] = ""
    os.environ["EMBEDDING_API_KEY"] = ""
    os.environ["TRANSLATION_PROVIDER"] = "mock"

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_DB_PATH.as_posix()}"
os.environ["LANGGRAPH_CHECKPOINT_DB"] = _CHECKPOINT_PATH.as_posix()
