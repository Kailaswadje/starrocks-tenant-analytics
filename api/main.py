"""Tenant-scoped analytics API on top of the dbt marts in StarRocks.

The tenant is taken ONLY from the verified JWT (claim `tenant_id`). Any tenant value
sent in the query string is ignored, and every SQL query filters on the token's tenant.
"""
import os
import re

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Query

from . import db

JWT_SECRET = os.getenv("API_JWT_SECRET", "dev-only-secret-change-me")  # demo default
JWT_ALGORITHM = "HS256"
TENANT_RE = re.compile(r"^[a-z0-9_-]{1,32}$")

app = FastAPI(title="Tenant analytics API (StarRocks)")


def run_query(sql, params=()):
    # Looked up at call time so tests can replace it.
    return db.run_query(sql, params)


def current_tenant(authorization: str = Header(default="")) -> str:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail=f"Invalid token: {exc}")
    tenant = claims.get("tenant_id")
    if not isinstance(tenant, str) or not TENANT_RE.match(tenant):
        raise HTTPException(status_code=403, detail="Token has no valid tenant_id")
    return tenant


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/v1/revenue/monthly")
def monthly_revenue(limit: int = Query(12, ge=1, le=100), tenant: str = Depends(current_tenant)):
    rows = run_query(
        "SELECT tenant_id, order_month, region, orders, revenue "
        "FROM mart_tenant_monthly_revenue WHERE tenant_id = %s "
        "ORDER BY order_month DESC, region LIMIT %s",
        (tenant, limit),
    )
    return {"tenant": tenant, "rows": rows}


@app.get("/v1/customers/top")
def top_customers(limit: int = Query(5, ge=1, le=50), tenant: str = Depends(current_tenant)):
    rows = run_query(
        "SELECT tenant_id, customer_id, orders, revenue, rank_in_tenant "
        "FROM mart_tenant_top_customers WHERE tenant_id = %s AND rank_in_tenant <= %s "
        "ORDER BY rank_in_tenant, customer_id",
        (tenant, limit),
    )
    return {"tenant": tenant, "rows": rows}
