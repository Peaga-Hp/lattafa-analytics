"""Writes the star schema of step 1.6 (dbt/models/marts): 9 dimensions, 12 facts and marts.yml with the grain and
foreign key tests. The model list lives here so the SQL, the grain tests and the bus matrix cannot drift.

    python scripts/make_marts.py
"""

from pathlib import Path

import yaml

OUT = Path(__file__).resolve().parent.parent / "dbt" / "models" / "marts"


def sk(*cols: str) -> str:
    return "{{ dbt_utils.generate_surrogate_key([" + ", ".join(f'"{c}"' for c in cols) + "]) }}"


def channel(expr: str) -> str:
    return sk(expr) + " as channel_key"


def campaign(expr: str) -> str:
    return sk(f"coalesce({expr}, 'sem_campanha')") + " as campaign_key"


def geo(country: str, state: str) -> str:
    return sk(country, f"coalesce({state}, '--')") + " as geography_key"


def seller(expr: str) -> str:
    return sk(f"coalesce({expr}, 0)") + " as seller_key"


def local_date(col: str) -> str:
    return f"({col} at time zone 'America/Sao_Paulo')::date"


R = "{{{{ ref('{}') }}}}"


def ref(name: str) -> str:
    return R.format(name)


DIMS = {
    "dim_date": ("date_day", f"""with days as (
    select d::date as date_day from generate_series('2023-01-01'::date, '2027-12-31'::date, interval '1 day') d
)
select
    date_day,
    extract(year from date_day)::int as year,
    extract(quarter from date_day)::int as quarter,
    extract(month from date_day)::int as month,
    date_trunc('month', date_day)::date as month_start,
    extract(isodow from date_day)::int as weekday,
    extract(isodow from date_day) >= 6 as is_weekend,
    s.nome as seasonal_event
from days
left join {ref('datas_sazonais')} s on s.data = days.date_day
"""),
    "dim_channel": ("channel_key", f"""with codes as (
    select channel as code from {ref('stg_ads__campaigns')}
    union select lead_source from {ref('stg_crm__leads')}
    union select channel from {ref('stg_finance__budget_monthly')}
    union select 'pdv_fisico' union select 'nao_informado' union select 'all'
)
select
    {sk('code')} as channel_key,
    code as channel,
    code in (select channel from {ref('stg_ads__campaigns')}) as is_paid
from codes where code is not null
"""),
    "dim_geography": ("geography_key", f"""with places as (
    select country_code, state from {ref('stg_shop__customers')}
    union select 'BR', state from {ref('stg_crm__leads')}
    union select 'BR', state from {ref('stg_crm__accounts')}
    union select 'BR', null
)
select distinct
    {geo('p.country_code', 'p.state')},
    p.country_code,
    p.state,
    u.nome as state_name,
    u.regiao as region
from places p
left join {ref('uf_regiao')} u on u.uf = p.state and p.country_code = 'BR'
"""),
    "dim_campaign": ("campaign_key", f"""select {campaign('campaign_name')}, campaign_name, channel, business_line, start_date, end_date
from {ref('stg_ads__campaigns')}
union all
select {sk("'sem_campanha'")}, 'sem_campanha', null, null, null, null
"""),
    "dim_customer": ("customer_key", f"""select {sk('customer_id')} as customer_key, customer_id, email, full_name,
    {local_date('created_at')} as signup_date, country_code, state
from {ref('stg_shop__customers')}
"""),
    "dim_account": ("account_key", f"""select {sk('account_id')} as account_key, account_id, cnpj, account_type, state,
    {local_date('created_at')} as created_date
from {ref('stg_crm__accounts')}
union all
select {sk('0')}, 0, null, 'sem_conta', null, null
"""),
    "dim_product_b2c": ("product_key", f"""select {sk('product_id')} as product_key, product_id, sku, product_name, category,
    list_price_brl, launched_on
from {ref('stg_shop__products')}
"""),
    "dim_product_b2b": ("product_key", f"""select {sk('product_id')} as product_key, product_id, product_code, product_name,
    list_monthly_price
from {ref('stg_billing__b2b_products')}
"""),
    "dim_seller": ("seller_key", f"""select {seller('user_id')}, user_id, employee_id, full_name, role, hired_on, terminated_on
from {ref('stg_crm__users')}
union all
select {sk('0')}, 0, null, 'sem_vendedor', null, null, null
"""),
}

ORDERS = f"""from {ref('int_orders_enriched')} o
join {ref('stg_shop__customers')} c using (customer_id)"""
ORDER_DIMS = f"""o.order_date as date_day,
    {channel("coalesce(o.campaign_channel, 'pdv_fisico')")},
    {geo('c.country_code', 'c.state')},
    {sk('o.customer_id')} as customer_key,
    {campaign('o.utm_campaign')}"""


def account(expr: str) -> str:
    return sk(f"coalesce({expr}, 0)") + " as account_key"


LEAD_DEAL = f"""(select distinct on (lead_id) lead_id, deal_id, account_id from {ref('stg_crm__deals')} order by lead_id, deal_id)"""
# one row per deal with the date it reached each stage (step 2.1)
DEAL_DATES = f"""(select deal_id, max(deal_total_value) as deal_total_value,
        min(valid_from) filter (where stage = 'opportunity') as opportunity_at,
        min(valid_from) filter (where stage = 'proposal') as proposal_at,
        min(valid_from) filter (where stage = 'negotiation') as negotiation_at,
        min(valid_from) filter (where stage = 'won') as won_at,
        min(valid_from) filter (where stage = 'lost') as lost_at
    from {ref('int_deal_stage_periods')} group by 1)"""

# name -> (grain, {fk column: dimension}, sql)
FK = {"date_day": "dim_date", "channel_key": "dim_channel", "geography_key": "dim_geography", "customer_key": "dim_customer",
      "account_key": "dim_account", "seller_key": "dim_seller", "campaign_key": "dim_campaign"}
FACTS = {
    "fct_orders": (["order_id"], ["date_day", "channel_key", "geography_key", "customer_key", "campaign_key"], f"""select
    o.order_id,
    {ORDER_DIMS},
    o.status, o.currency, o.payment_method, o.installments, o.payment_attempts, o.item_lines, o.units, o.fx_rate_buy,
    o.net_revenue_brl, o.total_brl, o.freight_cost_brl
{ORDERS}
"""),
    "fct_order_items": (["order_id", "line_number"], ["date_day", "channel_key", "geography_key", "customer_key", "campaign_key", "product_key"], f"""select
    i.order_id, i.line_number,
    {ORDER_DIMS},
    {sk('i.product_id')} as product_key,
    o.status, i.quantity, i.unit_price,
    round(i.quantity * i.unit_price * o.fx_rate_buy, 2) as gross_amount_brl
from {ref('stg_shop__order_items')} i
join {ref('int_orders_enriched')} o using (order_id)
join {ref('stg_shop__customers')} c using (customer_id)
"""),
    "fct_payments": (["payment_id"], ["date_day", "channel_key", "customer_key"], f"""select
    p.payment_id, p.order_id,
    {local_date('p.created_at')} as date_day,
    {channel("coalesce(o.campaign_channel, 'pdv_fisico')")},
    {sk('o.customer_id')} as customer_key,
    p.attempt_number, p.method, p.installments, p.status, p.amount,
    round(p.amount * o.fx_rate_buy, 2) as amount_brl
from {ref('stg_shop__payments')} p
join {ref('int_orders_enriched')} o using (order_id)
"""),
    "fct_refunds": (["refund_id"], ["date_day", "channel_key", "geography_key", "customer_key", "campaign_key"], f"""select
    r.refund_id, r.order_id,
    {local_date('r.refunded_at')} as date_day,
    {channel("coalesce(o.campaign_channel, 'pdv_fisico')")},
    {geo('c.country_code', 'c.state')},
    {sk('o.customer_id')} as customer_key,
    {campaign('o.utm_campaign')},
    o.order_date, r.refund_type, o.currency, r.amount,
    round(r.amount * o.fx_rate_buy, 2) as amount_brl,
    round(o.net_revenue_brl * r.amount / o.total_amount, 2) as net_revenue_reversed_brl,
    round(o.shipping_fee * o.fx_rate_buy * r.amount / o.total_amount, 2) as shipping_fee_reversed_brl
from {ref('stg_shop__refunds')} r
join {ref('int_orders_enriched')} o using (order_id)
join {ref('stg_shop__customers')} c using (customer_id)
"""),
    "fct_leads": (["lead_id"], ["date_day", "channel_key", "geography_key", "account_key", "seller_key", "campaign_key"], f"""select
    l.lead_id,
    {local_date('l.created_at')} as date_day,
    {channel('l.lead_source')},
    {geo("'BR'", 'l.state')},
    {account('d.account_id')},
    {seller('l.owner_user_id')},
    {campaign('l.utm_campaign')},
    l.status, l.company_type, l.store_count,
    {local_date('l.mql_at')} as mql_date,
    {local_date('l.sql_at')} as sql_date,
    {local_date('l.converted_at')} as converted_date,
    {local_date('l.disqualified_at')} as disqualified_date,
    d.deal_id,
    {local_date('p.opportunity_at')} as opportunity_date,
    {local_date('p.proposal_at')} as proposal_date,
    {local_date('p.negotiation_at')} as negotiation_date,
    {local_date('p.won_at')} as won_date,
    {local_date('p.lost_at')} as lost_date,
    p.deal_total_value
from {ref('stg_crm__leads')} l
left join {LEAD_DEAL} d using (lead_id)
left join {DEAL_DATES} p on p.deal_id = d.deal_id
"""),
    "fct_deal_stage_changes": (["change_id"], ["date_day", "channel_key", "account_key", "seller_key"], f"""select
    s.change_id, s.deal_id,
    {local_date('s.changed_at')} as date_day,
    {channel('l.lead_source')},
    {account('d.account_id')},
    {seller('d.owner_user_id')},
    s.from_stage, s.to_stage, s.changed_at
from {ref('stg_crm__deal_stage_changes')} s
join {ref('stg_crm__deals')} d using (deal_id)
join {ref('stg_crm__leads')} l using (lead_id)
"""),
    "fct_activities": (["activity_id"], ["date_day", "channel_key", "account_key", "seller_key"], f"""select
    a.activity_id, a.lead_id, a.deal_id,
    {local_date('a.occurred_at')} as date_day,
    {channel('l.lead_source')},
    {account('d.account_id')},
    {seller('a.user_id')},
    a.activity_type, a.outcome, a.occurred_at
from {ref('stg_crm__activities')} a
join {ref('stg_crm__leads')} l using (lead_id)
left join {ref('stg_crm__deals')} d on d.deal_id = a.deal_id
"""),
    "fct_contracts": (["contract_id"], ["date_day", "channel_key", "geography_key", "account_key", "seller_key", "campaign_key"], f"""select
    c.contract_id, c.deal_id,
    c.signed_on as date_day,
    {channel("coalesce(c.lead_source, 'nao_informado')")},
    {geo("'BR'", 'c.account_state')},
    {account('c.account_id')},
    {seller('c.closer_user_id')},
    {campaign('l.utm_campaign')},
    c.is_legacy, c.start_month, c.term_months, c.discount_pct, c.total_value, c.canceled_on
from {ref('int_deals_contracts')} c
left join {ref('stg_crm__leads')} l using (lead_id)
"""),
    "fct_contract_months": (["contract_id", "line_number", "date_day"], ["date_day", "channel_key", "geography_key", "account_key", "product_key"], f"""select
    m.contract_id, i.line_number,
    m.month as date_day,
    {channel("coalesce(c.lead_source, 'nao_informado')")},
    {geo("'BR'", 'c.account_state')},
    {account('c.account_id')},
    {sk('i.product_id')} as product_key,
    m.is_active, i.quantity,
    case when m.billed_amount > 0 then i.monthly_amount else 0 end as billed_amount
from {ref('int_contracts_monthly')} m
join {ref('int_deals_contracts')} c using (contract_id)
join {ref('stg_billing__contract_items')} i using (contract_id)
where m.is_active
"""),
    "fct_marketing_spend": (["campaign_key", "date_day", "platform"], ["date_day", "channel_key", "campaign_key"], f"""select
    spend_date as date_day,
    {channel('channel')},
    {campaign('campaign_name')},
    platform, business_line,
    sum(spend_brl) as spend_brl
from {ref('int_marketing_spend_unified')}
group by 1, 2, 3, 4, 5
"""),
    "fct_payroll": (["area", "date_day"], ["date_day"], f"""select
    area,
    payroll_month as date_day,
    count(*) as people,
    sum(base_salary) as base_salary,
    sum(commission) as commission,
    sum(employer_charges) as employer_charges,
    sum(base_salary + commission + employer_charges) as total_cost
from {ref('stg_finance__payroll_monthly')}
group by 1, 2
"""),
    "fct_budget": (["kpi", "business_line", "channel_key", "seller_key", "date_day"], ["date_day", "channel_key", "seller_key"], f"""select
    budget_month as date_day, kpi, business_line,
    {channel('channel')},
    {sk('0')} as seller_key,
    target_value
from {ref('stg_finance__budget_monthly')}
union all
select
    target_month, kpi, 'b2b',
    {channel("'all'")},
    {seller('user_id')},
    target_value
from {ref('stg_crm__sales_targets')}
"""),
}


# Descriptions in Portuguese: they feed marts.yml (dbt docs) and docs/architecture.md.
DIM_DOCS = {
    "dim_date": "Um dia de 2023 a 2027, com mês, trimestre, fim de semana e data sazonal.",
    "dim_channel": "Canal de venda ou de origem. Inclui pdv_fisico (venda no balcão de uma loja física, o pedido sem campanha paga), nao_informado e all (metas gerais).",
    "dim_geography": "País e UF, com a região do Brasil.",
    "dim_campaign": "Campanha de mídia, com canal e linha de negócio. Inclui sem_campanha.",
    "dim_customer": "Cliente do e-commerce (B2C).",
    "dim_account": "Conta lojista (B2B), identificada pelo CNPJ. Inclui sem_conta.",
    "dim_product_b2c": "Produto do catálogo do e-commerce, com preço de tabela e data de lançamento.",
    "dim_product_b2b": "Plano mensal vendido aos lojistas.",
    "dim_seller": "Pessoa do time comercial (SDR, closer ou gerente). Inclui sem_vendedor.",
}

# fact -> (grain, type, content)
FACT_DOCS = {
    "fct_orders": ("pedido", "transacional", "Todos os status; receita líquida e total em BRL e custo do frete."),
    "fct_order_items": ("item de pedido", "transacional", "Quantidade, preço e valor bruto em BRL por produto."),
    "fct_payments": ("tentativa de pagamento", "transacional", "Método, parcelas, status e valor."),
    "fct_refunds": ("estorno ou chargeback", "transacional", "Data do estorno, valor devolvido, receita líquida e frete cobrado revertidos."),
    "fct_leads": ("lead", "snapshot acumulado", "Data de cada etapa do funil, do lead ao ganho ou perda, e valor do negócio."),
    "fct_deal_stage_changes": ("mudança de etapa de um negócio", "transacional", "Etapa de origem e de destino."),
    "fct_activities": ("atividade comercial", "transacional", "Tipo e resultado."),
    "fct_contracts": ("contrato", "transacional", "Valor total, prazo, desconto e cancelamento, na data da assinatura."),
    "fct_contract_months": ("item de contrato em um mês ativo", "snapshot periódico", "Valor faturado no mês."),
    "fct_marketing_spend": ("campanha, dia e plataforma", "transacional agregado", "Investimento em BRL."),
    "fct_payroll": ("área e mês", "snapshot periódico", "Pessoas, salários, comissões e encargos."),
    "fct_budget": ("KPI, linha de negócio, canal, vendedor e mês", "snapshot periódico", "Meta do orçamento e do time comercial."),
}


# dbt_expectations: ranges and distributions (step 1.7). They must hold at full scale and in the CI sample.
RANGES = {
    ("fct_orders", "net_revenue_brl"): [("expect_column_values_to_be_between", {"min_value": 1, "max_value": 30000}),
                                        ("expect_column_mean_to_be_between", {"min_value": 250, "max_value": 420})],
    ("fct_order_items", "quantity"): [("expect_column_values_to_be_between", {"min_value": 1, "max_value": 20})],
    ("fct_payments", "installments"): [("expect_column_values_to_be_between", {"min_value": 1, "max_value": 12})],
    ("fct_contracts", "term_months"): [("expect_column_values_to_be_between", {"min_value": 6, "max_value": 12})],
    ("fct_marketing_spend", "spend_brl"): [("expect_column_values_to_be_between", {"min_value": 0})],
}


def dim_of(fact: str, fk: str) -> str:
    return FK.get(fk) or ("dim_product_b2b" if fact == "fct_contract_months" else "dim_product_b2c")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    models = []
    for name, (key, sql) in DIMS.items():
        (OUT / f"{name}.sql").write_text(sql, encoding="utf-8", newline="\n")
        models.append({"name": name, "description": DIM_DOCS[name], "columns": [{"name": key, "data_tests": ["unique", "not_null"]}]})
    for name, (grain, fks, sql) in FACTS.items():
        (OUT / f"{name}.sql").write_text(sql, encoding="utf-8", newline="\n")
        cols = []
        for fk in fks:
            dim = dim_of(name, fk)
            cols.append({"name": fk, "data_tests": ["not_null", {"relationships": {"arguments": {
                "to": f"ref('{dim}')", "field": DIMS[dim][0]}}}]})
        for (model, column), tests in RANGES.items():
            if model == name:
                cols.append({"name": column, "data_tests": [{f"dbt_expectations.{t}": {"arguments": a}} for t, a in tests]})
        grain_text, kind, content = FACT_DOCS[name]
        models.append({"name": name, "description": f"Uma linha por {grain_text} ({kind}). {content}", "columns": cols, "data_tests": [
            {"dbt_utils.unique_combination_of_columns": {"arguments": {"combination_of_columns": grain}}}]})
    (OUT / "marts.yml").write_text(yaml.safe_dump({"version": 2, "models": models}, sort_keys=False, width=200),
                                   encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
