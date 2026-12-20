# -*- coding: utf-8 -*-
"""大模型调用封装：配置 API 时调用在线模型，否则使用本地模板兜底。"""
import json
import os

import config

PROMPT_DIR = os.path.join(config.BASE_DIR, "prompts")


def _load_prompt(name):
    path = os.path.join(PROMPT_DIR, name)
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def _call_llm(system_prompt, user_input):
    """调用大模型接口；未配置密钥时返回 None，由上层走兜底。"""
    if not config.LLM_ENABLED or not config.LLM_API_KEY:
        return None
    try:
        import requests

        resp = requests.post(
            config.LLM_API_URL,
            headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
            json={
                "model": config.LLM_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input},
                ],
                "temperature": 0.7,
            },
            timeout=10,
        )
        return resp.json()["choices"][0]["message"]["content"]
    except Exception:
        return None


def generate_description(category, condition, price, keywords):
    system = _load_prompt("description_prompt.txt")
    user_input = f"品类：{category}；成色：{condition}；价格：{price}；关键词：{keywords}"
    result = _call_llm(system, user_input)
    if result:
        return result
    # 本地模板兜底：保证离线可运行
    kw = "、".join([k for k in str(keywords).split(";") if k])
    return (
        f"【{category}｜{condition}】售价 {price} 元。"
        f"本人自用闲置，成色{condition}，相关特点包括{kw}，"
        f"可在校内当面交易、现场看货，价格可小刀，有意者留言联系。"
    )


def understand_query(query):
    system = _load_prompt("retrieval_prompt.txt")
    result = _call_llm(system, query)
    if result:
        try:
            return json.loads(result)
        except json.JSONDecodeError:
            pass
    # 兜底：原样作为关键词
    return {"category": "", "budget": "", "condition": "", "keywords": [query]}


def generate_reply(role, context):
    system = _load_prompt("chat_prompt.txt")
    result = _call_llm(system, f"身份：{role}；上下文：{context}")
    if result:
        return result
    if role == "buyer":
        return "你好，请问这件商品还在吗？方便的话可以看下实物细节图吗？"
    return "你好，商品还在的，具体情况可以看描述，需要的话随时联系我。"
