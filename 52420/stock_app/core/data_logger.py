"""
data_logger — 每日日志系统

日志文件路径: data/logs/YYYY-MM-DD.log
级别: INFO / WARNING / ERROR
线程安全。
"""
import os
import threading
import time
from .paths import DIRS


class DataLogger:
    """每日轮转日志,写入 data/logs/YYYY-MM-DD.log"""

    def __init__(self):
        self._lock = threading.Lock()
        self._current_date = None
        self._fh = None

    def _get_log_path(self):
        today = time.strftime("%Y-%m-%d")
        return DIRS["logs"] / f"{today}.log"

    def _ensure_file(self):
        today = time.strftime("%Y-%m-%d")
        if self._current_date != today or self._fh is None:
            # 日期变了,换文件
            if self._fh:
                try:
                    self._fh.close()
                except OSError:
                    pass
            log_path = self._get_log_path()
            log_path.parent.mkdir(parents=True, exist_ok=True)
            self._fh = open(str(log_path), "a", encoding="utf-8")
            self._current_date = today

    def _write(self, level, module, msg):
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] [{level}] [{module}] {msg}\n"
        with self._lock:
            try:
                self._ensure_file()
                self._fh.write(line)
                self._fh.flush()
            except OSError:
                pass

    def info(self, module, msg):
        self._write("INFO", module, msg)

    def warning(self, module, msg):
        self._write("WARNING", module, msg)

    def error(self, module, msg):
        self._write("ERROR", module, msg)

    def close(self):
        with self._lock:
            if self._fh:
                try:
                    self._fh.close()
                except OSError:
                    pass
                self._fh = None


# 全局单例
data_logger = DataLogger()
