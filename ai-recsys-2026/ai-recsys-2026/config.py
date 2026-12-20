# -*- coding: utf-8 -*-
"""系统配置：路径、大模型开关与参数。"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "recsys.db")

# 大模型配置：未配置 API_KEY 时，llm 模块自动走本地模板兜底，离线也可运行
LLM_ENABLED = False
LLM_API_KEY = ""
LLM_API_URL = ""
LLM_MODEL = "deepseek-chat"

# 推荐混合权重：内容推荐权重 + 协同过滤权重
CONTENT_WEIGHT = 0.6
COLLAB_WEIGHT = 0.4

# 语义检索返回条数
TOP_K = 5
