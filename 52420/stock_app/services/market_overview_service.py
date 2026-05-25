"""
MarketOverviewService — 市场总览业务逻辑

  get_dashboard_data  — 一次性获取仪表盘所有数据
  calc_sentiment      — 情绪温度计计算
  get_sector_ranking  — 板块涨跌排名

纯业务逻辑,不 import tkinter。
"""
from ..integrations.eastmoney import fetch_sectors
from ..repositories.market_overview_repository import market_overview_repo


class MarketOverviewService:

    def __init__(self, repo=None):
        self._repo = repo or market_overview_repo

    def get_dashboard_data(self, sector_type="concept", force_refresh=False):
        """一次性获取仪表盘所有数据。"""
        indices = self._repo.fetch_indices(force_refresh=force_refresh)
        breadth = self._repo.compute_breadth(force_refresh=force_refresh)
        sentiment = self.calc_sentiment(breadth)
        top_sectors, bottom_sectors = self.get_sector_ranking(sector_type, force_refresh=force_refresh)
        timeline = self._repo.fetch_limit_up_timeline(force_refresh=force_refresh)
        return {
            "indices": indices,
            "breadth": breadth,
            "sentiment": sentiment,
            "top_sectors": top_sectors,
            "bottom_sectors": bottom_sectors,
            "timeline": timeline,
        }

    def calc_sentiment(self, breadth):
        """
        计算情绪温度计 (0-100)。
        Returns: dict keys: score, level, color_key, details
        """
        if isinstance(breadth, dict) and "error" in breadth:
            return {"score": 50, "level": "未知", "color_key": "dim", "details": {}}

        up = breadth.get("up_count", 0)
        down = breadth.get("down_count", 0)
        total = breadth.get("total_count", 1) or 1
        lu = breadth.get("limit_up_count", 0)
        ld = breadth.get("limit_down_count", 0)
        up_ratio = breadth.get("up_ratio", 0.5)

        # 上涨占比贡献 (0-30)
        ratio_score = min(up_ratio / 0.5, 2) * 15
        ratio_score = min(ratio_score, 30)

        # 涨停跌停比贡献 (0-40)
        if ld == 0:
            lu_score = min(lu / 5, 1) * 40
        else:
            lu_score = min(lu / max(ld, 1), 3) / 3 * 40

        # 涨跌差贡献 (0-30)
        diff_score = ((up - down) / total + 1) / 2 * 30
        diff_score = max(0, min(30, diff_score))

        score = int(ratio_score + lu_score + diff_score)
        score = max(0, min(100, score))

        if score >= 80:
            level, color_key = "狂热", "red"
        elif score >= 60:
            level, color_key = "乐观", "orange"
        elif score >= 40:
            level, color_key = "中性", "yellow"
        elif score >= 20:
            level, color_key = "谨慎", "accent"
        else:
            level, color_key = "恐慌", "green"

        return {
            "score": score,
            "level": level,
            "color_key": color_key,
            "details": {
                "上涨占比": f"{ratio_score:.0f}/30",
                "涨停比": f"{lu_score:.0f}/40",
                "涨跌差": f"{diff_score:.0f}/30",
            },
        }

    def get_sector_ranking(self, sector_type="concept", top_n=5, bottom_n=5, force_refresh=False):
        """板块涨跌排名。"""
        sectors = self._repo.fetch_sectors(sector_type, force_refresh=force_refresh)
        if isinstance(sectors, dict) and "error" in sectors:
            return [], []
        if not sectors:
            return [], []

        # 过滤有效涨幅
        valid = [s for s in sectors if s.get("change_pct") is not None]
        valid.sort(key=lambda x: x["change_pct"], reverse=True)
        top = valid[:top_n]
        bottom = valid[-bottom_n:] if len(valid) > bottom_n else []
        bottom.reverse()
        return top, bottom
