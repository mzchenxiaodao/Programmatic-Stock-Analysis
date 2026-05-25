"""
migrations — 数据库自动迁移逻辑

检查现有表结构，添加缺失的列。
"""
from ..core.data_logger import data_logger

# 每个表的期望列 (用于迁移检查)
EXPECTED_COLS = {
    "sectors": ["id", "date_key", "sector_type", "code", "name",
                "change_pct", "amount", "main_inflow", "leader_name",
                "leader_pct", "raw_json", "updated_at"],
    "sector_stocks": ["id", "date_key", "sector_code", "code", "name",
                      "change_pct", "amount", "status", "raw_json", "updated_at"],
    "limit_up": ["id", "date_key", "code", "name", "change_pct", "amount",
                 "limit_up_time", "streak", "reason", "raw_json", "updated_at"],
    "market_indices": ["id", "date_key", "code", "name", "price",
                       "change_pct", "change_amt", "amount", "raw_json", "updated_at"],
    "market_breadth": ["id", "date_key", "up_count", "down_count",
                       "flat_count", "limit_up_count", "limit_down_count",
                       "total_count", "up_ratio", "raw_json", "updated_at"],
    "money_flow": ["id", "date_key", "flow_type", "code", "name",
                   "change_pct", "main_inflow", "main_pct", "raw_json", "updated_at"],
    "dragon_tiger": ["id", "date_key", "code", "name", "change_pct",
                     "reason", "buy_total", "sell_total", "net_amount",
                     "raw_json", "updated_at"],
    "stocks_snapshot": ["id", "date_key", "code", "name", "price",
                        "change_pct", "high", "low", "amount", "raw_json", "updated_at"],
}


def migrate_tables(conn):
    """检查现有表结构，添加缺失的列。"""
    try:
        existing = set()
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall():
            existing.add(row[0])

        for table, expected in EXPECTED_COLS.items():
            if table not in existing:
                continue
            try:
                actual = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
                for col in expected:
                    if col not in actual:
                        conn.execute(f"ALTER TABLE {table} ADD COLUMN {col}")
                        data_logger.info("database", f"迁移: {table} 添加列 {col}")
            except Exception as e:
                data_logger.warning("database", f"迁移 {table} 跳过: {e}")

    except Exception as e:
        data_logger.warning("database", f"迁移检查失败: {e}")
