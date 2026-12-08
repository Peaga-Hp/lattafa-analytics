-- Daily B2C revenue against what was expected the day before, with the alert of the day when there is one (step 2.8).
select
    e.date_day,
    e.actual::numeric(14, 2) as actual,
    e.expected::numeric(14, 2) as expected,
    e.lower_band::numeric(14, 2) as lower_band,
    e.upper_band::numeric(14, 2) as upper_band,
    a.date_day is not null as is_alert,
    a.direction,
    a.severity,
    a.deviation::numeric(8, 4) as deviation,
    a.episode,
    a.calendar_event,
    coalesce(a.first_time_event, false) as first_time_event
from {{ source('ml', 'b2c_expected') }} e
left join {{ source('ml', 'anomalies') }} a using (date_day)
