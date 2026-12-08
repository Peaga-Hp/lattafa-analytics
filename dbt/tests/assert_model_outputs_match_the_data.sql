-- The model outputs must belong to the data now in the warehouse, and be coherent. Any row returned is a failure.
with data_end as (select date '{{ var("data_end") }}' as day)
select 'alert series differs from the revenue of the day' as problem, m.date_day as at
from {{ ref('mart_daily_alerts') }} m
left join {{ ref('ml_b2c_daily') }} d using (date_day)
where d.date_day is null or abs(m.actual - d.revenue) > 0.01
union all
select 'alert inside its own band', date_day
from {{ ref('mart_daily_alerts') }}
where is_alert and actual between lower_band and upper_band
union all
select 'day outside the band without alert', date_day
from {{ ref('mart_daily_alerts') }}
where not is_alert and (actual < lower_band - 0.01 or actual > upper_band + 0.01)
union all
select 'forecast band out of order', month
from {{ ref('mart_forecast') }}
where p50 is not null and not (p10 <= p50 and p50 <= p90)
union all
select 'forecast does not start right after the data', min(f.month)
from {{ ref('mart_forecast') }} f cross join data_end
where f.p50 is not null
group by data_end.day
having min(f.month) <> data_end.day + 1
