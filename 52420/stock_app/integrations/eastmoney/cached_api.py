"""
integrations.eastmoney.cached_api — 带缓存的 API 包装层

所有 Tab 应该从这里调用 API，而不是直接调用原始函数。
自动处理: 5分钟缓存 → API 调用 → 数据库存储 → 失败回退数据库。
"""
from ...core.cache_manager import cached_api_call, check_stock_load_limit
from ...core.data_logger import data_logger

from .sectors import fetch_sectors as _fetch_sectors
from .sectors import fetch_sector_stocks as _fetch_sector_stocks
from .limit_up import fetch_limit_up_stocks as _fetch_limit_up_stocks
from .market import fetch_all_market_stocks as _fetch_all_market_stocks
from .market_overview import fetch_market_indices as _fetch_market_indices
from .market_overview import fetch_market_breadth as _fetch_market_breadth
from .market_overview import fetch_limit_up_timeline as _fetch_limit_up_timeline
from .money_flow import fetch_sector_money_flow as _fetch_sector_money_flow
from .money_flow import fetch_stock_money_flow as _fetch_stock_money_flow
from .money_flow import fetch_money_flow_history as _fetch_money_flow_history
from .dragon_tiger import fetch_dragon_tiger_list as _fetch_dragon_tiger_list
from .dragon_tiger import fetch_dragon_tiger_detail as _fetch_dragon_tiger_detail
from .dragon_tiger import fetch_institution_ranking as _fetch_institution_ranking


def fetch_sectors(sector_type="concept", top_n=200, force_refresh=False):
    """获取板块列表 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_sectors, "fetch_sectors", force_refresh,
        sector_type, top_n)
    return data


def fetch_sector_stocks(sector_code, top_n=200, force_refresh=False):
    """获取板块成分股 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_sector_stocks, "fetch_sector_stocks", force_refresh,
        sector_code, top_n)
    return data


def fetch_limit_up_stocks(min_pct=9.5, max_pages=5, force_refresh=False):
    """获取涨停股 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_limit_up_stocks, "fetch_limit_up_stocks", force_refresh,
        min_pct, max_pages)
    return data


def fetch_all_market_stocks(force_refresh=False):
    """获取全市场快照 (带缓存,此接口较慢)。"""
    data, source = cached_api_call(
        _fetch_all_market_stocks, "fetch_all_market_stocks", force_refresh)
    return data


def fetch_market_indices(force_refresh=False):
    """获取主要指数 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_market_indices, "fetch_market_indices", force_refresh)
    return data


def fetch_market_breadth(force_refresh=False):
    """获取涨跌家数 (带缓存,较慢)。"""
    data, source = cached_api_call(
        _fetch_market_breadth, "fetch_market_breadth", force_refresh)
    return data


def fetch_limit_up_timeline(force_refresh=False):
    """获取涨停时间线 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_limit_up_timeline, "fetch_limit_up_timeline", force_refresh)
    return data


def fetch_sector_money_flow(sector_type="concept", top_n=50, force_refresh=False):
    """获取板块资金流向 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_sector_money_flow, "fetch_sector_money_flow", force_refresh,
        sector_type, top_n)
    return data


def fetch_stock_money_flow(top_n=50, market="all", force_refresh=False):
    """获取个股资金流向 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_stock_money_flow, "fetch_stock_money_flow", force_refresh,
        top_n, market)
    return data


def fetch_money_flow_history(code, days=10, force_refresh=False):
    """获取资金流向历史 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_money_flow_history, "fetch_money_flow_history", force_refresh,
        code, days)
    return data


def fetch_dragon_tiger_list(date_str=None, page=1, page_size=50, force_refresh=False):
    """获取龙虎榜 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_dragon_tiger_list, "fetch_dragon_tiger_list", force_refresh,
        date_str, page, page_size)
    return data


def fetch_dragon_tiger_detail(code, date_str=None, force_refresh=False):
    """获取龙虎榜个股明细 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_dragon_tiger_detail, "fetch_dragon_tiger_detail", force_refresh,
        code, date_str)
    return data


def fetch_institution_ranking(days=30, force_refresh=False):
    """获取机构排行 (带缓存)。"""
    data, source = cached_api_call(
        _fetch_institution_ranking, "fetch_institution_ranking", force_refresh,
        days)
    return data


def get_last_update(func_name):
    """获取某接口最后更新时间。"""
    from ...core.database_manager import get_last_update as _get_last
    table_map = {
        "fetch_sectors": "sectors",
        "fetch_limit_up_stocks": "limit_up",
        "fetch_market_indices": "market_indices",
        "fetch_sector_money_flow": "money_flow",
        "fetch_dragon_tiger_list": "dragon_tiger",
    }
    table = table_map.get(func_name)
    if table:
        return _get_last(table)
    return None


def get_cache_source_hint(func_name):
    """
    返回当前数据来源提示文案。
    用于 UI 状态栏显示。
    """
    from ...core.cache_manager import is_cache_valid
    if is_cache_valid(func_name):
        return "当前使用离线缓存数据"
    return ""
