"""
DragonTigerService — 龙虎榜业务逻辑

纯业务逻辑,不 import tkinter。
"""
from ..repositories.dragon_tiger_repository import dragon_tiger_repo


class DragonTigerService:

    def __init__(self, repo=None):
        self._repo = repo or dragon_tiger_repo

    def get_daily_analysis(self, date_str=None):
        """获取每日龙虎榜分析数据。"""
        items = self._repo.fetch_daily_list(date_str)
        if isinstance(items, dict) and "error" in items:
            return {"items": [], "error": items["error"]}
        return {"items": items or []}

    def get_stock_detail(self, code, date_str=None):
        """获取个股龙虎榜席位明细。"""
        detail = self._repo.fetch_stock_detail(code, date_str)
        if isinstance(detail, dict) and "error" in detail:
            return {"buy_institutions": [], "sell_institutions": []}
        return detail or {"buy_institutions": [], "sell_institutions": []}

    def get_institution_ranking(self, days=30):
        """机构活跃度排行。"""
        return self._repo.fetch_institution_ranking(days) or []
