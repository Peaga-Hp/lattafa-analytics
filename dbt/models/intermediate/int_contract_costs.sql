-- Costs of the whole contract, for the acquisition view (new contracts only): CMV at the cost of the signing month,
-- and transport estimated from the average freight per box actually invoiced to accounts of the same state, because
-- the deliveries of future months have not happened yet.
with items as (
    select i.contract_id, i.quantity, p.product_code
    from {{ ref('stg_billing__contract_items') }} i
    join {{ ref('stg_billing__b2b_products') }} p using (product_id)
),
boxes as (select contract_id, sum(quantity) as boxes from items group by 1),
box_freight as (
    select k.account_state, sum(f.freight_cost_brl) / sum(b.boxes) as per_box
    from {{ ref('stg_billing__invoices') }} v
    join {{ ref('stg_logistics__freight_charges') }} f using (invoice_id)
    join {{ ref('int_deals_contracts') }} k using (contract_id)
    join boxes b using (contract_id)
    group by 1
),
any_freight as (select avg(per_box) as per_box from box_freight),
cogs as (
    select i.contract_id, sum(i.quantity * c.unit_cost_brl) as monthly_cogs
    from items i
    join {{ ref('int_deals_contracts') }} k using (contract_id)
    join {{ ref('stg_finance__product_costs') }} c
      on c.product_code = i.product_code and c.cost_month = date_trunc('month', k.signed_on)::date
    where not k.is_legacy
    group by 1
)
select
    k.contract_id,
    g.monthly_cogs * k.term_months as cogs_brl,
    b.boxes * k.term_months * coalesce(f.per_box, a.per_box) as shipping_cost_brl
from {{ ref('int_deals_contracts') }} k
join cogs g using (contract_id)
join boxes b using (contract_id)
left join box_freight f on f.account_state = k.account_state
cross join any_freight a
