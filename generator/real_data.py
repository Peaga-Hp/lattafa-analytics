"""Real data of the project: versioned copies of public sources (step 0.9).

The PTAX (daily USD and EUR quotes of the Banco Central) is downloaded once by
`scripts/fetch_ptax.py` into generator/real_data/. The generator reads only that copy, so it
runs without internet and produces the same numbers for the same seed.

Rule of K7: the rate of a (date, currency) is the last PTAX published up to that date, because
weekends and holidays have no quote. Revenue in foreign currency uses the buy rate and paid
media uses the sell rate.
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache

import numpy as np
import pandas as pd

from generator.core import ROOT, Sim

REAL_DATA = ROOT / "generator" / "real_data"
PTAX_CSV = REAL_DATA / "ptax_daily.csv"
MANIFEST = REAL_DATA / "manifest.json"
FOREIGN = ("USD", "EUR")


@lru_cache(maxsize=1)
def _read_ptax() -> pd.DataFrame:
    ptax = pd.read_csv(PTAX_CSV, parse_dates=["quote_date"])
    return ptax.sort_values(["currency", "quote_date"]).reset_index(drop=True)


def load_ptax() -> pd.DataFrame:
    """Every quote of the copy, with the lookback days before the period."""
    return _read_ptax().copy()


def content_hash(path) -> str:
    """SHA-256 of a text file with the line endings normalized, so a checkout with CRLF gives the same hash."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def copy_matches_manifest() -> bool:
    """True when the CSV is the one the manifest describes (the copy was not edited by hand)."""
    return content_hash(PTAX_CSV) == manifest()["sha256"]


def ptax_for_period(sim: Sim) -> pd.DataFrame:
    """The raw_fx.ptax_daily table: the quotes of the days inside the period."""
    ptax = _read_ptax()
    inside = ptax[(ptax["quote_date"] >= sim.start) & (ptax["quote_date"] <= sim.end)]
    return inside[["quote_date", "currency", "buy_rate", "sell_rate"]].reset_index(drop=True)


def ptax_problems(sim: Sim, calendar: pd.DataFrame) -> list[str]:
    """Every banking day of the period must have a quote in each currency, and nothing else may."""
    problems = []
    banking = set(calendar.loc[calendar["is_banking_day"], "date"])
    table = ptax_for_period(sim)
    for currency in FOREIGN:
        days = set(table.loc[table["currency"] == currency, "quote_date"])
        missing = sorted(banking - days)
        extra = sorted(days - banking)
        if missing:
            problems.append(f"PTAX {currency}: faltam {len(missing)} dias úteis, o primeiro é {missing[0].date()}")
        if extra:
            problems.append(f"PTAX {currency}: {len(extra)} cotações em dia sem expediente, a primeira é {extra[0].date()}")
    return problems


def rate_on(currency: np.ndarray, days: np.ndarray, side: str) -> np.ndarray:
    """BRL per unit of foreign currency: the last PTAX published up to each day (1.0 for BRL).

    `currency` holds BRL, USD or EUR for each row, `days` the dates as datetime64[D], and
    `side` is "buy_rate" (revenue) or "sell_rate" (paid media).
    """
    currency = np.asarray(currency)
    days = np.asarray(days).astype("datetime64[D]")
    out = np.ones(len(currency))
    ptax = _read_ptax()
    for cur in FOREIGN:
        sel = currency == cur
        if not sel.any():
            continue
        table = ptax[ptax["currency"] == cur]
        quote_days = table["quote_date"].to_numpy().astype("datetime64[D]")
        pos = np.searchsorted(quote_days, days[sel], side="right") - 1
        if (pos < 0).any():
            raise ValueError(f"PTAX {cur}: a date comes before the first quote of the copy")
        out[sel] = table[side].to_numpy(float)[pos]
    return out
