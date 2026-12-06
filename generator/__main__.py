"""Command line of the generator.

    python -m generator                 # full scale, seed from the config
    python -m generator --scale 0.05    # sample mode, as in CI

It builds the base (step 0.5), the B2C simulation (step 0.6) and the B2B simulation (step 0.7), then checks volumes and
the contract. Writing the raw files to data/raw/ arrives in step 0.12.
"""

from __future__ import annotations

import argparse
import sys
import time

from generator.b2b import build_b2b
from generator.b2b import contract_problems as b2b_problems
from generator.b2b import kpis as b2b_kpis
from generator.b2b import volume_report as b2b_volume_report
from generator.b2c import build_b2c, kpis
from generator.b2c import contract_problems as b2c_problems
from generator.b2c import volume_report as b2c_volume_report
from generator.base import build_base, contract_problems, volume_report
from generator.core import Sim


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="python -m generator")
    parser.add_argument("--seed", type=int, default=None, help="random seed (default: config meta.seed)")
    parser.add_argument("--scale", type=float, default=None, help="volume multiplier (default: config meta.scale)")
    args = parser.parse_args()

    sim = Sim.create(seed=args.seed, scale=args.scale)
    t0 = time.perf_counter()
    base = build_base(sim)
    elapsed = time.perf_counter() - t0
    print(f"Base do simulador · seed {sim.seed} · escala {sim.scale} · {elapsed:.1f} s\n")
    report = volume_report(sim, base)
    print(report.to_string(index=False))

    t1 = time.perf_counter()
    tables = build_b2c(sim, base)
    print(f"\nSimulação B2C · {time.perf_counter() - t1:.1f} s")
    b2c_report = b2c_volume_report(sim, tables)
    print(b2c_report.to_string(index=False))

    print()
    for name, value in kpis(tables).items():
        print(f"  {name}: {value}")

    t2 = time.perf_counter()
    b2b_tables = build_b2b(sim, base)
    print(f"\nSimulação B2B · {time.perf_counter() - t2:.1f} s")
    b2b_report = b2b_volume_report(sim, b2b_tables)
    print(b2b_report.to_string(index=False))

    print()
    for name, value in b2b_kpis(sim, b2b_tables).items():
        print(f"  {name}: {value}")

    problems = contract_problems(sim, base) + b2c_problems(sim, tables) + b2b_problems(sim, b2b_tables)
    print()
    if problems:
        print("Problemas de contrato:")
        print("\n".join(f"  - {p}" for p in problems))
    else:
        print("Contrato: todas as tabelas batem com generator/contract.yaml.")
    ok = report["ok"].all() and b2c_report["ok"].all() and b2b_report["ok"].all() and not problems
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
