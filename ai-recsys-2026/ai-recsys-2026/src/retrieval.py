# -*- coding: utf-8 -*-
"""轻量本地语义检索：字符 n-gram 哈希向量 + 余弦相似度。

课程设计阶段不依赖外部嵌入模型，使用字符二元组（bigram）构造可复现的
文本向量，离线即可运行；接入正式嵌入模型时只需替换 text_to_vector。
"""
import hashlib
import math

import config

DIM = 256


def _tokens(text):
    text = (text or "").lower()
    tokens = []
    # 中文与连续字符按 bigram 切分
    buf = ""
    for ch in text:
        if ch.isalnum():
            buf += ch
        else:
            if len(buf) >= 2:
                tokens.append(buf)
            elif buf:
                tokens.append(buf)
            buf = ""
    if len(buf) >= 2:
        tokens.append(buf)
    # 中文单字 bigram
    chinese = [ch for ch in text if "\u4e00" <= ch <= "\u9fff"]
    for i in range(len(chinese) - 1):
        tokens.append(chinese[i] + chinese[i + 1])
    return tokens


def text_to_vector(text):
    vec = [0.0] * DIM
    for tok in _tokens(text):
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        vec[h % DIM] += 1.0
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0:
        return vec
    return [v / norm for v in vec]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


def product_text(p):
    return " ".join(
        [p["title"], p["category"], p["condition"], p["description"], p["keywords"]]
    )


def search(query, products, top_k=None):
    """按语义相似度返回排序后的商品列表。"""
    top_k = top_k or config.TOP_K
    qv = text_to_vector(query)
    scored = []
    for p in products:
        pv = text_to_vector(product_text(p))
        scored.append((cosine(qv, pv), p))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [{"score": round(s, 4), "product": p} for s, p in scored[:top_k] if s > 0]
