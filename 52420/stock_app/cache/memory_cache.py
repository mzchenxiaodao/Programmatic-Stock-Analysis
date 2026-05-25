"""
memory_cache — TTL 内存缓存

纯缓存逻辑，无数据库/网络依赖。
线程安全。
"""
import threading
import time

CACHE_TTL = 300  # 5 分钟 (秒)

_mem_cache: dict = {}
_mem_lock = threading.Lock()


def _cache_key(func_name: str, *args, **kwargs) -> str:
    """生成缓存 key。"""
    parts = [func_name] + [str(a) for a in args]
    parts += [f"{k}={v}" for k, v in sorted(kwargs.items())]
    return "|".join(parts)


def get_cached(func_name: str, *args, **kwargs):
    """检查内存缓存。命中返回 (True, data), 未命中返回 (False, None)。"""
    key = _cache_key(func_name, *args, **kwargs)
    with _mem_lock:
        entry = _mem_cache.get(key)
        if entry:
            ts, data = entry
            if time.time() - ts < CACHE_TTL:
                return True, data
    return False, None


def set_cache(func_name: str, data, *args, **kwargs):
    """写入内存缓存。"""
    key = _cache_key(func_name, *args, **kwargs)
    with _mem_lock:
        _mem_cache[key] = (time.time(), data)


def clear_cache(func_name: str = None):
    """清除缓存。func_name=None 清除全部。"""
    with _mem_lock:
        if func_name:
            to_del = [k for k in _mem_cache if k.startswith(func_name)]
            for k in to_del:
                del _mem_cache[k]
        else:
            _mem_cache.clear()


def is_cache_valid(func_name: str, *args, **kwargs) -> bool:
    """检查缓存是否还有效 (未过期)。"""
    key = _cache_key(func_name, *args, **kwargs)
    with _mem_lock:
        entry = _mem_cache.get(key)
        if entry:
            return time.time() - entry[0] < CACHE_TTL
    return False
