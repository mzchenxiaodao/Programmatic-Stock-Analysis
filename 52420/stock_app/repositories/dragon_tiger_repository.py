"""
DragonTigerRepository — 龙虎榜数据访问

包装 integrations.eastmoney.dragon_tiger, 加本地快照存储。
"""
import json
import tempfile
import os
from ..core.paths import DIRS
from ..core.data_logger import data_logger
from ..integrations.eastmoney import dragon_tiger as _dt


class DragonTigerRepository:

    def fetch_daily_list(self, date_str=None):
        return _dt.fetch_dragon_tiger_list(date_str)

    def fetch_stock_detail(self, code, date_str=None):
        return _dt.fetch_dragon_tiger_detail(code, date_str)

    def fetch_institution_ranking(self, days=30):
        return _dt.fetch_institution_ranking(days)

    def save_snapshot(self, data, date_key):
        """保存龙虎榜快照 (atomic write)。"""
        path = DIRS["dragon_tiger"] / f"{date_key}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_fd, tmp_path = tempfile.mkstemp(
            dir=str(path.parent), prefix=".tmp_", suffix=".json")
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, str(path))
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    def load_snapshot(self, date_key):
        path = DIRS["dragon_tiger"] / f"{date_key}.json"
        if not path.exists():
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            data_logger.warning("dragon_tiger", "读取龙虎榜快照失败: {}".format(date_key))
            return None


dragon_tiger_repo = DragonTigerRepository()
