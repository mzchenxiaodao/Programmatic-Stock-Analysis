"""
MarketOverviewRepository — 市场总览数据访问

通过 cached_api 层调用东方财富 API，利用 cache_manager 管理缓存/数据库。
"""
import time
from ..integrations.eastmoney.cached_api import (
    fetch_market_indices as _cached_indices,
    fetch_market_breadth as _cached_breadth,
    fetch_limit_up_timeline as _cached_timeline,
    fetch_sectors as _cached_sectors,
)


class MarketOverviewRepository:

    _CACHE_TTL = 30

    def __init__(self):
        self._index_cache = None
        self._breadth_cache = None
        self._timeline_cache = None
        self._sector_cache = {}  # sector_type -> (ts, data)

    def fetch_indices(self, force_refresh=False):
        """主要指数。"""
        return _cached_indices(force_refresh=force_refresh)

    def compute_breadth(self, force_refresh=False):
        """涨跌家数。"""
        return _cached_breadth(force_refresh=force_refresh)

    def fetch_limit_up_timeline(self, force_refresh=False):
        """涨停时间分布。"""
        return _cached_timeline(force_refresh=force_refresh)

    def fetch_sectors(self, sector_type="concept", top_n=200, force_refresh=False):
        """板块榜单。"""
        if not force_refresh:
            now = time.time()
            cached = self._sector_cache.get(sector_type)
            if cached and now - cached[0] < self._CACHE_TTL:
                return cached[1]
        data = _cached_sectors(sector_type, top_n=top_n, force_refresh=force_refresh)
        self._sector_cache[sector_type] = (time.time(), data)
        return data


# 全局单例
market_overview_repo = MarketOverviewRepository()
