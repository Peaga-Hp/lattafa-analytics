"""Runs dbt with the credentials of .env (never printed): python scripts/dbt.py debug | deps | seed | test ..."""

import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
os.environ["DBT_PROFILES_DIR"] = str(ROOT / "dbt")
exe = Path(sys.executable).with_name("dbt.exe" if os.name == "nt" else "dbt")
sys.exit(subprocess.call([str(exe), *sys.argv[1:], "--project-dir", str(ROOT / "dbt")]))
