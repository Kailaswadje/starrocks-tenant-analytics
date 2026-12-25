-- Singular test: for every tenant, mart revenue must equal staging revenue (within a cent).
with staged as (
    select tenant_id, sum(amount) as total from {{ ref('stg_orders') }} group by tenant_id
),
marted as (
    select tenant_id, sum(revenue) as total from {{ ref('mart_tenant_monthly_revenue') }} group by tenant_id
)
select s.tenant_id, s.total as staged_total, m.total as mart_total
from staged s
left join marted m on s.tenant_id = m.tenant_id
where m.total is null or abs(s.total - m.total) > 0.01
