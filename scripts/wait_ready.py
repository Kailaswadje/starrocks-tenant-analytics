"""Wait until StarRocks answers queries and a backend node is alive."""
import sys, time
from starrocks_conn import connect

for attempt in range(60):
    try:
        conn = connect()
        cur = conn.cursor()
        cur.execute("SHOW BACKENDS")
        rows = cur.fetchall()
        cols = [c[0] for c in cur.description]
        alive = [dict(zip(cols, r)).get("Alive") for r in rows]
        if rows and all(str(a).lower() == "true" for a in alive):
            cur.execute("SELECT current_version()")
            print("StarRocks is ready, version:", cur.fetchone()[0])
            sys.exit(0)
    except Exception as exc:
        print(f"[{attempt}] not ready yet: {type(exc).__name__}")
    time.sleep(5)
print("Timed out waiting for StarRocks")
sys.exit(1)
