# -*- coding: utf-8 -*-
"""混合推荐：基于内容的推荐 + 基于物品的协同过滤。"""
from collections import defaultdict

import config
from src import database
from src.retrieval import cosine, text_to_vector, product_text


def _content_sim_matrix(products):
    """商品两两内容相似度矩阵。"""
    vectors = {p["id"]: text_to_vector(product_text(p)) for p in products}
    ids = [p["id"] for p in products]
    sim = {}
    for i in ids:
        sim[i] = {}
        for j in ids:
            sim[i][j] = cosine(vectors[i], vectors[j])
    return sim


def _cf_sim_matrix():
    """基于浏览共现的物品协同过滤相似度。"""
    conn = database.get_conn()
    rows = conn.execute("SELECT user_id, product_id FROM browsing").fetchall()
    conn.close()
    user_items = defaultdict(set)
    for r in rows:
        user_items[r["user_id"]].add(r["product_id"])

    item_users = defaultdict(set)
    for uid, items in user_items.items():
        for pid in items:
            item_users[pid].add(uid)

    cf = defaultdict(dict)
    for i, u_i in item_users.items():
        for j, u_j in item_users.items():
            if i == j:
                continue
            inter = len(u_i & u_j)
            union = len(u_i | u_j)
            cf[i][j] = inter / union if union else 0.0
    return cf


def recommend(uid, top_k=None):
    """对用户做混合推荐；无浏览历史时按共现热度兜底。"""
    top_k = top_k or config.TOP_K
    products = database.get_all_products()
    history = database.get_user_history(uid)

    if not history:
        # 新用户冷启动：按被浏览次数返回热门商品
        conn = database.get_conn()
        rows = conn.execute(
            "SELECT product_id, COUNT(*) c FROM browsing GROUP BY product_id ORDER BY c DESC"
        ).fetchall()
        conn.close()
        hot = [r["product_id"] for r in rows]
        fallback = [p for p in products if p["id"] in hot]
        if len(fallback) < top_k:
            fallback += [p for p in products if p["id"] not in hot]
        return [{"score": 1.0, "product": p} for p in fallback[:top_k]]

    content_sim = _content_sim_matrix(products)
    cf_sim = _cf_sim_matrix()

    scored = []
    for p in products:
        if p["id"] in history:
            continue
        c_scores = [content_sim[h][p["id"]] for h in history]
        content_score = sum(c_scores) / len(c_scores) if c_scores else 0.0
        cf_scores = [cf_sim[h].get(p["id"], 0.0) for h in history]
        cf_score = sum(cf_scores) / len(cf_scores) if cf_scores else 0.0
        total = (
            config.CONTENT_WEIGHT * content_score
            + config.COLLAB_WEIGHT * cf_score
        )
        scored.append((total, p))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [{"score": round(s, 4), "product": p} for s, p in scored[:top_k]]
