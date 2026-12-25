with totals as (
    select tenant_id, customer_id, count(*) as orders, sum(amount) as revenue
    from {{ ref('stg_orders') }}
    group by tenant_id, customer_id
)
select
    tenant_id,
    customer_id,
    orders,
    revenue,
    rank() over (partition by tenant_id order by revenue desc) as rank_in_tenant
from totals
