"""Print a demo JWT for a tenant.  Usage: python scripts/make_token.py acme"""
import os, sys, time
import jwt

secret = os.getenv("API_JWT_SECRET", "dev-only-secret-change-me")
tenant = sys.argv[1] if len(sys.argv) > 1 else "acme"
now = int(time.time())
print(jwt.encode({"sub": f"user@{tenant}", "tenant_id": tenant, "iat": now, "exp": now + 3600},
                 secret, algorithm="HS256"))
