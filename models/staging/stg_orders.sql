select
    order_id,
    tenant_id,
    customer_id,
    order_date,
    status      as order_status,
    region,
    amount
from {{ source('lab', 'orders') }}
