import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATABASE = Path(os.environ.get("ALIBI_DB", ROOT / "cases.sqlite3"))
TEMPLATES = ROOT / "alibi_auditor" / "templates"
