"""
core/consecutive_limit — 连板识别算法

纯函数,无 UI 依赖。
"""
import os
import json
from pathlib import Path
from .paths import DIRS
from .data_logger import data_logger


def identify_consecutive_limit_ups(today_limit_ups, historical_snapshots):
    """
    交叉比对今日涨停股与历史数据,找出连板股。
    Args:
        today_limit_ups: list[dict] from fetch_limit_up_stocks()
        historical_snapshots: list[{date_key: str, limit_up_codes: set}]
    Returns: list[dict] sorted by streak descending, keys:
        code, name, streak, dates, status
    """
    if not today_limit_ups or not historical_snapshots:
        # 没有历史数据,默认全部为 1 板
        result = []
        for s in today_limit_ups:
            result.append({
                "code": s.get("code", ""),
                "name": s.get("name", ""),
                "streak": 1,
                "dates": [],
                "status": "active",
                "change_pct": s.get("change_pct", 0),
            })
        return result

    today_codes = {}
    for s in today_limit_ups:
        code = s.get("code", "")
        if code:
            today_codes[code] = s

    # 按日期从近到远排序
    sorted_snaps = sorted(historical_snapshots, key=lambda x: x.get("date_key", ""), reverse=True)

    result = []
    for code, stock in today_codes.items():
        streak = 1
        dates = []
        for snap in sorted_snaps:
            if code in snap.get("limit_up_codes", set()):
                streak += 1
                dates.append(snap["date_key"])
            else:
                break  # 连板中断
        result.append({
            "code": code,
            "name": stock.get("name", ""),
            "streak": streak,
            "dates": dates,
            "status": "active",
            "change_pct": stock.get("change_pct", 0),
        })

    result.sort(key=lambda x: (-x["streak"], -(x.get("change_pct", 0) or 0)))
    return result


def build_ladder_structure(consecutive_stocks):
    """
    按连板数分组,构建阶梯结构。
    Returns: dict {4: [...], 3: [...], 2: [...], 1: [...]}
    """
    ladder = {}
    for s in consecutive_stocks:
        streak = s["streak"]
        if streak not in ladder:
            ladder[streak] = []
        ladder[streak].append(s)
    return ladder


def load_historical_limit_up_codes(days=10):
    """
    从 sector_snapshots 中提取最近 N 天的涨停股代码。
    Returns: list[{date_key, limit_up_codes: set}]
    """
    snap_dir = DIRS.get("sector_snapshots")
    if not snap_dir or not snap_dir.exists():
        return []

    import time
    result = []
    today = time.strftime("%Y%m%d")

    # 列出所有快照文件
    files = sorted(snap_dir.glob("*.json"), reverse=True)
    for f in files[:days + 2]:  # 多取几天以防非交易日
        date_key = f.stem
        if date_key >= today:
            continue  # 跳过今日 (今日还没收盘)
        try:
            with open(f, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            # 从 radar_data 或 limit_up_list 中提取代码
            codes = set()
            radar = data.get("radar_data", [])
            for item in radar:
                code = item.get("code", "")
                if code:
                    codes.add(code)
            limit_list = data.get("limit_up_list", [])
            for item in limit_list:
                code = item.get("code", "")
                if code:
                    codes.add(code)
            if codes:
                result.append({"date_key": date_key, "limit_up_codes": codes})
        except Exception:
            data_logger.warning("consecutive_limit", "读取历史快照失败: {}".format(f.name))
            continue

        if len(result) >= days:
            break

    return result
