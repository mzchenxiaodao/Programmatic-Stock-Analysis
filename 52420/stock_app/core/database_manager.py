"""
database_manager — SQLite 本地数据库管理

结构已拆分:
  database/schema.py     — 表结构定义 (DDL)
  database/migrations.py — 自动迁移逻辑
  本文件                 — 连接管理 + 异步写入 + 查询 (保留所有公共 API)

数据库路径: data/cache/market_data.db
"""
import sqlite3
import threading
import time
from .paths import DIRS
from .data_logger import data_logger
from ..database.schema import TABLE_DEFS, INDEX_DEFS
from ..database.migrations import migrate_tables as _migrate_tables

DB_PATH = DIRS["output"].parent / "cache" / "market_data.db"

_WRITE_QUEUE = []
_WRITE_LOCK = threading.Lock()
_WRITE_THREAD = None
_WRITE_STOP = threading.Event()


def _get_conn():
    """获取当前线程的 SQLite 连接 (线程局部)。"""
    conn = sqlite3.connect(str(DB_PATH), timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def init_db():
    """初始化数据库,创建所有表和索引。兼容旧数据库 (自动迁移)。"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = _get_conn()
    try:
        # 检查现有表结构,必要时迁移
        _migrate_tables(conn)

        for table_name, ddl in TABLE_DEFS.items():
            conn.execute(ddl)
        for idx in INDEX_DEFS:
            try:
                conn.execute(idx)
            except Exception:
                data_logger.warning("database", "创建索引失败(可能已存在)")
        conn.commit()
        data_logger.info("database", "数据库初始化完成")
    except Exception as e:
        data_logger.error("database", f"数据库初始化失败: {e}")
    finally:
        conn.close()


def _start_write_thread():
    """启动异步写入线程 (仅启动一次)。"""
    global _WRITE_THREAD
    if _WRITE_THREAD and _WRITE_THREAD.is_alive():
        return
    _WRITE_STOP.clear()
    _WRITE_THREAD = threading.Thread(target=_write_worker, daemon=True,
                                      name="db-writer")
    _WRITE_THREAD.start()


def _write_worker():
    """后台写入线程,从队列取出写入任务并执行。"""
    while not _WRITE_STOP.is_set():
        batch = []
        with _WRITE_LOCK:
            if _WRITE_QUEUE:
                batch = _WRITE_QUEUE[:]
                _WRITE_QUEUE.clear()
        if batch:
            conn = _get_conn()
            try:
                for table, cols, values, conflict_cols in batch:
                    try:
                        placeholders = ",".join(["?"] * len(cols))
                        col_str = ",".join(cols)
                        # UPSERT: 冲突时更新
                        update_cols = [c for c in cols if c not in conflict_cols and c != "updated_at"]
                        update_str = ",".join(f"{c}=excluded.{c}" for c in update_cols)
                        sql = f"""INSERT INTO {table} ({col_str})
                                  VALUES ({placeholders})
                                  ON CONFLICT({",".join(conflict_cols)})
                                  DO UPDATE SET {update_str}, updated_at=excluded.updated_at"""
                        conn.execute(sql, values)
                    except Exception as e:
                        data_logger.error("database", f"写入 {table} 失败: {e}")
                conn.commit()
                data_logger.info("database", f"异步写入 {len(batch)} 条记录")
            except Exception as e:
                data_logger.error("database", f"批量写入失败: {e}")
            finally:
                conn.close()
        else:
            time.sleep(0.5)


def enqueue_write(table, cols, values, conflict_cols):
    """将一条写入任务加入队列 (非阻塞)。"""
    with _WRITE_LOCK:
        _WRITE_QUEUE.append((table, cols, values, conflict_cols))
    _start_write_thread()


def write_now(table, cols, values, conflict_cols):
    """立即同步写入 (用于归档等关键操作)。"""
    conn = _get_conn()
    try:
        placeholders = ",".join(["?"] * len(cols))
        col_str = ",".join(cols)
        update_cols = [c for c in cols if c not in conflict_cols and c != "updated_at"]
        update_str = ",".join(f"{c}=excluded.{c}" for c in update_cols)
        sql = f"""INSERT INTO {table} ({col_str})
                  VALUES ({placeholders})
                  ON CONFLICT({",".join(conflict_cols)})
                  DO UPDATE SET {update_str}, updated_at=excluded.updated_at"""
        conn.execute(sql, values)
        conn.commit()
    except Exception as e:
        data_logger.error("database", f"同步写入 {table} 失败: {e}")
    finally:
        conn.close()


def query(table, where=None, params=None, order_by=None, limit=None):
    """通用查询。返回 list[dict]。"""
    conn = _get_conn()
    conn.row_factory = sqlite3.Row
    try:
        sql = f"SELECT * FROM {table}"
        if where:
            sql += f" WHERE {where}"
        if order_by:
            sql += f" ORDER BY {order_by}"
        if limit:
            sql += f" LIMIT {limit}"
        rows = conn.execute(sql, params or []).fetchall()
        return [dict(r) for r in rows]
    except Exception as e:
        data_logger.error("database", f"查询 {table} 失败: {e}")
        return []
    finally:
        conn.close()


def table_exists(table_name):
    """检查表是否存在。"""
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,)
        ).fetchone()
        return row is not None
    except Exception:
        data_logger.warning("database", "检查表是否存在失败: {}".format(table_name))
        return False
    finally:
        conn.close()


def get_last_update(table, date_key=None):
    """获取某表最后更新时间。"""
    conn = _get_conn()
    try:
        sql = "SELECT MAX(updated_at) as ts FROM " + table
        if date_key:
            sql += " WHERE date_key=?"
            row = conn.execute(sql, (date_key,)).fetchone()
        else:
            row = conn.execute(sql).fetchone()
        return row[0] if row and row[0] else None
    except Exception:
        data_logger.warning("database", "获取最后更新时间失败: {}".format(table))
        return None
    finally:
        conn.close()


def count_rows(table, date_key=None):
    """统计某表行数。"""
    conn = _get_conn()
    try:
        sql = "SELECT COUNT(*) FROM " + table
        if date_key:
            sql += " WHERE date_key=?"
            row = conn.execute(sql, (date_key,)).fetchone()
        else:
            row = conn.execute(sql).fetchone()
        return row[0] if row else 0
    except Exception:
        data_logger.warning("database", "统计行数失败: {}".format(table))
        return 0
    finally:
        conn.close()


def shutdown_db():
    """关闭数据库 (程序退出时调用)。"""
    _WRITE_STOP.set()
    if _WRITE_THREAD:
        _WRITE_THREAD.join(timeout=3)
    data_logger.info("database", "数据库已关闭")
