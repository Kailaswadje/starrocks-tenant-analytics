# starrocks-tenant-analytics

A small multi-tenant analytics stack on **StarRocks** (Docker): synthetic orders for three tenants are
loaded into StarRocks, **dbt** builds staging views and mart tables with tests, and a **FastAPI** service
serves each tenant only its own rows, using the tenant from a verified JWT.

```
scripts/load_data.py  ->  lab.orders (StarRocks)  ->  dbt (stg_orders view, 2 mart tables)  ->  FastAPI (JWT tenant filter)
```

## What is in it

- `docker-compose.yml`: single-node StarRocks (`allin1-ubuntu:4.1.9`), memory capped at 3 GB.
- `scripts/load_data.py`: creates a `PRIMARY KEY` table and loads 3 tenants x 5,000 orders (fixed seed, so every run loads the same rows).
- dbt project (`dbt-starrocks`):
  - `stg_orders` (view)
  - `mart_tenant_monthly_revenue` and `mart_tenant_top_customers` (tables; the second uses a window function `rank()` per tenant)
  - generic tests (`unique`, `not_null`, `accepted_values`) and one singular test: per-tenant mart revenue must equal staging revenue.
- `api/`: FastAPI app. The tenant comes only from the JWT claim `tenant_id`; a tenant value in the URL is ignored; every SQL query is parameterised and filters on the token's tenant.

## Verified results

Run on a Windows 11 laptop (Docker Desktop, about 3.5 GB RAM for Docker), Python 3.12:

- StarRocks `4.1.9` started in Docker and answered queries.
- Data load: 15,000 rows (acme 5,000, globex 5,000, initech 5,000).
- `dbt build`: **PASS=11, WARN=0, ERROR=0** (1 view, 2 tables with 216 and 1,200 rows, 8 tests).
- `pytest tests_api`: **10 passed** (these tests mock the database).
- Live API check against StarRocks:
  - token for `acme` -> only `acme` rows (HTTP 200)
  - token for `globex` -> only `globex` rows (HTTP 200)
  - `acme` token with `?tenant=globex` in the URL -> still only `acme` rows
  - no token -> HTTP 401

## Run it yourself

Needs Docker and Python 3.12.

```
docker compose up -d
python -m venv .venv-sr
.venv-sr\Scripts\activate                 # Linux/macOS: source .venv-sr/bin/activate
pip install -r requirements.txt
python scripts/wait_ready.py              # waits until StarRocks is up (1-2 minutes)
python scripts/load_data.py
dbt build --profiles-dir .
python -m pytest tests_api -q
uvicorn api.main:app --port 8003
```

In a second terminal:

```
$acme = python scripts/make_token.py acme
curl.exe "http://127.0.0.1:8003/v1/customers/top?limit=3" -H "Authorization: Bearer $acme"
```

Stop with `docker compose down`.

## Limitations

- Synthetic data only; this shows the workflow, not production scale.
- Single node, replication factor 1, `root` user with no password. Local demo only.
- The JWT secret has a demo default (`API_JWT_SECRET`). Auth here is plain HS256 with a `tenant_id` claim, no roles or identity provider.
  The Keycloak/OIDC and RBAC work lives in a separate repo (`agent-platform-core`) and is not wired into this one.
- Tenant isolation is done in the API query layer (a `WHERE tenant_id = ...` on every query), not by StarRocks row-level security.
- The API tests mock the database; the live checks above were run by hand once and are not automated.
