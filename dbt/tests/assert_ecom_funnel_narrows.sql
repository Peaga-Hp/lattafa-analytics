-- Each step of the online funnel is at most the step before it, over the year of each channel.
select channel
from {{ ref('mart_ecom_funnel_daily') }}
group by 1
having not (sum(impressions) >= sum(clicks) and sum(clicks) >= sum(sessions) and sum(sessions) >= sum(add_to_cart)
            and sum(add_to_cart) >= sum(begin_checkout) and sum(begin_checkout) >= sum(orders_placed)
            and sum(orders_placed) >= sum(orders_paid))
