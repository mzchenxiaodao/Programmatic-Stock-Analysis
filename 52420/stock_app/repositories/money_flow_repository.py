"""
MoneyFlowRepository — 资金流向数据访问

通过 cached_api 层调用东方财富 API，利用 cache_manager 管理缓存。
"""
from ..integrations.eastmoney.cached_api import (
    fetch_sector_money_flow as _cached_sector_flow,
    fetch_stock_money_flow as _cached_stock_flow,
    fetch_money_flow_history as _cached_flow_history,
)


class MoneyFlowRepository:

    def fetch_sector_flow(self, sector_type="concept", top_n=50, force_refresh=False):
        return _cached_sector_flow(sector_type, top_n, force_refresh=force_refresh)

    def fetch_stock_flow(self, top_n=50, market="all", force_refresh=False):
        return _cached_stock_flow(top_n, market, force_refresh=force_refresh)

    def fetch_flow_history(self, code, days=10, force_refresh=False):
        return _cached_flow_history(code, days, force_refresh=force_refresh)


money_flow_repo = MoneyFlowRepository()
