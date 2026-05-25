"""
Service 基类 — 统一回调接口

所有 Service 继承此类，获得统一的进度/错误回调模式。
"""
from ..infrastructure.logging import get_logger


class ServiceBase:
    """Service 层基类。"""

    def __init__(self):
        self._log = get_logger(self.__class__.__module__)

    def _emit_progress(self, callback, *args):
        """安全调用进度回调，异常不传播。"""
        if callback:
            try:
                callback(*args)
            except Exception:
                self._log.exception("Progress callback failed")

    def _emit_error(self, callback, error):
        """安全调用错误回调，异常不传播。"""
        if callback:
            try:
                callback(error)
            except Exception:
                self._log.exception("Error callback failed")
