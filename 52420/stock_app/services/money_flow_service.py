"""
MoneyFlowService — 资金流向业务逻辑

纯业务逻辑,不 import tkinter。
"""
from ..repositories.money_flow_repository import money_flow_repo


class MoneyFlowService:

    def __init__(self, repo=None):
        self._repo = repo or money_flow_repo

    def get_sector_flow_analysis(self, sector_type="concept"):
        """获取板块资金流向分析。"""
        sectors = self._repo.fetch_sector_flow(sector_type)
        if isinstance(sectors, dict) and "error" in sectors:
            return {"sectors": [], "error": sectors["error"]}
        if not sectors:
            return {"sectors": [], "total_inflow": 0, "total_outflow": 0, "net": 0}

        total_in = sum(s.get("main_inflow", 0) or 0 for s in sectors if (s.get("main_inflow", 0) or 0) > 0)
        total_out = sum(s.get("main_inflow", 0) or 0 for s in sectors if (s.get("main_inflow", 0) or 0) < 0)
        return {
            "sectors": sectors,
            "total_inflow": total_in,
            "total_outflow": total_out,
            "net": total_in + total_out,
        }

    def get_stock_flow_ranking(self, top_n=50, market="all"):
        """获取个股资金流向排行。"""
        stocks = self._repo.fetch_stock_flow(top_n, market)
        if isinstance(stocks, dict) and "error" in stocks:
            return []
        return stocks or []

    def get_flow_history(self, code, days=10):
        """获取资金流向历史趋势。"""
        return self._repo.fetch_flow_history(code, days) or []

    def build_bar_chart_data(self, flow_history):
        """将资金流向历史转换为柱状图数据。"""
        result = []
        for item in flow_history:
            date = item.get("date", "")
            main = item.get("main_inflow", 0) or 0
            color = "red" if main >= 0 else "green"
            result.append((date, main, color))
        return result
