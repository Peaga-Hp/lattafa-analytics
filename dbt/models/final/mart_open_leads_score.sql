-- Leads still open, by score band and source (step 2.8), for the sales page.
select
    s.band,
    f.lead_source,
    count(*) as open_leads,
    avg(s.probability)::numeric(5, 4) as mean_probability
from {{ source('ml', 'lead_scores') }} s
join {{ ref('ml_lead_features') }} f using (lead_id)
where s.is_open
group by 1, 2
