# -*- coding: utf-8 -*-
"""基于AI的校园二手交易推荐系统 主程序。"""
from flask import Flask, jsonify, request, render_template_string

from src import database
from src import llm
from src import recommend
from src import retrieval

app = Flask(__name__)


@app.before_first_request
def _init():
    database.init_db()


@app.route("/")
def index():
    products = database.get_all_products()
    rows = "".join(
        f"<tr><td>{p['id']}</td><td>{p['title']}</td><td>{p['category']}</td>"
        f"<td>{p['condition']}</td><td>{p['price']}</td></tr>"
        for p in products
    )
    return render_template_string(
        """
        <h2>校园二手交易推荐系统</h2>
        <p><a href="/search?q=笔记本">语义检索示例</a> |
        <a href="/recommend?uid=101">个性化推荐示例</a></p>
        <table border="1" cellpadding="6">
        <tr><th>编号</th><th>标题</th><th>类别</th><th>成色</th><th>价格</th></tr>
        {{ rows|safe }}
        </table>
        """,
        rows=rows,
    )


@app.route("/products")
def products():
    return jsonify(database.get_all_products())


@app.route("/search")
def search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"results": []})
    products = database.get_all_products()
    results = retrieval.search(q, products)
    return jsonify({"query": q, "results": results})


@app.route("/recommend")
def recommend_page():
    uid = request.args.get("uid", type=int)
    if uid is None:
        return jsonify({"error": "缺少用户 uid"})
    results = recommend.recommend(uid)
    return jsonify({"user_id": uid, "results": results})


@app.route("/product/<int:pid>")
def product_detail(pid):
    p = database.get_product(pid)
    if not p:
        return jsonify({"error": "商品不存在"})
    database.record_browse(request.args.get("uid", type=int) or 0, pid)
    return jsonify(p)


@app.route("/api/description", methods=["POST"])
def api_description():
    data = request.get_json(force=True)
    desc = llm.generate_description(
        data.get("category", ""),
        data.get("condition", ""),
        data.get("price", ""),
        data.get("keywords", ""),
    )
    return jsonify({"description": desc})


@app.route("/api/reply", methods=["POST"])
def api_reply():
    data = request.get_json(force=True)
    reply = llm.generate_reply(data.get("role", "buyer"), data.get("context", ""))
    return jsonify({"reply": reply})


if __name__ == "__main__":
    database.init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
