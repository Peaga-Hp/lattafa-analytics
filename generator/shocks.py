"""Shocks (step 0.10): events the forecasting and scoring models do not know.

Four shocks (config `shocks`) enter the generation itself: a payment outage, a viral campaign, a
stockout of a flagship and a drop in the quality of a lead source. None of them leaves a column
or a flag in the data; the answer key is docs/shocks.md. The helpers return neutral values (1.0 or
nothing) outside the windows, so the random draws of the other days do not change.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from generator.core import Sim


def _of_kind(sim: Sim, kind: str) -> list[dict]:
    return [s for s in sim.config.get("shocks", []) if s["kind"] == kind]


def _window(shock: dict) -> tuple[np.datetime64, np.datetime64]:
    start = np.datetime64(pd.Timestamp(shock["start"]), "D")
    return start, start + np.timedelta64(shock["days"] - 1, "D")


def demand_multiplier(sim: Sim, days: np.ndarray) -> np.ndarray:
    """B2C demand factor per day (datetime64[D]): the viral campaign spikes and decays."""
    out = np.ones(len(days))
    days = np.asarray(days).astype("datetime64[D]")
    for s in _of_kind(sim, "viral_campaign"):
        start, _ = _window(s)
        offset = (days - start).astype(int)
        for k, m in enumerate(s["demand_multiplier"]):
            out[offset == k] = m
    return out


def payment_factors(sim: Sim, days: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Factors on the first-attempt approval of cards and of Pix payments, per order day."""
    card, pix = np.ones(len(days)), np.ones(len(days))
    days = np.asarray(days).astype("datetime64[D]")
    for s in _of_kind(sim, "payment_outage"):
        begin, end = _window(s)
        inside = (days >= begin) & (days <= end)
        card[inside], pix[inside] = s["card_approval_factor"], s["pix_paid_factor"]
    return card, pix


def stockouts(sim: Sim) -> list[tuple[str, np.datetime64, np.datetime64]]:
    """(sku, first day, last day) in which a product cannot be sold."""
    return [(s["sku"], *_window(s)) for s in _of_kind(sim, "stockout")]


def lead_conversion_factor(sim: Sim, created: np.ndarray, origin: np.ndarray) -> np.ndarray:
    """Factor on the lead-to-MQL rate: a lead source delivers worse leads for a while."""
    out = np.ones(len(created))
    created = np.asarray(created).astype("datetime64[D]")
    for s in _of_kind(sim, "lead_quality_drop"):
        begin, end = _window(s)
        out[(origin == s["origin"]) & (created >= begin) & (created <= end)] = s["lead_to_mql_factor"]
    return out
