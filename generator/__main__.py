"""Command line of the generator.

    python -m generator                 # full scale, seed from the config
    python -m generator --scale 0.05    # sample mode, as in CI

It builds the base (step 0.5), the B2C simulation (step 0.6), the B2B simulation (step 0.7), the marketing and
finance (step 0.8), then checks volumes and the contract. With --write it dirties a copy and writes data/raw/ and the data profile (step 0.12).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
import time

from generator.b2b import build_b2b
from generator.b2b import contract_problems as b2b_problems
from generator.b2b import kpis as b2b_kpis
from generator.b2b import volume_report as b2b_volume_report
from generator.b2c import build_b2c, kpis
from generator.b2c import contract_problems as b2c_problems
from generator.b2c import volume_report as b2c_volume_report
from generator.base import build_base, contract_problems, volume_report
from generator.core import Sim, check_frame, merge_tables
from generator.dirt import apply_dirt
from generator.output import profile_markdown, write_raw
from generator.finance import build_finance
from generator.finance import contract_problems as finance_problems
from generator.finance import kpis as finance_kpis
from generator.marketing import build_marketing, spend_ledger
from generator.ecommerce import COUNT, PO, WEB, build_funnel, ecommerce_kpis
from generator.ecommerce import build_stock as build_cd_stock
from generator.pdv import STOCK, apply_pdv, build_stock, stock_kpis
from generator.marketing import contract_problems as marketing_problems
from generator.marketing import kpis as marketing_kpis


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="python -m generator")
    parser.add_argument("--seed", type=int, default=None, help="random seed (default: config meta.seed)")
    parser.add_argument("--scale", type=float, default=None, help="volume multiplier (default: config meta.scale)")
    parser.add_argument("--write", action="store_true", help="write the dirty export to data/raw and docs/data_profile.md")
    parser.add_argument("--out", default="data/raw", help="folder of the raw files")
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

    # marketing (0.8) and finance (0.8): they read every table built so far
    all_tables = merge_tables(base.tables, tables, b2b_tables)
    t3 = time.perf_counter()
    mk_tables = build_marketing(sim, base, tables, b2b_tables)
    all_tables.update(mk_tables)
    pdv_report = apply_pdv(all_tables)   # 3.3: no-campaign orders are counter sales at a PDV, with no freight
    all_tables.update(build_stock(sim, all_tables))   # 3.3 part 2: what enters each store's stock
    pdv_report.update(stock_kpis(all_tables))
    all_tables.update(build_cd_stock(sim, all_tables))   # 3.4: the e-commerce's distribution centre
    all_tables.update(build_funnel(sim, all_tables))     # 3.4: impressions, clicks and the site's funnel events
    pdv_report.update(ecommerce_kpis(all_tables))
    ledger = spend_ledger(sim, base.tables["raw_ads.campaigns"], all_tables)
    all_tables.update(build_finance(sim, all_tables, ledger))
    print(f"\nMarketing e finanças · {time.perf_counter() - t3:.1f} s")
    print()
    for name, value in pdv_report.items():
        print(f"  {name}: {value}")
    for name, value in marketing_kpis(sim, all_tables, ledger).items():
        print(f"  {name}: {value}")
    for name, value in finance_kpis(sim, all_tables, all_tables["raw_finance.payroll_monthly"], ledger).items():
        print(f"  {name}: {value}")

    problems = (contract_problems(sim, base) + b2c_problems(sim, tables) + b2b_problems(sim, b2b_tables)
                + marketing_problems(sim, all_tables) + finance_problems(sim, all_tables)
                + check_frame(sim.contract, STOCK, all_tables[STOCK])
                + [p for name in (PO, COUNT, WEB) for p in check_frame(sim.contract, name, all_tables[name])])
    print()
    if problems:
        print("Problemas de contrato:")
        print("\n".join(f"  - {p}" for p in problems))
    else:
        print("Contrato: todas as tabelas batem com generator/contract.yaml.")
    if args.write:
        dirty, dirt_report = apply_dirt(sim, all_tables)
        files = write_raw(dirty, Path(args.out))
        kp = {**kpis(tables), **b2b_kpis(sim, b2b_tables), **marketing_kpis(sim, all_tables, ledger),
              **finance_kpis(sim, all_tables, all_tables["raw_finance.payroll_monthly"], ledger)}
        Path("data").mkdir(exist_ok=True)
        Path("data/data_profile.md" if sim.scale != 1 else "docs/data_profile.md").write_text(
            profile_markdown(sim, files, kp, dirt_report), encoding="utf-8", newline="")
        print("", "Arquivos brutos em", args.out, ":", len(files), "tabelas,",
              f"{files['bytes'].sum() / 1e6:.1f} MB")
    ok = report["ok"].all() and b2c_report["ok"].all() and b2b_report["ok"].all() and not problems
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
