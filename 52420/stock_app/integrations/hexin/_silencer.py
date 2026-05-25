"""
同花顺桥接 - 防回环静默器
最近推送过的代码静默期，防止自激回环
"""
import threading
import time


class PushSilencer:
    """
    push_code_to_hexin 成功后会调 mark(code)，在 ttl 秒内 watcher
    读到同一 code 时不外抛 on_change。这是消除自激回环用的。

    线程安全：mark 和 is_silenced 之间会有读写并发，用 lock 兜底。
    """
    def __init__(self, ttl=3.0):
        self._ttl = ttl
        self._lock = threading.Lock()
        # code → expire_ts
        self._marks = {}

    def mark(self, code):
        if not code:
            return
        with self._lock:
            self._marks[code] = time.time() + self._ttl

    def is_silenced(self, code):
        if not code:
            return False
        now = time.time()
        with self._lock:
            exp = self._marks.get(code)
            if exp is None:
                return False
            if now > exp:
                # 过期了顺手清掉
                try: del self._marks[code]
                except KeyError: pass
                return False
            return True
