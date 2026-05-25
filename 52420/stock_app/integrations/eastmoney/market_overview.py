"""
integrations.eastmoney.market_overview — 市场总览数据接口

  fetch_market_indices    — 主要指数 (上证/深证/创业板/科创50/北证50)
  fetch_market_breadth    — 涨跌家数统计 (从全市场快照计算)
  fetch_limit_up_timeline — 涨停时间分布

所有函数使用 em_get() 统一节流/重试。
"""
import time
from ._http import em_get
from ...core.data_logger import data_logger

# ── 缓存 ──
_indices_cache = None
_breadth_cache = None
_CACHE_TTL = 30  # 秒


# ═══════════════════════════════════════════
# 主要指数
# ═══════════════════════════════════════════
_INDEX_LIST = [
    ("1.000001", "上证指数"),
    ("0.399001", "深证成指"),
    ("0.399006", "创业板指"),
    ("0.000688", "科创50"),
]


def fetch_market_indices():
    """
    获取主要指数实时数据。
    Returns: list[dict] keys: code, name, price, change_pct, change_amt, volume, amount
    """
    global _indices_cache
    if _indices_cache:
        ts, data = _indices_cache
        if time.time() - ts < _CACHE_TTL:
            return data

    try:
        codes = ",".join(c for c, _ in _INDEX_LIST)
        url = "http://push2.eastmoney.com/api/qt/ulist.np/get"
        params = {
            "fltt": "2",
            "invt": "2",
            "fields": "f2,f3,f4,f5,f6,f12,f14",
            "secids": codes,
            "_": int(time.time() * 1000),
        }
        resp = em_get(url, params=params, timeout=10, min_interval=0.3)
        data = resp.json()
        if not data or "data" not in data or not data["data"]:
            return []
        items = data["data"].get("diff", [])
        result = []
        for item in items:
            result.append({
                "code": str(item.get("f12", "")),
                "name": str(item.get("f14", "")),
                "price": item.get("f2", 0),
                "change_pct": item.get("f3", 0),
                "change_amt": item.get("f4", 0),
                "volume": item.get("f5", 0),
                "amount": item.get("f6", 0),
            })
        _indices_cache = (time.time(), result)
        return result
    except Exception as e:
        return []


# ═══════════════════════════════════════════
# 涨跌家数 (市场广度)
# ═══════════════════════════════════════════
def fetch_market_breadth():
    """
    计算全市场涨跌家数。
    Returns: dict keys:
        up_count, down_count, flat_count,
        limit_up_count, limit_down_count,
        total_count, up_ratio
    """
    global _breadth_cache
    if _breadth_cache:
        ts, data = _breadth_cache
        if time.time() - ts < _CACHE_TTL:
            return data

    try:
        from .market import fetch_all_market_stocks
        stocks = fetch_all_market_stocks()
        if isinstance(stocks, dict) and "error" in stocks:
            return {"error": stocks["error"]}
        up = down = flat = lu = ld = 0
        for s in stocks:
            pct = s.get("change_pct", 0) or 0
            if pct > 0:
                up += 1
            elif pct < 0:
                down += 1
            else:
                flat += 1
            if pct >= 9.5:
                lu += 1
            elif pct <= -9.5:
                ld += 1
        total = len(stocks) or 1
        result = {
            "up_count": up,
            "down_count": down,
            "flat_count": flat,
            "limit_up_count": lu,
            "limit_down_count": ld,
            "total_count": total,
            "up_ratio": round(up / total, 4),
        }
        _breadth_cache = (time.time(), result)
        return result
    except Exception as e:
        return {"error": str(e)}


# ═══════════════════════════════════════════
# 涨停时间分布
# ═══════════════════════════════════════════
def fetch_limit_up_timeline():
    """
    获取今日涨停股票的时间分布。
    Returns: list[dict] keys: code, name, limit_up_time, change_pct, amount
    """
    try:
        url = "http://push2ex.eastmoney.com/getTopicZTPool"
        params = {
            "ut": "7eea3edcaed734bea9cbfc24409ed989",
            "dpt": "wz.ztzt",
            "Ession": "topicZTPool",
            "date": time.strftime("%Y-%m-%d"),
            "_": int(time.time() * 1000),
        }
        resp = em_get(url, params=params, timeout=10, min_interval=0.5)
        data = resp.json()
        if not data or "data" not in data or not data["data"]:
            return []
        pool = data["data"].get("pool", [])
        result = []
        for item in pool:
            code = str(item.get("c", ""))
            result.append({
                "code": code.zfill(6) if code else "",
                "name": str(item.get("n", "")),
                "change_pct": item.get("zdp", 0),
                "amount": item.get("amount", 0),
                "limit_up_time": str(item.get("fbt", "")),
                "first_limit_up_time": str(item.get("fzt", "")),
                "status": str(item.get("zttj", {}).get("ct", "")),
                "streak": item.get("zttj", {}).get("days", 1),
                "reason": str(item.get("hybk", "")),
            })
        # 按涨停时间排序
        result.sort(key=lambda x: x.get("limit_up_time", ""))
        return result
    except Exception:
        data_logger.warning("eastmoney", "获取涨停时间分布失败")
        return []
