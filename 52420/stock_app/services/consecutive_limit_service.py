"""
ConsecutiveLimitService — 连板追踪业务逻辑

纯业务逻辑,不 import tkinter。
"""
import time
from ..core.consecutive_limit import (
    identify_consecutive_limit_ups, build_ladder_structure,
)
from ..core.data_logger import data_logger
from ..integrations.eastmoney.cached_api import fetch_limit_up_stocks
from ..repositories.consecutive_limit_repository import consecutive_limit_repo


class ConsecutiveLimitService:

    def __init__(self, repo=None):
        self._repo = repo or consecutive_limit_repo

    def get_today_streaks(self, force_refresh=False):
        """获取今日连板分析数据。"""
        # 先检查缓存
        today_key = time.strftime("%Y%m%d")
        if not force_refresh:
            cached = self._repo.load_streak_cache(today_key)
            if cached:
                return cached

        # 获取今日涨停股
        today_lu = fetch_limit_up_stocks(min_pct=9.5, force_refresh=force_refresh)
        if isinstance(today_lu, dict) and "error" in today_lu:
            return {"streaks": [], "ladder": {}, "error": today_lu["error"]}

        # 获取历史涨停数据
        historical = self._repo.get_historical_limit_up_codes(days=10)

        # 识别连板
        streaks = identify_consecutive_limit_ups(today_lu, historical)
        ladder = build_ladder_structure(streaks)

        result = {
            "streaks": streaks,
            "ladder": ladder,
            "total": len(streaks),
            "streak_counts": {
                k: len(v) for k, v in ladder.items()
            },
        }

        # 缓存结果
        try:
            self._repo.save_streak_cache(today_key, result)
        except Exception:
            data_logger.warning("consecutive_limit", "保存连板缓存失败: {}".format(today_key))

        return result

    def get_history_stats(self, days=30):
        """获取历史连板统计趋势。"""
        # 这里简化实现: 从缓存中读取历史数据
        result = []
        import time as _time
        for i in range(1, days + 1):
            date_key = _time.strftime(
                "%Y%m%d", _time.localtime(_time.time() - i * 86400))
            cached = self._repo.load_streak_cache(date_key)
            if cached:
                result.append({
                    "date": date_key,
                    "total": cached.get("total", 0),
                    "streak_counts": cached.get("streak_counts", {}),
                })
        return result
