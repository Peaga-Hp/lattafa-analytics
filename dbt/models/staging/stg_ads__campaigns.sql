select
    campaign_name,
    {{ clean_channel('channel', 'canal') }} as channel,
    business_line,
    start_date,
    end_date
from {{ source('raw_ads', 'campaigns') }}
