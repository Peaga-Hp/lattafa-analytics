"""Command line of the generator.

    python -m generator                 # full scale, seed from the config
    python -m generator --scale 0.05    # sample mode, as in CI

For now it builds the base (step 0.5) and checks volumes and contract. Writing the raw
files to data/raw/ arrives in step 0.12.
"""

from __future__ import annotations

import argparse
import sys
import time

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
    problems = contract_problems(sim, base)
    print()
    if problems:
        print("Problemas de contrato:")
        print("\n".join(f"  - {p}" for p in problems))
    else:
        print("Contrato: todas as tabelas da base batem com generator/contract.yaml.")
    return 0 if report["ok"].all() and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
