"""Download the daily PTAX (USD and EUR) from the public API of the Banco Central do Brasil.

    python scripts/fetch_ptax.py

It writes generator/real_data/ptax_daily.csv (closing PTAX, one row per currency and business day)
and generator/real_data/manifest.json (source, extraction date, period, checksum). The generator
reads only these files, so the project runs without internet. Run this only to refresh the copy:
the versioned copy is the one the tests and the data depend on.

The period is the one of generator/config.yaml plus a lookback, so that the first days of the
period have a "last published" quote (weekends and holidays have no PTAX).
"""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from generator.core import CONFIG_PATH, load_yaml  # noqa: E402
from generator.real_data import content_hash  # noqa: E402

API = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
       "CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)")
CURRENCIES = ["USD", "EUR"]
LOOKBACK_DAYS = 14
OUT_DIR = ROOT / "generator" / "real_data"


def fetch_currency(currency: str, first: date, last: date) -> pd.DataFrame:
    params = {
        "@moeda": f"'{currency}'",
        "@dataInicial": f"'{first:%m-%d-%Y}'",
        "@dataFinalCotacao": f"'{last:%m-%d-%Y}'",
        "$format": "json",
    }
    response = requests.get(API, params=params, headers={"User-Agent": "dw-lattafa-generator"}, timeout=60)
    response.raise_for_status()
    rows = pd.DataFrame(response.json()["value"])
    closing = rows[rows["tipoBoletim"] == "Fechamento"].copy()
    return pd.DataFrame({
        "quote_date": pd.to_datetime(closing["dataHoraCotacao"]).dt.normalize().dt.strftime("%Y-%m-%d"),
        "currency": currency,
        "buy_rate": closing["cotacaoCompra"].round(4),
        "sell_rate": closing["cotacaoVenda"].round(4),
    })


def main() -> int:
    period = load_yaml(CONFIG_PATH)["meta"]["period"]
    first = pd.Timestamp(period["start"]).date() - timedelta(days=LOOKBACK_DAYS)
    last = pd.Timestamp(period["end"]).date()
    frames = [fetch_currency(c, first, last) for c in CURRENCIES]
    ptax = pd.concat(frames, ignore_index=True).sort_values(["currency", "quote_date"]).reset_index(drop=True)
    if ptax.duplicated(["quote_date", "currency"]).any():
        raise SystemExit("more than one closing quote for a day: the API changed its format")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUT_DIR / "ptax_daily.csv"
    ptax.to_csv(csv_path, index=False, lineterminator="\n")
    manifest = {
        "source": "Banco Central do Brasil, API PTAX (Olinda), CotacaoMoedaPeriodo, boletim Fechamento",
        "endpoint": API,
        "extracted_on": date.today().isoformat(),
        "first_quote_date": str(ptax["quote_date"].min()),
        "last_quote_date": str(ptax["quote_date"].max()),
        "currencies": CURRENCIES,
        "rows": int(len(ptax)),
        "sha256": content_hash(csv_path),
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(ptax)} cotações, {manifest['first_quote_date']} a {manifest['last_quote_date']}, copiadas em {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
