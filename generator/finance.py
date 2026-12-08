"""Finance (step 0.8): monthly payroll of the 65 people, the commissions tied to the contracts, the
monthly budget approved by the board, and the cost of goods sold (CMV) checked against B11.

Commissions follow the contract rules: each SDR earns a fixed amount per contract won from their
leads, and each closer earns a share of the contract value they sold. Both are paid in the month of
signing (K8), so the payroll reconciles with the contracts.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from generator.core import Sim, check_frame
from generator.marketing import ATTRIBUTION_ORDER, DAILY_B2B, PAID_STATUS, _naive, first_purchases, period_contracts

PAYROLL = "raw_finance.payroll_monthly"
BUDGET = "raw_finance.budget_monthly"
KPIS = ["receita_nova", "contratos_novos", "investimento_midia", "roas", "cac"]
SALES_TITLES = {"sdr": "SDR", "closer": "Closer", "sales_manager": "Gerente de vendas"}
EMPLOYED_COLUMNS = ["employee_id", "payroll_month", "area", "job_title", "base_salary", "commission",
                    "employer_charges"]


# --------------------------------------------------------------------------- payroll

def _won_contracts(sim: Sim, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Each contract with the SDR who owns its lead and the closer who owns its deal, and its month."""
    contracts = tables["raw_billing.contracts"][["deal_id", "signed_on", "total_value"]]
    deals = tables["raw_crm.deals"][["deal_id", "lead_id", "owner_user_id"]].rename(columns={"owner_user_id": "closer_id"})
    leads = tables["raw_crm.leads"][["lead_id", "owner_user_id"]].rename(columns={"owner_user_id": "sdr_id"})
    won = period_contracts(sim, contracts).merge(deals, on="deal_id").merge(leads, on="lead_id")
    won["payroll_month"] = _naive(won["signed_on"]).dt.to_period("M").dt.to_timestamp()
    return won


def _commercial_payroll(sim: Sim, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    team = sim.config["team"]
    months = pd.date_range(sim.start, sim.end, freq="MS")
    users = tables["raw_crm.users"].copy()
    users["hired_on"] = _naive(users["hired_on"])
    users["terminated_on"] = _naive(users["terminated_on"])

    cross = users.merge(pd.DataFrame({"payroll_month": months}), how="cross")
    month_end = cross["payroll_month"] + pd.offsets.MonthEnd(0)
    employed = (cross["hired_on"] <= month_end) & (cross["terminated_on"].isna() | (cross["terminated_on"] >= cross["payroll_month"]))

    won = _won_contracts(sim, tables)
    sdr_rate = team["salaries_brl"]["sdr"]["commission_per_won_contract"]
    closer_rate = team["salaries_brl"]["closer"]["commission_pct_of_contract"]
    sdr_comm = (won.groupby(["sdr_id", "payroll_month"]).size() * sdr_rate).rename("commission").reset_index()
    sdr_comm = sdr_comm.rename(columns={"sdr_id": "user_id"})
    closer_comm = (won.groupby(["closer_id", "payroll_month"])["total_value"].sum() * closer_rate).rename("commission").reset_index()
    closer_comm = closer_comm.rename(columns={"closer_id": "user_id"})
    commissions = pd.concat([sdr_comm, closer_comm], ignore_index=True).groupby(["user_id", "payroll_month"], as_index=False)["commission"].sum()

    # A commission on a contract signed after the seller left is paid in that month, with no salary
    # (the deal stays with the seller: the B2B step does not reassign it).
    rows = cross.assign(_employed=employed.to_numpy()).merge(commissions, on=["user_id", "payroll_month"], how="left")
    rows["commission"] = rows["commission"].fillna(0.0)
    rows = rows[rows["_employed"] | (rows["commission"] > 0)].copy()
    rows["base_salary"] = np.where(rows["_employed"], rows["role"].map(lambda r: team["salaries_brl"][r]["base"]), 0.0).astype(float)
    rows["area"] = "commercial"
    rows["job_title"] = rows["role"].map(SALES_TITLES)
    return rows[["employee_id", "payroll_month", "area", "job_title", "base_salary", "commission"]]


def _other_payroll(sim: Sim, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    team = sim.config["team"]
    months = pd.date_range(sim.start, sim.end, freq="MS")
    used = tables["raw_crm.users"]["employee_id"].str.removeprefix("MAT-").astype(int)
    next_number = int(used.max()) + 1
    people = []
    for role in team["other_roles"]:
        for _ in range(role["count"]):
            people.append({"employee_id": f"MAT-{next_number:04d}", "area": role["area"],
                           "job_title": role["job_title"], "base_salary": float(role["base_salary"])})
            next_number += 1
    people = pd.DataFrame(people)
    rows = people.merge(pd.DataFrame({"payroll_month": months}), how="cross")
    rows["commission"] = 0.0
    return rows[["employee_id", "payroll_month", "area", "job_title", "base_salary", "commission"]]


def build_payroll(sim: Sim, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    payroll = pd.concat([_commercial_payroll(sim, tables), _other_payroll(sim, tables)], ignore_index=True)
    payroll["employer_charges"] = (payroll["base_salary"] * sim.config["team"]["payroll_burden"]).round(2)
    for col in ("base_salary", "commission"):
        payroll[col] = payroll[col].round(2)
    return payroll.sort_values(["payroll_month", "employee_id"], kind="stable").reset_index(drop=True)[EMPLOYED_COLUMNS]


# --------------------------------------------------------------------------- budget

def build_budget(sim: Sim, tables: dict[str, pd.DataFrame], ledger: pd.DataFrame, payroll: pd.DataFrame) -> pd.DataFrame:
    """Monthly budget of the KPIs, by business line and channel. The board approves targets
    around what the plan delivers (config budget_target_noise, for all but ROAS). Targets follow the metric dictionary: B2C New Revenue
    is items - discounts - refunds, without shipping, and the B2C CAC divides by first-time buyers. The config
    ROAS values are measured on the total paid (with shipping and refunded orders), so the targets restate them."""
    rng = sim.rng("finance.budget")
    mk = sim.config["marketing"]
    months = pd.date_range(sim.start, sim.end, freq="MS")
    orders = tables["raw_shop.orders"]
    paid = orders[orders["status"].isin(PAID_STATUS)]
    contracts = period_contracts(sim, tables["raw_billing.contracts"])
    signed = _naive(contracts["signed_on"]).dt.to_period("M").dt.to_timestamp()
    kept = orders[orders["status"] == "paid"]       # refunds are total, so a refunded order leaves New Revenue
    b2c_rev = kept.groupby(_naive(kept["created_at"]).dt.to_period("M").dt.to_timestamp())["_net_brl"].sum()
    net_share = float(kept["_net_brl"].sum()) / float(paid["_total_brl"].sum())
    b2b_rev = contracts.groupby(signed)["total_value"].sum()
    b2b_count = contracts.groupby(signed).size()
    invoices = tables["raw_billing.invoices"]
    billed = invoices.groupby(_naive(pd.to_datetime(invoices["competence_month"])).dt.to_period("M").dt.to_timestamp())["amount"].sum()
    spend = ledger.assign(month=_naive(ledger["date"]).dt.to_period("M").dt.to_timestamp()).groupby(["channel", "month"])["spend_brl"].sum()
    first = first_purchases(tables)
    new_customers = first.groupby(_naive(first["created_at"]).dt.to_period("M").dt.to_timestamp()).size()
    commercial = payroll[payroll["area"] == "commercial"]
    commercial_cost = commercial["base_salary"] + commercial["commission"] + commercial["employer_charges"]
    commercial_by_month = commercial_cost.groupby(commercial["payroll_month"]).sum()

    noise = sim.config["finance"]["budget_target_noise"]

    def target(value: float) -> float:
        return round(float(value) * rng.uniform(1 - noise, 1 + noise), 2)

    plan_rng = sim.rng("finance.budget.plan")   # own stream, so the targets approved before step 3.2 do not move

    def plan_target(value: float, digits: int = 2) -> float:
        return round(float(value) * plan_rng.uniform(1 - noise, 1 + noise), digits)

    channel_business = {c: ("b2b" if c in DAILY_B2B + ["trade_shows"] else "b2c") for c in mk["channels"]}
    rows = []
    for m in months:
        b2c_month = float(b2c_rev.get(m, 0.0))
        b2b_month = float(b2b_rev.get(m, 0.0))
        b2c_media = float(sum(spend.get((c, m), 0.0) for c in ATTRIBUTION_ORDER))
        b2b_media = float(sum(spend.get((c, m), 0.0) for c in DAILY_B2B + ["trade_shows"]))
        rows.append(("receita_nova", "b2c", "all", target(b2c_month)))
        rows.append(("receita_nova", "b2b", "all", target(b2b_month)))
        rows.append(("receita_nova", "total", "all", target(b2c_month + b2b_month)))
        rows.append(("contratos_novos", "b2b", "all", target(b2b_count.get(m, 0))))
        for c in mk["channels"]:
            rows.append(("investimento_midia", channel_business[c], c, target(spend.get((c, m), 0.0))))
        rows.append(("investimento_midia", "b2c", "all", target(b2c_media)))
        rows.append(("investimento_midia", "b2b", "all", target(b2b_media)))
        for c in ATTRIBUTION_ORDER:
            rows.append(("roas", "b2c", c, round(float(mk["channels"][c]["roas"]) * net_share, 2)))
        cac_b2c = b2c_media / max(int(new_customers.get(m, 0)), 1)
        cac_b2b = (float(commercial_by_month.get(m, 0.0)) + b2b_media) / max(int(b2b_count.get(m, 0)), 1)
        rows.append(("cac", "b2c", "all", target(cac_b2c)))
        rows.append(("cac", "b2b", "all", target(cac_b2b)))
        # Step 3.2: Net New Revenue, New Profit, Monthly Revenue, Monthly Profit and ROI, planned from the revenue
        # plan and the board's margins (config budget_plan_margins).
        tax = sim.config["finance"]["tax_rate"]
        plan = sim.config["finance"]["budget_plan_margins"]
        new_rev = {"b2c": b2c_month, "b2b": b2b_month}
        month_rev = {"b2c": b2c_month, "b2b": float(billed.get(m, 0.0))}
        for line in ("b2c", "b2b"):
            rows.append(("receita_liquida_nova", line, "all", plan_target(new_rev[line] * (1 - tax))))
        rows.append(("receita_liquida_nova", "total", "all", plan_target((b2c_month + b2b_month) * (1 - tax))))
        for line in ("b2c", "b2b"):
            rows.append(("lucro_novo", line, "all", plan_target(new_rev[line] * plan["new_profit"][line])))
        rows.append(("lucro_novo", "total", "all",
                     plan_target(sum(new_rev[x] * plan["new_profit"][x] for x in ("b2c", "b2b")))))
        for line in ("b2c", "b2b"):
            rows.append(("receita_mensal", line, "all", plan_target(month_rev[line])))
        rows.append(("receita_mensal", "total", "all", plan_target(sum(month_rev.values()))))
        for line in ("b2c", "b2b"):
            rows.append(("lucro_mensal", line, "all", plan_target(month_rev[line] * plan["monthly_profit"][line])))
        rows.append(("lucro_mensal", "total", "all", plan_target(sum(month_rev.values()) * plan["monthly_profit"]["total"])))
        for line in ("b2c", "b2b", "total"):
            rows.append(("roi", line, "all", plan_target(plan["roi"][line], 4)))

    budget = pd.DataFrame(rows, columns=["kpi", "business_line", "channel", "target_value"])
    budget.insert(0, "budget_month", np.repeat(months.to_numpy(), len(rows) // len(months)))
    return budget[["budget_month", "kpi", "business_line", "channel", "target_value"]]


# --------------------------------------------------------------------------- build and checks

def build_finance(sim: Sim, tables: dict[str, pd.DataFrame], ledger: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Payroll and budget. `tables` holds the base, B2C, B2B and marketing outputs; `ledger` is the spend ledger."""
    payroll = build_payroll(sim, tables)
    budget = build_budget(sim, tables, ledger, payroll)
    return {PAYROLL: payroll, BUDGET: budget}


def contract_problems(sim: Sim, tables: dict[str, pd.DataFrame]) -> list[str]:
    problems = []
    for name in (PAYROLL, BUDGET):
        problems += check_frame(sim.contract, name, tables[name])
    return problems


def kpis(sim: Sim, tables: dict[str, pd.DataFrame], payroll: pd.DataFrame, ledger: pd.DataFrame) -> dict[str, float]:
    """B11 (CMV), B15 and B19, measured on the output tables (`tables` holds every table of the build)."""
    orders = tables["raw_shop.orders"]
    paid = orders[orders["status"].isin(PAID_STATUS)]
    items = tables["raw_shop.order_items"]
    products = tables["raw_shop.products"][["product_id", "sku"]]
    costs = tables["raw_finance.product_costs"]
    costs = costs[costs["_business"] == "b2c"][["product_code", "cost_month", "unit_cost_brl"]]

    line = items[items["order_id"].isin(paid["order_id"])].merge(paid[["order_id", "created_at"]], on="order_id")
    line = line.merge(products, on="product_id")
    line["month"] = _naive(line["created_at"]).dt.to_period("M").dt.to_timestamp()
    line = line.merge(costs.rename(columns={"cost_month": "month"}), left_on=["sku", "month"],
                      right_on=["product_code", "month"], how="left")
    cogs = float((line["unit_cost_brl"] * line["quantity"]).sum())
    # B11 is over the net revenue: after discounts and after the single tax rate (B10)
    gross = paid["_net_brl"].sum()
    net = gross * (1 - sim.config["finance"]["tax_rate"])
    commercial = payroll[payroll["area"] == "commercial"]
    commercial_cost = float((commercial["base_salary"] + commercial["commission"] + commercial["employer_charges"]).sum())
    contracts = period_contracts(sim, tables["raw_billing.contracts"])
    return {
        "cmv_sobre_receita_liquida_b2c": round(float(np.nansum(cogs)) / float(net), 4),
        "folha_comercial_total_brl": round(commercial_cost, 2),
        "comissao_sdr_brl": round(float(commercial.loc[commercial["job_title"] == "SDR", "commission"].sum()), 2),
        "comissao_closer_sobre_contratos": round(float(commercial.loc[commercial["job_title"] == "Closer", "commission"].sum()) / float(contracts["total_value"].sum()), 4),
        "cac_b2b_brl": round((commercial_cost + float(ledger.loc[ledger["channel"].isin(DAILY_B2B + ["trade_shows"]), "spend_brl"].sum()))
                             / len(contracts), 2),
        "valor_medio_contrato_brl": round(float(contracts["total_value"].mean()), 2),
    }
