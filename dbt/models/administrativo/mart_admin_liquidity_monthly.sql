-- Current liquidity at the end of each month (step 3.6): current assets over current liabilities. The generator has no
-- balance sheet, so it is built from the flows, with stated assumptions:
--   cash        = opening cash (balanco_abertura seed) + the operating profit accumulated up to the month
--   receivables = card sales still to come in (each installment on the month after, 1x included, as with an acquirer)
--                 + the B2B invoices of the month (paid the month after)
--   stock       = distribution centre units at the end of the month at the month's unit cost
--   payables    = suppliers (imports received in the month), taxes, payroll, media and freight of the month, all paid
--                 the month after; plus the short-term loan of the seed
with admin as (select * from {{ ref('mart_admin_monthly') }}),
opening as (
    select coalesce(sum(valor) filter (where conta = 'caixa'), 0) as cash,
        coalesce(sum(valor) filter (where conta = 'emprestimos_cp'), 0) as loans
    from {{ ref('balanco_abertura') }}
),
cash as (
    select a.month, o.cash + sum(a.operating_profit) over (order by a.month) as cash, o.loans
    from admin a cross join opening o
),
card_sales as materialized (   -- card sales by month of sale and number of installments (small, read once)
    select date_trunc('month', date_day)::date as sale_month, installments, sum(net_revenue_brl) as amount
    from {{ ref('fct_orders') }}
    where payment_method = 'card' and status = 'paid'
    group by 1, 2
),
card as (
    select a.month, sum(s.amount * (s.installments - k.months)::numeric / s.installments) as card_receivables
    from admin a
    join card_sales s on s.sale_month <= a.month
    cross join lateral (select ((extract(year from a.month) - extract(year from s.sale_month)) * 12
        + extract(month from a.month) - extract(month from s.sale_month))::int as months) k
    where k.months < s.installments
    group by 1
),
invoices as (select competence_month as month, sum(amount) as b2b_receivables from {{ ref('stg_billing__invoices') }} group by 1),
stock as (
    select date_trunc('month', s.date_day)::date as month, sum(s.stock_close * c.unit_cost_brl) as stock
    from {{ ref('fct_ecom_stock_daily') }} s
    join {{ ref('stg_finance__product_costs') }} c on c.product_code = s.sku and c.cost_month = date_trunc('month', s.date_day)::date
    where s.date_day = (date_trunc('month', s.date_day) + interval '1 month - 1 day')::date
    group by 1
),
suppliers as (
    select date_trunc('month', p.received_on)::date as month, sum(p.quantity * c.unit_cost_brl) as suppliers
    from {{ ref('stg_logistics__purchase_orders') }} p
    join {{ ref('stg_finance__product_costs') }} c on c.product_code = p.sku and c.cost_month = date_trunc('month', p.received_on)::date
    where p.received_on is not null
    group by 1
),
sheet as (
    select a.month, c.cash, coalesce(k.card_receivables, 0) + coalesce(i.b2b_receivables, 0) as receivables,
        coalesce(s.stock, 0) as stock,
        coalesce(p.suppliers, 0) as suppliers, a.taxes as taxes_payable, a.commercial_team + a.other_payroll as payroll_payable,
        a.marketing + a.shipping_cost as other_payables, c.loans
    from admin a
    join cash c using (month)
    left join card k using (month)
    left join invoices i using (month)
    left join stock s using (month)
    left join suppliers p using (month)
)
select month, round(cash, 2) as cash, round(receivables, 2) as receivables, round(stock, 2) as stock,
    round(cash + receivables + stock, 2) as current_assets,
    round(suppliers, 2) as suppliers, round(taxes_payable, 2) as taxes_payable, round(payroll_payable, 2) as payroll_payable,
    round(other_payables, 2) as other_payables, round(loans, 2) as loans,
    round(suppliers + taxes_payable + payroll_payable + other_payables + loans, 2) as current_liabilities,
    round((cash + receivables + stock) / nullif(suppliers + taxes_payable + payroll_payable + other_payables + loans, 0), 4) as current_ratio
from sheet
