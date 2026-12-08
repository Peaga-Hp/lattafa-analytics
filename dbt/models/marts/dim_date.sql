with days as (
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
left join {{ ref('datas_sazonais') }} s on s.data = days.date_day
