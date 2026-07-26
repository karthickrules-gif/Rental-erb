"""
Run once after loading database/01_schema_auth.sql to replace the
placeholder password hashes with a real bcrypt hash.

All 5 demo users share the password:  Passw0rd!

Usage:
    python seed_data.py
"""

import bcrypt
import pymysql
from config.settings import Config


def run():
    cfg = Config()
    conn = pymysql.connect(
        host=cfg.DB_HOST,
        port=cfg.DB_PORT,
        user=cfg.DB_USER,
        password=cfg.DB_PASSWORD,
        database=cfg.DB_NAME,
    )
    password_hash = bcrypt.hashpw(b"Passw0rd!", bcrypt.gensalt()).decode()

    with conn.cursor() as cur:
        cur.execute(
            "UPDATE users SET password_hash = %s WHERE password_hash = '__REPLACED_BY_SEED_SCRIPT__'",
            (password_hash,),
        )
    conn.commit()
    print(f"Updated {cur.rowcount} demo user(s) with a bcrypt-hashed password.")
    print("Demo login password for all seeded users: Passw0rd!")
    conn.close()


if __name__ == "__main__":
    run()
