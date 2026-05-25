"""
ConsecutiveLimitRepository — 连板追踪数据访问

包装 core/consecutive_limit + 本地缓存。
"""
import json
import tempfile
import os
from ..core.paths import DIRS
from ..core.consecutive_limit import load_historical_limit_up_codes
from ..core.data_logger import data_logger


class ConsecutiveLimitRepository:

    def get_historical_limit_up_codes(self, days=10):
        return load_historical_limit_up_codes(days)

    def save_streak_cache(self, date_key, streaks):
        path = DIRS["consecutive_limit"] / f"{date_key}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_fd, tmp_path = tempfile.mkstemp(
            dir=str(path.parent), prefix=".tmp_", suffix=".json")
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as f:
                json.dump(streaks, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, str(path))
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    def load_streak_cache(self, date_key):
        path = DIRS["consecutive_limit"] / f"{date_key}.json"
        if not path.exists():
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            data_logger.warning("consecutive_limit", "读取连板缓存失败: {}".format(date_key))
            return None


consecutive_limit_repo = ConsecutiveLimitRepository()
