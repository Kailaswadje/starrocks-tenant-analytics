"""StarRocks access (MySQL protocol). Every query is parameterised."""
import os
import mysql.connector

def run_query(sql, params=()):
    conn = mysql.connector.connect(
        host=os.getenv("SR_HOST", "127.0.0.1"),
        port=int(os.getenv("SR_PORT", "9030")),
        user=os.getenv("SR_USER", "root"),
        password=os.getenv("SR_PASSWORD", ""),
        database="analytics",
    )
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()
