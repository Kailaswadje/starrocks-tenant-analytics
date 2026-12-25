"""Shared connection helper (StarRocks speaks the MySQL protocol on port 9030)."""
import mysql.connector

def connect(database=None):
    return mysql.connector.connect(
        host="127.0.0.1", port=9030, user="root", password="", database=database,
    )
