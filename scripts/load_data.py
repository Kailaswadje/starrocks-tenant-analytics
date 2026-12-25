"""Create the `lab` database and a multi-tenant `orders` table, then load synthetic orders.

Data is generated with a fixed seed, so every run loads identical rows.
3 tenants x 5000 orders = 15,000 rows. Each row carries a tenant_id.
"""
import random
from datetime import date, timedelta
from starrocks_conn import connect

TENANTS = ["acme", "globex", "initech"]
ORDERS_PER_TENANT = 5000
REGIONS = ["EMEA", "APAC", "AMER"]
STATUSES = ["F", "O", "P"]

DDL = """
CREATE TABLE IF NOT EXISTS lab.orders (
    order_id    BIGINT NOT NULL,
    tenant_id   VARCHAR(32) NOT NULL,
    customer_id INT NOT NULL,
    order_date  DATE NOT NULL,
    status      VARCHAR(1) NOT NULL,
    region      VARCHAR(8) NOT NULL,
    amount      DECIMAL(12,2) NOT NULL
)
PRIMARY KEY (order_id)
DISTRIBUTED BY HASH(order_id) BUCKETS 1
PROPERTIES ("replication_num" = "1")
"""

def main():
    rng = random.Random(42)
    conn = connect()
    cur = conn.cursor()
    cur.execute("CREATE DATABASE IF NOT EXISTS lab")
    cur.execute("DROP TABLE IF EXISTS lab.orders")
    cur.execute(DDL)

    rows, order_id = [], 0
    start = date(2024, 1, 1)
    for tenant in TENANTS:
        for _ in range(ORDERS_PER_TENANT):
            order_id += 1
            rows.append((
                order_id, tenant, rng.randint(1, 400),
                start + timedelta(days=rng.randint(0, 729)),
                rng.choice(STATUSES), rng.choice(REGIONS),
                round(rng.uniform(10, 2000), 2),
            ))

    sql = ("INSERT INTO lab.orders (order_id, tenant_id, customer_id, order_date, status, region, amount) "
           "VALUES (%s, %s, %s, %s, %s, %s, %s)")
    for i in range(0, len(rows), 1000):
        cur.executemany(sql, rows[i:i + 1000])
    conn.commit()

    cur.execute("SELECT tenant_id, COUNT(*), ROUND(SUM(amount), 2) FROM lab.orders GROUP BY tenant_id ORDER BY tenant_id")
    print("tenant, orders, total_amount")
    for r in cur.fetchall():
        print(r)
    cur.execute("SELECT COUNT(*) FROM lab.orders")
    print("total rows:", cur.fetchone()[0])

if __name__ == "__main__":
    main()
