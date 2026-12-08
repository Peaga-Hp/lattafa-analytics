"""Runs dbt/analyses/dre_check.sql against the database and fails on any cent of difference (step 2.2).

    python scripts/dre_check.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from loader import db  # noqa: E402


def main() -> int:
    subprocess.run([sys.executable, str(ROOT / "scripts" / "dbt.py"), "compile", "--select", "dre_check"],
                   check=True, stdout=subprocess.DEVNULL)
    sql = (ROOT / "dbt" / "target" / "compiled" / "lattafa_analytics" / "analyses" / "dre_check.sql").read_text(encoding="utf-8")
    conn = db.connect()
    with conn, conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()
    print(f"{'line':18s} {'by hand':>16s} {'in mart':>16s} {'difference':>11s}")
    for line, by_hand, in_mart, difference in rows:
        print(f"{line:18s} {by_hand:>16,.2f} {in_mart:>16,.2f} {difference:>11,.2f}")
    return 0 if rows and all(row[3] == 0 for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
