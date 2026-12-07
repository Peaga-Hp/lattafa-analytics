"""Shared pieces of the generator: config, contract, randomness and scale.

Every step of the simulator (base, B2C, B2B, marketing, finance...) receives one `Sim`
object. It carries the config, the data contract, the seed and the scale, and hands out
random-number streams.

Why one stream per component ("substream"): if the B2C step draws one extra random
number someday, the B2B data must not change. Each component asks for its own stream
by name, derived from the seed, so the components stay independent and reproducible.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "generator" / "config.yaml"
CONTRACT_PATH = ROOT / "generator" / "contract.yaml"

TZ = "America/Sao_Paulo"

# Share of orders and signups by hour of day (index 0 = midnight): quiet at dawn,
# peak in the evening. Used for every B2C timestamp.
B2C_HOUR_WEIGHTS = np.array([
    0.60, 0.40, 0.25, 0.15, 0.10, 0.12, 0.25, 0.50, 0.80, 1.00, 1.10, 1.15,
    1.20, 1.15, 1.10, 1.10, 1.10, 1.15, 1.20, 1.35, 1.50, 1.55, 1.35, 0.95,
])


def load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


@dataclass
class Sim:
    config: dict
    contract: dict
    seed: int
    scale: float
    _streams: dict = field(default_factory=dict, repr=False)

    @classmethod
    def create(cls, seed: int | None = None, scale: float | None = None) -> "Sim":
        config = load_yaml(CONFIG_PATH)
        contract = load_yaml(CONTRACT_PATH)
        meta = config["meta"]
        return cls(
            config=config,
            contract=contract,
            seed=meta["seed"] if seed is None else seed,
            scale=meta["scale"] if scale is None else scale,
        )

    # ---------------------------------------------------------------- randomness
    def rng(self, name: str) -> np.random.Generator:
        """Random stream of one component, e.g. sim.rng("base.customers").

        The same (seed, name) always gives the same numbers. Calling it twice with
        the same name returns the same generator object, which keeps advancing.
        """
        if name not in self._streams:
            key = zlib.crc32(name.encode("utf-8"))
            self._streams[name] = np.random.default_rng(np.random.SeedSequence([self.seed, key]))
        return self._streams[name]

    # ---------------------------------------------------------------- period and scale
    @property
    def start(self) -> pd.Timestamp:
        return pd.Timestamp(self.config["meta"]["period"]["start"])

    @property
    def end(self) -> pd.Timestamp:
        """Last day of the period (inclusive)."""
        return pd.Timestamp(self.config["meta"]["period"]["end"])

    def scaled(self, n: float) -> int:
        """Scale a volume from the config. Never below 1, so the sample mode keeps every entity."""
        return max(1, int(round(n * self.scale)))


# --------------------------------------------------------------------------- time helpers

def random_timestamps(rng: np.random.Generator, first_day: pd.Timestamp, last_day: pd.Timestamp,
                      n: int, hour_weights: np.ndarray = B2C_HOUR_WEIGHTS) -> pd.Series:
    """n timestamps in Brasília time, uniform over the days, hours following hour_weights."""
    n_days = (last_day - first_day).days + 1
    days = rng.integers(0, n_days, size=n)
    hours = rng.choice(24, size=n, p=hour_weights / hour_weights.sum())
    seconds = rng.integers(0, 3600, size=n)
    offsets = pd.to_timedelta(days, unit="D") + pd.to_timedelta(hours * 3600 + seconds, unit="s")
    stamps = (pd.Timestamp(first_day) + offsets).tz_localize(TZ, ambiguous="NaT", nonexistent="shift_forward")
    return pd.Series(stamps)


def random_dates(rng: np.random.Generator, first_day: pd.Timestamp, last_day: pd.Timestamp, n: int) -> pd.Series:
    """n calendar dates, uniform between first_day and last_day (inclusive)."""
    n_days = (last_day - first_day).days + 1
    return pd.Series(pd.Timestamp(first_day) + pd.to_timedelta(rng.integers(0, n_days, size=n), unit="D")).dt.normalize()


# --------------------------------------------------------------------------- contract helpers

def contract_table(contract: dict, table: str) -> dict:
    """contract_table(c, "raw_shop.customers") -> that table's contract entry."""
    schema, name = table.split(".")
    return contract["sources"][schema]["tables"][name]


def contract_columns(contract: dict, table: str) -> list[str]:
    return [col["name"] for col in contract_table(contract, table)["columns"]]


def check_frame(contract: dict, table: str, df: pd.DataFrame, pending: tuple[str, ...] = ()) -> list[str]:
    """Problems of a frame against the contract.

    Columns starting with "_" are internal to the generator and dropped on output.
    `pending` lists contract columns a later step fills (e.g. the funnel dates of a lead);
    they may be missing or empty for now.
    """
    problems = []
    spec = {col["name"]: col for col in contract_table(contract, table)["columns"]}
    public = [c for c in df.columns if not c.startswith("_")]
    for c in public:
        if c not in spec:
            problems.append(f"{table}: coluna fora do contrato: {c}")
    for name, col in spec.items():
        if name in pending:
            continue
        if name not in df.columns:
            problems.append(f"{table}: falta a coluna {name}")
        elif not col.get("nullable") and df[name].isna().any():
            problems.append(f"{table}: {name} tem vazios, mas o contrato não permite")
    key = contract_table(contract, table)["key"]
    if all(k in df.columns for k in key) and df.duplicated(subset=key).any():
        problems.append(f"{table}: chave {key} repetida")
    return problems


def merge_tables(*parts: dict) -> dict:
    """Merge the table dicts of the steps. A table that two steps both write (raw_logistics.freight_charges: B2C
    shipments and B2B boxes) is concatenated, not overwritten."""
    import pandas as pd
    out: dict = {}
    for part in parts:
        for name, df in part.items():
            out[name] = pd.concat([out[name], df], ignore_index=True) if name in out and name in SHARED_TABLES else df
    return out


SHARED_TABLES = {"raw_logistics.freight_charges"}
