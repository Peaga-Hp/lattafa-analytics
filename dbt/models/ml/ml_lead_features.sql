-- Lead scoring input (step 2.4): one row per lead that reached MQL. MQL is the moment of the score: every feature uses
-- only what was known by then. The label looks 120 days ahead and is empty while that window has not passed.
with leads as (
    select lead_id, created_at, mql_at, lead_source, company_type, store_count, state, utm_campaign
    from {{ ref('stg_crm__leads') }} where mql_at is not null
),
touches as (
    select l.lead_id,
        count(*) as activities,
        count(*) filter (where a.activity_type = 'call') as calls,
        count(*) filter (where a.activity_type = 'email') as emails,
        count(*) filter (where a.activity_type = 'whatsapp') as whatsapps,
        count(*) filter (where a.activity_type = 'meeting') as meetings,
        count(*) filter (where a.outcome in ('connected', 'replied', 'held')) as answered,
        min(a.occurred_at) as first_at,
        max(a.occurred_at) as last_at
    from leads l
    join {{ ref('stg_crm__activities') }} a on a.lead_id = l.lead_id and a.occurred_at <= l.mql_at
    group by 1
),
wins as (
    select lead_id, min(closed_at) as won_at from {{ ref('stg_crm__deals') }} where stage = 'won' group by 1
)
select
    l.lead_id,
    l.mql_at as scored_at,
    -- features
    l.lead_source,
    l.company_type,
    l.store_count,
    coalesce(l.state, '--') as state,
    coalesce(r.regiao, '--') as region,
    coalesce(l.utm_campaign, 'sem_campanha') as campaign,
    round(extract(epoch from l.mql_at - l.created_at)::numeric / 3600, 2) as hours_to_mql,
    round(extract(epoch from t.first_at - l.created_at)::numeric / 3600, 2) as first_response_hours,
    coalesce(t.activities, 0) as activities,
    coalesce(t.calls, 0) as calls,
    coalesce(t.emails, 0) as emails,
    coalesce(t.whatsapps, 0) as whatsapps,
    coalesce(t.meetings, 0) as meetings,
    coalesce(t.answered, 0) as answered,
    -- audit: the latest event behind the features
    t.last_at as last_activity_used_at,
    -- label
    l.mql_at + interval '120 days' < (date '{{ var("data_end") }}' + 1)::timestamp at time zone 'America/Sao_Paulo' as has_full_window,
    case when l.mql_at + interval '120 days' < (date '{{ var("data_end") }}' + 1)::timestamp at time zone 'America/Sao_Paulo'
         then coalesce(w.won_at <= l.mql_at + interval '120 days', false)::int end as won_within_120d
from leads l
left join touches t using (lead_id)
left join wins w using (lead_id)
left join {{ ref('uf_regiao') }} r on r.uf = l.state
