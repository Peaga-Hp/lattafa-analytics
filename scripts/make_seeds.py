"""Writes the dbt seeds from the generator's own reference data (step 1.3), so the answer key and the seeds cannot drift.

    python scripts/make_seeds.py
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from generator.core import load_yaml, CONFIG_PATH  # noqa: E402
from generator.geo import STATES  # noqa: E402

SEEDS = ROOT / "dbt" / "seeds"


def write(name: str, header: list[str], rows: list[list]) -> None:
    SEEDS.mkdir(parents=True, exist_ok=True)
    with open(SEEDS / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main() -> None:
    cfg = load_yaml(CONFIG_PATH)
    write("uf_regiao", ["uf", "nome", "regiao"], [[uf, n, r] for uf, (n, r) in STATES.items()])

    depara = {}
    for uf, (n, _) in STATES.items():
        depara[uf.lower()] = uf
        depara[n.lower()] = uf
    write("uf_depara", ["valor", "uf"], sorted(depara.items()))

    rows = []
    for tipo, group in (("canal", "channel_aliases"), ("utm_source", "utm_aliases")):
        for clean, alts in cfg["dirt"][group].items():
            for v in {clean.lower(), *[a.lower() for a in alts]}:
                rows.append([tipo, v, clean])
    write("canais_depara", ["tipo", "valor", "canal"], sorted(rows))

    write("datas_sazonais", ["nome", "data", "efeito_demanda"],
          [[e["name"], e["date"], e["lift"]] for e in cfg["b2c"]["strong_dates"]])
    write("aliquotas", ["vigencia_inicio", "aliquota"], [[cfg["meta"]["period"]["start"], cfg["finance"]["tax_rate"]]])


if __name__ == "__main__":
    main()
