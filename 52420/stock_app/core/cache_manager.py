"""
core/cache_manager — 向后兼容 shim

实际实现已拆分到:
  cache/memory_cache  — TTL 内存缓存
  cache/cache_policy  — 缓存策略 + API 调用编排 + 数据库映射

本文件保留让所有 `from stock_app.core.cache_manager import xxx` 零改动。
"""
from ..cache.memory_cache import (
    CACHE_TTL, get_cached, set_cache, clear_cache, is_cache_valid, _cache_key,
)
from ..cache.cache_policy import (
    cached_api_call, set_prefer_db, check_stock_load_limit,
)
from .data_logger import data_logger

# 初始化数据库 (容错)
try:
    from . import database_manager as db
    db.init_db()
except Exception:
    data_logger.warning("cache_manager", "数据库初始化失败(缓存功能降级)")
