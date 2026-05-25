"""
archive_manager — 每日归档管理

功能:
  - 每日 00:00 自动将当天数据归档到历史表
  - 历史数据不可覆盖
  - 支持按日期查询历史数据
  - 保留最近刷新时间
"""
import sqlite3
import threading
import time
from .data_logger import data_logger
from .database_manager import DB_PATH, _get_conn, TABLE_DEFS

_ARCHIVE_THREAD = None
_ARCHIVE_STOP = threading.Event()

# 归档表名: {table}_archive_{YYYYMMDD}
ARCHIVE_TABLES = [
    "sectors", "sector_stocks", "limit_up",
    "market_indices", "market_breadth",
    "money_flow", "dragon_tiger", "stocks_snapshot",
]


def _ensure_archive_table(conn, base_table, date_key):
    """确保归档表存在。"""
    archive_name = f"{base_table}_archive_{date_key}"
    if base_table in TABLE_DEFS:
        ddl = TABLE_DEFS[base_table].replace(base_table, archive_name)
        conn.execute(ddl)
    return archive_name


def archive_day(date_key=None):
    """
    将指定日期的数据归档到历史表。
    date_key=None 则归档昨天的数据。
    """
    if date_key is None:
        # 归档昨天
        yesterday_ts = time.time() - 86400
        date_key = time.strftime("%Y%m%d", time.localtime(yesterday_ts))

    conn = _get_conn()
    archived_count = 0
    try:
        for table in ARCHIVE_TABLES:
            try:
                # 检查当天表是否有数据
                row = conn.execute(
                    f"SELECT COUNT(*) FROM {table} WHERE date_key=?",
                    (date_key,)
                ).fetchone()
                if not row or row[0] == 0:
                    continue

                count = row[0]
                archive_name = _ensure_archive_table(conn, table, date_key)

                # 检查归档表是否已有数据 (防止重复归档)
                try:
                    exist = conn.execute(
                        f"SELECT COUNT(*) FROM {archive_name}"
                    ).fetchone()
                    if exist and exist[0] > 0:
                        data_logger.info("archive", f"归档表 {archive_name} 已有数据,跳过")
                        continue
                except sqlite3.OperationalError:
                    pass  # 表不存在,继续创建

                # 复制数据到归档表
                cols_row = conn.execute(f"PRAGMA table_info({table})").fetchall()
                col_names = [r[1] for r in cols_row]
                col_str = ",".join(col_names)

                conn.execute(
                    f"INSERT INTO {archive_name} ({col_str}) "
                    f"SELECT {col_str} FROM {table} WHERE date_key=?",
                    (date_key,)
                )
                archived_count += count
                data_logger.info("archive", f"已归档 {table} -> {archive_name}: {count} 条")

            except Exception as e:
                data_logger.error("archive", f"归档 {table} 失败: {e}")

        conn.commit()
        data_logger.info("archive", f"日期 {date_key} 归档完成,共 {archived_count} 条")
        return archived_count

    except Exception as e:
        data_logger.error("archive", f"归档流程异常: {e}")
        return 0
    finally:
        conn.close()


def query_archive(table, date_key, where=None, params=None, order_by=None, limit=None):
    """查询归档历史数据。"""
    archive_name = f"{table}_archive_{date_key}"
    conn = _get_conn()
    conn.row_factory = sqlite3.Row
    try:
        sql = f"SELECT * FROM {archive_name}"
        if where:
            sql += f" WHERE {where}"
        if order_by:
            sql += f" ORDER BY {order_by}"
        if limit:
            sql += f" LIMIT {limit}"
        rows = conn.execute(sql, params or []).fetchall()
        return [dict(r) for r in rows]
    except sqlite3.OperationalError:
        data_logger.warning("archive", f"归档表 {archive_name} 不存在")
        return []
    except Exception as e:
        data_logger.error("archive", f"查询归档失败: {e}")
        return []
    finally:
        conn.close()


def list_archive_dates():
    """列出所有有归档数据的日期。"""
    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%_archive_%'"
        ).fetchall()
        dates = set()
        for row in rows:
            name = row[0]
            parts = name.rsplit("_archive_", 1)
            if len(parts) == 2:
                dates.add(parts[1])
        return sorted(dates, reverse=True)
    except Exception as e:
        data_logger.error("archive", f"列出归档日期失败: {e}")
        return []
    finally:
        conn.close()


def get_archive_summary(date_key):
    """获取某日归档数据摘要。"""
    conn = _get_conn()
    try:
        summary = {}
        for table in ARCHIVE_TABLES:
            archive_name = f"{table}_archive_{date_key}"
            try:
                row = conn.execute(f"SELECT COUNT(*) FROM {archive_name}").fetchone()
                summary[table] = row[0] if row else 0
            except sqlite3.OperationalError:
                summary[table] = 0
        return summary
    except Exception as e:
        data_logger.error("archive", f"获取归档摘要失败: {e}")
        return {}
    finally:
        conn.close()


def _archive_scheduler():
    """凌晨自动归档调度器 (后台线程)。"""
    while not _ARCHIVE_STOP.is_set():
        now = time.localtime()
        # 计算距离下一个 00:05 的秒数
        if now.tm_hour == 0 and now.tm_min < 10:
            data_logger.info("archive", "触发每日归档...")
            archive_day()
            # 归档完睡 10 分钟防止重复
            for _ in range(600):
                if _ARCHIVE_STOP.is_set():
                    return
                time.sleep(1)
        else:
            # 每分钟检查一次
            for _ in range(60):
                if _ARCHIVE_STOP.is_set():
                    return
                time.sleep(1)


def start_archive_scheduler():
    """启动归档调度器 (程序启动时调用)。"""
    global _ARCHIVE_THREAD
    if _ARCHIVE_THREAD and _ARCHIVE_THREAD.is_alive():
        return
    _ARCHIVE_STOP.clear()
    _ARCHIVE_THREAD = threading.Thread(target=_archive_scheduler, daemon=True,
                                        name="archive-scheduler")
    _ARCHIVE_THREAD.start()
    data_logger.info("archive", "归档调度器已启动")


def stop_archive_scheduler():
    """停止归档调度器。"""
    _ARCHIVE_STOP.set()
    data_logger.info("archive", "归档调度器已停止")
