"""
core/journal — 复盘日记 CRUD + 搜索 + 盈亏统计

线程安全 (RLock), atomic write。
"""
import json
import os
import tempfile
import threading
import time
from .paths import DIRS
from .data_logger import data_logger

_JOURNAL_LOCK = threading.RLock()


def _journal_path(date_key):
    return DIRS["journal"] / f"{date_key}.json"


def _load_day(date_key):
    path = _journal_path(date_key)
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        data_logger.warning("journal", "读取日记数据失败: {}".format(date_key))
        return []


def _save_day(date_key, records):
    path = _journal_path(date_key)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_fd, tmp_path = tempfile.mkstemp(
        dir=str(path.parent), prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, str(path))
    except Exception:
        data_logger.warning("journal", "原子写入日记文件失败: {}".format(date_key))
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def save_entry(entry):
    """保存日记条目,返回 entry ID。"""
    with _JOURNAL_LOCK:
        date_key = entry.get("date", time.strftime("%Y%m%d"))
        records = _load_day(date_key)
        if not entry.get("id"):
            entry["id"] = f"{date_key}_{time.strftime('%H%M%S')}_{id(entry) % 10000:04d}"
        if not entry.get("created_at"):
            entry["created_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        entry["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        records.append(entry)
        _save_day(date_key, records)
        return entry["id"]


def load_day(date_key):
    """加载某天所有日记条目。"""
    with _JOURNAL_LOCK:
        return _load_day(date_key)


def list_dates():
    """所有有日记的日期,新→旧。"""
    journal_dir = DIRS["journal"]
    if not journal_dir.exists():
        return []
    files = sorted(journal_dir.glob("*.json"), reverse=True)
    return [f.stem for f in files]


def update_entry(date_key, entry_id, **kwargs):
    """更新条目字段。"""
    with _JOURNAL_LOCK:
        records = _load_day(date_key)
        for r in records:
            if r.get("id") == entry_id:
                r.update(kwargs)
                r["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                _save_day(date_key, records)
                return True
        return False


def delete_entry(date_key, entry_id):
    """删除条目。"""
    with _JOURNAL_LOCK:
        records = _load_day(date_key)
        new_records = [r for r in records if r.get("id") != entry_id]
        if len(new_records) < len(records):
            _save_day(date_key, new_records)
            return True
        return False


def search_entries(keyword, limit=100):
    """全文搜索日记。"""
    results = []
    for date_key in list_dates():
        records = load_day(date_key)
        for r in records:
            content = r.get("content", "") + r.get("title", "")
            if keyword.lower() in content.lower():
                r_copy = dict(r)
                r_copy["_date_key"] = date_key
                results.append(r_copy)
                if len(results) >= limit:
                    return results
    return results


def get_pnl_summary(date_key=None):
    """汇总盈亏。"""
    if date_key:
        records = load_day(date_key)
    else:
        records = []
        for dk in list_dates():
            records.extend(load_day(dk))

    total_pnl = 0
    wins = 0
    losses = 0
    trades = 0
    for r in records:
        pnl = r.get("pnl")
        if pnl is not None:
            trades += 1
            total_pnl += pnl
            if pnl > 0:
                wins += 1
            elif pnl < 0:
                losses += 1

    return {
        "total_pnl": total_pnl,
        "total_trades": trades,
        "win_count": wins,
        "loss_count": losses,
        "win_rate": round(wins / trades * 100, 1) if trades > 0 else 0,
        "avg_pnl": round(total_pnl / trades, 2) if trades > 0 else 0,
    }


def get_tag_distribution(days=30):
    """统计最近 N 天的标签分布。"""
    tag_counts = {}
    count = 0
    for date_key in list_dates():
        if count >= days:
            break
        records = load_day(date_key)
        for r in records:
            for tag in r.get("tags", []):
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        count += 1
    return tag_counts
