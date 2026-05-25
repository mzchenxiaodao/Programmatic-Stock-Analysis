"""
HeatmapService — 板块热力图业务逻辑

从 heatmap_tab.py 拆出的纯业务逻辑:
  - load_data: 数据加载 (缓存 → DB → API)
  - compute_stats: 统计计算
  - load_sector_detail: 板块成分股

不 import tkinter，通过 callback 返回结果。
"""
import time

from ..integrations.eastmoney.cached_api import (
    fetch_sectors, fetch_sector_stocks, get_last_update,
)
from ..core import cache_manager
from ..core.data_logger import data_logger


class HeatmapService:

    def load_data(self, sector_type="concept", top_n=200, force_refresh=False):
        """
        加载板块数据。
        Returns: (data_list, source_str) 或 (None, error_msg)
        """
        try:
            data, source = cache_manager.cached_api_call(
                fetch_sectors, "fetch_sectors", force_refresh,
                sector_type, top_n)
            return data, source
        except Exception as e:
            data_logger.error("heatmap", f"加载板块数据失败: {e}")
            return None, str(e)

    def load_from_db(self, sector_type="concept", top_n=200):
        """仅从数据库加载（首次启动不联网）。"""
        try:
            return cache_manager._load_from_db("fetch_sectors", sector_type, top_n)
        except Exception:
            data_logger.warning("heatmap", "从数据库加载板块数据失败")
            return None

    def load_sector_detail(self, sector_code, top_n=200):
        """加载板块成分股。"""
        try:
            return fetch_sector_stocks(sector_code, top_n=top_n)
        except Exception as e:
            data_logger.error("heatmap", f"加载成分股失败: {e}")
            return None

    def get_last_update_time(self):
        """获取最后更新时间。"""
        return get_last_update("fetch_sectors")

    def clear_cache(self):
        """清除板块缓存。"""
        cache_manager.clear_cache("fetch_sectors")

    @staticmethod
    def test_api(sector_type="concept", top_n=5):
        """
        测试 API 连通性。

        Returns:
            dict: {"ok": bool, "count": int, "error": str, "time_ms": int, "sample": str}
        """
        from ..integrations.eastmoney.sectors import fetch_sectors as raw_fetch
        result = {"ok": False, "count": 0, "error": "", "time_ms": 0, "sample": ""}
        t0 = time.time()
        try:
            data = raw_fetch(sector_type, top_n=top_n)
            elapsed = int((time.time() - t0) * 1000)
            result["time_ms"] = elapsed
            if isinstance(data, list):
                result["ok"] = True
                result["count"] = len(data)
                if data:
                    result["sample"] = f"{data[0].get('name','')} {data[0].get('change_pct',0)}%"
            elif isinstance(data, dict) and "error" in data:
                result["error"] = data["error"]
            else:
                result["error"] = f"返回类型异常: {type(data)}"
        except Exception as e:
            result["error"] = str(e)
            result["time_ms"] = int((time.time() - t0) * 1000)
        return result

    @staticmethod
    def compute_stats(sectors):
        """
        计算板块统计数据。纯函数，无副作用。

        Args:
            sectors: list[dict] 板块数据列表

        Returns:
            dict 包含 total, up, down, flat, avg_pct, score, ranges, top10, radar_labels, radar_values
        """
        if not sectors:
            return {}

        pcts = [s.get("change_pct", 0) or 0 for s in sectors]
        up = [p for p in pcts if p > 0]
        down = [p for p in pcts if p < 0]
        flat = [p for p in pcts if p == 0]

        ranges = {
            "大跌": len([p for p in pcts if p < -2]),
            "小跌": len([p for p in pcts if -2 <= p < 0]),
            "平盘": len([p for p in pcts if p == 0]),
            "小涨": len([p for p in pcts if 0 < p < 2]),
            "中涨": len([p for p in pcts if 2 <= p < 5]),
            "大涨": len([p for p in pcts if p >= 5]),
        }

        sorted_sectors = sorted(sectors, key=lambda s: s.get("change_pct", 0) or 0, reverse=True)
        top10 = sorted_sectors[:10]

        up_ratio = len(up) / len(pcts) if pcts else 0
        avg_pct = sum(pcts) / len(pcts) if pcts else 0
        strong_count = len([p for p in pcts if p >= 5])
        hot_count = len([p for p in pcts if p >= 3])
        score = min(100, int(
            up_ratio * 30 + min(avg_pct / 3, 1) * 25 +
            min(strong_count / 5, 1) * 25 + min(hot_count / 10, 1) * 20
        ))

        radar_labels = ["上涨占比", "平均涨幅", "强势数量", "热点集中", "成交活跃"]
        radar_values = [
            min(100, up_ratio * 130),
            min(100, max(0, avg_pct * 20 + 40)),
            min(100, strong_count / max(len(pcts) * 0.1, 1) * 100),
            min(100, hot_count / max(len(pcts) * 0.15, 1) * 100),
            min(100, len(up) / max(len(pcts), 1) * 120),
        ]

        stats = {
            "total": len(sectors), "up": len(up), "down": len(down), "flat": len(flat),
            "avg_pct": avg_pct, "max_pct": max(pcts) if pcts else 0,
            "min_pct": min(pcts) if pcts else 0, "score": score,
            "ranges": ranges, "top10": top10, "sorted": sorted_sectors,
            "radar_labels": radar_labels, "radar_values": radar_values,
        }

        data_logger.info("dashboard",
            f"统计完成: score={score}, up={len(up)}, down={len(down)}, "
            f"avg={avg_pct:.2f}%, max={max(pcts) if pcts else 0:.2f}%")

        return stats
