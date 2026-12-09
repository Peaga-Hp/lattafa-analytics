"""Copy the design system CSS into the site (step 3.2). design/system/project is the only source; dashboard/ds holds
copies so the published site has no path outside its folder. Run: python scripts/ds_sync.py (make ds-sync)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "design" / "system" / "project"
TARGET = ROOT / "dashboard" / "ds"

TARGET.mkdir(parents=True, exist_ok=True)
for rel in ("tokens.css", "components/bundle.css"):
    text = (SOURCE / rel).read_text(encoding="utf-8")
    header = f"/* Copied from design/system/project/{rel} by make ds-sync. Do not edit here. */\n"
    (TARGET / Path(rel).name).write_text(header + text, encoding="utf-8", newline="\n")
    print(f"dashboard/ds/{Path(rel).name}")
