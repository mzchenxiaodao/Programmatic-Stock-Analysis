"""
schema — 数据库表结构定义 (DDL)

所有表的 CREATE TABLE 和 CREATE INDEX 语句集中管理。
"""

TABLE_DEFS = {
    "sectors": """
        CREATE TABLE IF NOT EXISTS sectors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_key TEXT NOT NULL,
            sector_type TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT,
            change_pct REAL,
            amount REAL,
            main_inflow REAL,
            leader_name TEXT,
            leader_pct REAL,
            raw_json TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(date_key, sector_type, code)
        )
    """,
    "sector_stocks": """
        CREATE TABLE IF NOT EXISTS sector_stocks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_key TEXT NOT NULL,
            sector_code TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT,
            change_pct REAL,
            amount REAL,
            status TEXT,
            raw_json TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(date_key, sector_code, code)
        )
    """,
    "limit_up": """
        CREATE TABLE IF NOT EXISTS limit_up (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_key TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT,
            change_pct REAL,
            amount REAL,
            limit_up_time TEXT,
            streak INTEGER DEFAULT 1,
            reason TEXT,
            raw_json TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(date_key, code)
        )
    """,
    "market_indices": """
        CREATE TABLE IF NOT EXISTS market_indices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_key TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT,
            price REAL,
            change_pct REAL,
            change_amt REAL,
            amount REAL,
            raw_json TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(date_key, code)
        )
    """,
    "market_breadth": """
        CREATE TABLE IF NOT EXISTS market_breadth (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_key TEXT NOT NULL,
            up_count INTEGER,
            down_count INTEGER,
            flat_count INTEGER,
            limit_up_count INTEGER,
            limit_down_count INTEGER,
            total_count INTEGER,
            up_ratio REAL,
            raw_json TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(date_key)
        )
    """,
    "money_flow": """
        CREATE TABLE IF NOT EXISTS money_flow (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_key TEXT NOT NULL,
            flow_type TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT,
            change_pct REAL,
            main_inflow REAL,
            main_pct REAL,
            raw_json TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(date_key, flow_type, code)
        )
    """,
    "dragon_tiger": """
        CREATE TABLE IF NOT EXISTS dragon_tiger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_key TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT,
            change_pct REAL,
            reason TEXT,
            buy_total REAL,
            sell_total REAL,
            net_amount REAL,
            raw_json TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(date_key, code)
        )
    """,
    "stocks_snapshot": """
        CREATE TABLE IF NOT EXISTS stocks_snapshot (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_key TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT,
            price REAL,
            change_pct REAL,
            high REAL,
            low REAL,
            amount REAL,
            raw_json TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(date_key, code)
        )
    """,
    "limit_up_timeline": """
        CREATE TABLE IF NOT EXISTS limit_up_timeline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_key TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT,
            change_pct REAL,
            amount REAL,
            limit_up_time TEXT,
            streak INTEGER DEFAULT 1,
            reason TEXT,
            raw_json TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(date_key, code)
        )
    """,
    "money_flow_history": """
        CREATE TABLE IF NOT EXISTS money_flow_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_key TEXT NOT NULL,
            code TEXT NOT NULL,
            flow_date TEXT NOT NULL,
            main_inflow REAL,
            super_large REAL,
            large REAL,
            mid REAL,
            small REAL,
            raw_json TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(date_key, code, flow_date)
        )
    """,
}

INDEX_DEFS = [
    "CREATE INDEX IF NOT EXISTS idx_sectors_date ON sectors(date_key)",
    "CREATE INDEX IF NOT EXISTS idx_limit_up_date ON limit_up(date_key)",
    "CREATE INDEX IF NOT EXISTS idx_money_flow_date ON money_flow(date_key)",
    "CREATE INDEX IF NOT EXISTS idx_dragon_tiger_date ON dragon_tiger(date_key)",
    "CREATE INDEX IF NOT EXISTS idx_stocks_snapshot_date ON stocks_snapshot(date_key)",
    "CREATE INDEX IF NOT EXISTS idx_limit_up_tl_date ON limit_up_timeline(date_key)",
    "CREATE INDEX IF NOT EXISTS idx_money_flow_hist ON money_flow_history(date_key, code)",
]
