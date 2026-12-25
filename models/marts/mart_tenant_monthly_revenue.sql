select
    tenant_id,
    date_trunc('month', order_date)  as order_month,
    region,
    count(*)                         as orders,
    sum(amount)                      as revenue
from {{ ref('stg_orders') }}
group by tenant_id, date_trunc('month', order_date), region
