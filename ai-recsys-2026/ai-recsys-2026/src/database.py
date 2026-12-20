# -*- coding: utf-8 -*-
"""数据库初始化与基础查询：SQLite + CSV 示例数据导入。"""
import csv
import os
import sqlite3

import config


def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """建表；若商品表为空，则从 CSV 导入示例数据。"""
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY,
            title TEXT,
            category TEXT,
            condition TEXT,
            price REAL,
            description TEXT,
            keywords TEXT,
            seller_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            name TEXT
        );
        CREATE TABLE IF NOT EXISTS browsing (
            user_id INTEGER,
            product_id INTEGER,
            PRIMARY KEY (user_id, product_id)
        );
        """
    )
    count = cur.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        _load_csv(cur)
    conn.commit()
    conn.close()


def _load_csv(cur):
    products_csv = os.path.join(config.DATA_DIR, "products.csv")
    users_csv = os.path.join(config.DATA_DIR, "users.csv")
    with open(products_csv, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cur.execute(
                "INSERT INTO products VALUES (?,?,?,?,?,?,?,?)",
                (
                    int(row["id"]), row["title"], row["category"], row["condition"],
                    float(row["price"]), row["description"], row["keywords"],
                    int(row["seller_id"]),
                ),
            )
    with open(users_csv, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            uid = int(row["user_id"])
            cur.execute("INSERT OR IGNORE INTO users VALUES (?,?)", (uid, row["name"]))
            for pid in row["history"].split(";"):
                if pid.strip():
                    cur.execute(
                        "INSERT OR IGNORE INTO browsing VALUES (?,?)",
                        (uid, int(pid)),
                    )


def get_all_products():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM products ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_product(pid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_history(uid):
    conn = get_conn()
    rows = conn.execute(
        "SELECT product_id FROM browsing WHERE user_id=?", (uid,)
    ).fetchall()
    conn.close()
    return [r["product_id"] for r in rows]


def record_browse(uid, pid):
    conn = get_conn()
    conn.execute("INSERT OR IGNORE INTO browsing VALUES (?,?)", (uid, pid))
    conn.commit()
    conn.close()
