"""
cache_policy — 缓存策略 + API 调用编排 + 数据库映射

职责:
  - cached_api_call: 缓存 → 数据库 → API 三路回退编排
  - set_prefer_db: 离线模式开关
  - check_stock_load_limit: 个股加载限制 (UI 业务规则)
  - _save_to_db / _load_from_db: API 数据与数据库的映射
"""
import json
import time as _time

from ..core.data_logger import data_logger
from ..core import database_manager as db
from .memory_cache import get_cached, set_cache

# ═══════════════════════════════════════
# 离线模式开关
# ═══════════════════════════════════════
_prefer_db_for_reads = True
_STOCK_LOAD_LIMIT = 3


def set_prefer_db(enabled: bool):
    """设置是否优先使用数据库数据（不自动联网）。"""
    global _prefer_db_for_reads
    _prefer_db_for_reads = enabled


def check_stock_load_limit(count: int):
    """检查个股加载数量是否超限。"""
    if count > _STOCK_LOAD_LIMIT:
        msg = f"当前请求 {count} 只股票数据，可能较慢，是否继续？"
        data_logger.info("cache", f"个股加载限制触发: {count} 只 > {_STOCK_LOAD_LIMIT}")
        return True, msg
    return False, ""


# ═══════════════════════════════════════
# 核心: 三路回退编排
# ═══════════════════════════════════════
def cached_api_call(func, func_name: str, force_refresh: bool = False, *args, **kwargs):
    """
    带缓存的 API 调用封装。
    流程: 内存缓存 → 数据库 → API
    Returns: (data, source) 其中 source = "cache" / "db" / "api" / "empty"
    """
    # 1. 内存缓存
    if not force_refresh:
        hit, cached = get_cached(func_name, *args, **kwargs)
        if hit:
            return cached, "cache"

    # 2. 数据库 (离线模式)
    if _prefer_db_for_reads and not force_refresh:
        db_data = _load_from_db(func_name, *args, **kwargs)
        if db_data:
            data_logger.info("cache", f"自动模式，使用数据库数据: {func_name}")
            set_cache(func_name, db_data, *args, **kwargs)
            return db_data, "db"

    # 3. API
    data_logger.info("cache", f"调用 API: {func_name} args={str(args)[:80]}")
    try:
        data = func(*args, **kwargs)
    except Exception as e:
        data_logger.error("cache", f"API 调用异常: {func_name} -> {e}")
        data = None

    # 检查返回值有效性
    is_valid = False
    if data is not None:
        if isinstance(data, dict) and "error" in data:
            is_valid = False
            data_logger.warning("cache", f"API 返回错误: {func_name} -> {data.get('error')}")
        elif isinstance(data, list) and len(data) > 0:
            is_valid = True
        elif isinstance(data, dict) and len(data) > 0:
            is_valid = True

    # API 成功 → 存缓存 + 存数据库
    if is_valid:
        set_cache(func_name, data, *args, **kwargs)
        _save_to_db(func_name, data, *args, **kwargs)
        data_logger.info("cache", f"API 成功: {func_name}, {len(data) if isinstance(data, list) else 'dict'} 条")
        return data, "api"

    # API 失败 → 从数据库取
    db_data = _load_from_db(func_name, *args, **kwargs)
    if db_data:
        data_logger.warning("cache", f"API 失败,使用数据库缓存: {func_name}")
        set_cache(func_name, db_data, *args, **kwargs)
        return db_data, "db"

    data_logger.warning("cache", f"无可用数据: {func_name}")
    return data if data is not None else [], "empty"


# ═══════════════════════════════════════
# 数据库映射 (保存)
# ═══════════════════════════════════════
def _save_to_db(func_name: str, data, *args, **kwargs):
    """将 API 数据异步写入数据库。"""
    date_key = _time.strftime("%Y%m%d")
    now = _time.strftime("%Y-%m-%d %H:%M:%S")

    try:
        if func_name == "fetch_sectors" and isinstance(data, list):
            sector_type = args[0] if args else kwargs.get("sector_type", "concept")
            for s in data:
                db.enqueue_write("sectors",
                    ["date_key", "sector_type", "code", "name", "change_pct",
                     "amount", "main_inflow", "leader_name", "leader_pct", "raw_json", "updated_at"],
                    [date_key, sector_type, s.get("code", ""), s.get("name", ""),
                     s.get("change_pct", 0), s.get("amount", 0), s.get("main_inflow", 0),
                     s.get("leader_name", ""), s.get("leader_pct", 0),
                     json.dumps(s, ensure_ascii=False), now],
                    ["date_key", "sector_type", "code"])

        elif func_name == "fetch_sector_stocks" and isinstance(data, list):
            sector_code = args[0] if args else kwargs.get("sector_code", "")
            for s in data:
                db.enqueue_write("sector_stocks",
                    ["date_key", "sector_code", "code", "name", "change_pct",
                     "amount", "status", "raw_json", "updated_at"],
                    [date_key, sector_code, s.get("code", ""), s.get("name", ""),
                     s.get("change_pct", 0), s.get("amount", 0), s.get("status", ""),
                     json.dumps(s, ensure_ascii=False), now],
                    ["date_key", "sector_code", "code"])

        elif func_name == "fetch_limit_up_stocks" and isinstance(data, list):
            for s in data:
                db.enqueue_write("limit_up",
                    ["date_key", "code", "name", "change_pct", "amount",
                     "limit_up_time", "streak", "reason", "raw_json", "updated_at"],
                    [date_key, s.get("code", ""), s.get("name", ""),
                     s.get("change_pct", 0), s.get("amount", 0),
                     s.get("limit_up_time", ""), s.get("streak", 1),
                     s.get("reason", ""), json.dumps(s, ensure_ascii=False), now],
                    ["date_key", "code"])

        elif func_name == "fetch_market_indices" and isinstance(data, list):
            for s in data:
                db.enqueue_write("market_indices",
                    ["date_key", "code", "name", "price", "change_pct",
                     "change_amt", "amount", "raw_json", "updated_at"],
                    [date_key, s.get("code", ""), s.get("name", ""),
                     s.get("price", 0), s.get("change_pct", 0),
                     s.get("change_amt", 0), s.get("amount", 0),
                     json.dumps(s, ensure_ascii=False), now],
                    ["date_key", "code"])

        elif func_name == "fetch_market_breadth" and isinstance(data, dict):
            db.enqueue_write("market_breadth",
                ["date_key", "up_count", "down_count", "flat_count",
                 "limit_up_count", "limit_down_count", "total_count",
                 "up_ratio", "raw_json", "updated_at"],
                [date_key, data.get("up_count", 0), data.get("down_count", 0),
                 data.get("flat_count", 0), data.get("limit_up_count", 0),
                 data.get("limit_down_count", 0), data.get("total_count", 0),
                 data.get("up_ratio", 0), json.dumps(data, ensure_ascii=False), now],
                ["date_key"])

        elif func_name in ("fetch_sector_money_flow", "fetch_stock_money_flow") and isinstance(data, list):
            flow_type = "sector" if "sector" in func_name else "stock"
            for s in data:
                db.enqueue_write("money_flow",
                    ["date_key", "flow_type", "code", "name", "change_pct",
                     "main_inflow", "main_pct", "raw_json", "updated_at"],
                    [date_key, flow_type, s.get("code", ""), s.get("name", ""),
                     s.get("change_pct", 0), s.get("main_inflow", 0),
                     s.get("main_pct", 0), json.dumps(s, ensure_ascii=False), now],
                    ["date_key", "flow_type", "code"])

        elif func_name == "fetch_dragon_tiger_list" and isinstance(data, list):
            for s in data:
                db.enqueue_write("dragon_tiger",
                    ["date_key", "code", "name", "change_pct", "reason",
                     "buy_total", "sell_total", "net_amount", "raw_json", "updated_at"],
                    [date_key, s.get("code", ""), s.get("name", ""),
                     s.get("change_pct", 0), s.get("reason", ""),
                     s.get("buy_total", 0), s.get("sell_total", 0),
                     s.get("net_amount", 0), json.dumps(s, ensure_ascii=False), now],
                    ["date_key", "code"])

        elif func_name == "fetch_limit_up_timeline" and isinstance(data, list):
            for s in data:
                db.enqueue_write("limit_up_timeline",
                    ["date_key", "code", "name", "change_pct", "amount",
                     "limit_up_time", "streak", "reason", "raw_json", "updated_at"],
                    [date_key, s.get("code", ""), s.get("name", ""),
                     s.get("change_pct", 0), s.get("amount", 0),
                     s.get("limit_up_time", ""), s.get("streak", 1),
                     s.get("reason", ""), json.dumps(s, ensure_ascii=False), now],
                    ["date_key", "code"])

        elif func_name == "fetch_money_flow_history" and isinstance(data, list):
            code = args[0] if args else kwargs.get("code", "")
            for s in data:
                db.enqueue_write("money_flow_history",
                    ["date_key", "code", "flow_date", "main_inflow",
                     "super_large", "large", "mid", "small", "raw_json", "updated_at"],
                    [date_key, code, s.get("date", ""),
                     s.get("main_inflow", 0), s.get("super_large", 0),
                     s.get("large", 0), s.get("mid", 0), s.get("small", 0),
                     json.dumps(s, ensure_ascii=False), now],
                    ["date_key", "code", "flow_date"])

    except Exception as e:
        data_logger.error("cache", f"保存到数据库异常: {func_name} -> {e}")


# ═══════════════════════════════════════
# 数据库映射 (加载)
# ═══════════════════════════════════════
def _load_from_db(func_name: str, *args, **kwargs):
    """从数据库加载最近一次成功缓存的数据。"""
    date_key = _time.strftime("%Y%m%d")

    try:
        if func_name == "fetch_sectors":
            sector_type = args[0] if args else kwargs.get("sector_type", "concept")
            rows = db.query("sectors",
                           where="date_key=? AND sector_type=?",
                           params=[date_key, sector_type],
                           order_by="change_pct DESC")
            if rows:
                return [json.loads(r["raw_json"]) for r in rows if r.get("raw_json")]

        elif func_name == "fetch_sector_stocks":
            sector_code = args[0] if args else kwargs.get("sector_code", "")
            rows = db.query("sector_stocks",
                           where="date_key=? AND sector_code=?",
                           params=[date_key, sector_code])
            if rows:
                return [json.loads(r["raw_json"]) for r in rows if r.get("raw_json")]

        elif func_name == "fetch_limit_up_stocks":
            rows = db.query("limit_up",
                           where="date_key=?",
                           params=[date_key],
                           order_by="change_pct DESC")
            if rows:
                return [json.loads(r["raw_json"]) for r in rows if r.get("raw_json")]

        elif func_name == "fetch_market_indices":
            rows = db.query("market_indices",
                           where="date_key=?",
                           params=[date_key])
            if rows:
                return [json.loads(r["raw_json"]) for r in rows if r.get("raw_json")]

        elif func_name == "fetch_market_breadth":
            rows = db.query("market_breadth",
                           where="date_key=?",
                           params=[date_key])
            if rows and rows[0].get("raw_json"):
                return json.loads(rows[0]["raw_json"])

        elif func_name in ("fetch_sector_money_flow", "fetch_stock_money_flow"):
            flow_type = "sector" if "sector" in func_name else "stock"
            rows = db.query("money_flow",
                           where="date_key=? AND flow_type=?",
                           params=[date_key, flow_type],
                           order_by="main_inflow DESC")
            if rows:
                return [json.loads(r["raw_json"]) for r in rows if r.get("raw_json")]

        elif func_name == "fetch_dragon_tiger_list":
            trade_date = kwargs.get("date_str", "").replace("-", "") if kwargs.get("date_str") else date_key
            rows = db.query("dragon_tiger",
                           where="date_key=?",
                           params=[trade_date])
            if rows:
                return [json.loads(r["raw_json"]) for r in rows if r.get("raw_json")]

        elif func_name == "fetch_limit_up_timeline":
            rows = db.query("limit_up_timeline",
                           where="date_key=?",
                           params=[date_key],
                           order_by="limit_up_time ASC")
            if rows:
                return [json.loads(r["raw_json"]) for r in rows if r.get("raw_json")]

        elif func_name == "fetch_money_flow_history":
            code = args[0] if args else kwargs.get("code", "")
            days = args[1] if len(args) > 1 else kwargs.get("days", 10)
            rows = db.query("money_flow_history",
                           where="date_key=? AND code=?",
                           params=[date_key, code],
                           order_by="flow_date DESC",
                           limit=days)
            if rows:
                return [json.loads(r["raw_json"]) for r in rows if r.get("raw_json")]

    except Exception as e:
        data_logger.error("cache", f"从数据库加载失败: {func_name} -> {e}")

    return None
