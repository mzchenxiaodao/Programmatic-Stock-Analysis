"""
同花顺桥接 - 读监听器
后台线程持续读同花顺当前股，变化时回调
"""
import threading
import time
import traceback

from ._common import IS_WIN, HAS_PYMEM
from ._reader import MemReader
from ...infrastructure.logging import get_logger
log = get_logger(__name__)


class HexinReadWatcher:
    """
    后台线程持续读同花顺当前股，变化时回调 on_change(code)。
    在静默期内（刚被本程序推送过 ttl 秒内）的代码不外抛。

    用法：
        w = HexinReadWatcher(on_change=..., on_status=...,
                              enabled_fn=lambda: True)
        w.start()
        ...
        w.stop()
    """
    def __init__(self, on_change, on_status=None, enabled_fn=None,
                 settings=None, silencer=None):
        """
        on_change(code)        : 探测到股票切换时调用（已过静默过滤）
        on_status(msg)         : 状态文本（用于 UI 状态栏）
        enabled_fn() -> bool   : 实时查询当前是否启用监听
        settings: dict         : 用户配置（偏移、字符串长度等），可选
        silencer: PushSilencer : 防回环静默器实例
        """
        self.on_change = on_change
        self.on_status = on_status or (lambda m: None)
        self.enabled_fn = enabled_fn or (lambda: True)
        self._silencer = silencer
        s = settings or {}

        # 内存偏移配置
        try:
            off = s.get("hexin_offset", "0x1E9A5B0")
            if isinstance(off, int):
                self._offset = off
            else:
                self._offset = int(str(off), 16) if str(off).lower().startswith("0x") \
                    else int(off)
        except Exception:
            self._offset = 0x1E9A5B0
        self._str_len = int(s.get("hexin_string_length", 32))
        self._encoding = s.get("hexin_encoding", "ascii")
        self._proc_name = s.get("hexin_process_name", "hexin.exe")
        self._poll_ms = int(s.get("hexin_poll_ms", 30))

        self._mem = MemReader(self._proc_name, self._offset,
                              self._str_len, self._encoding)
        self._last_emitted = None  # 上次成功通知的代码
        self._last_read = None
        self._last_status = ""

        self._stop = threading.Event()
        self._thread = None

    # ────────────────────────────────────────────────────────────
    def _status(self, msg):
        if msg != self._last_status:
            self._last_status = msg
            print("[hexin-bridge]", msg)
            try:
                self.on_status(msg)
            except Exception:
                log.debug("on_status 回调失败")

    def _try_emit(self, code):
        """通知外部，但只在 enabled_fn() 为真且代码确实变了时"""
        if not code:
            return
        if not self.enabled_fn():
            return
        if code == self._last_emitted:
            return
        # 🆕 v9.9.6：防回环——本程序刚推过的代码不外抛
        if self._silencer and self._silencer.is_silenced(code):
            self._status("🔁 跳过自推回声 (code={})".format(code))
            # 把 last_emitted 也更新，避免静默期过后再次触发
            self._last_emitted = code
            return
        try:
            self.on_change(code)
            self._last_emitted = code
        except Exception:
            traceback.print_exc()

    # ────────────────────────────────────────────────────────────
    def _loop(self):
        if not IS_WIN:
            self._status("⚠️ 非 Windows，监听功能不可用")
            return
        if not HAS_PYMEM:
            self._status("❌ 缺少 pymem，监听不可用 (pip install pymem)")
            return

        self._status("⏳ 监听就绪：内存(0x{:X})".format(self._offset))
        attached = False
        backoff = 1.0

        while not self._stop.is_set():
            try:
                code = self._mem.read()
                if code:
                    if not attached:
                        attached = True
                        self._status("✅ 已通过内存偏移附加 hexin.exe")
                    if code != self._last_read:
                        self._last_read = code
                        self._try_emit(code)
                    self._status("✅ 同花顺 已联动 (内存法)")
                else:
                    if attached:
                        # 上一轮还能读，这轮读不到——可能同花顺关了
                        attached = False
                    reason = self._mem.last_error
                    if reason:
                        self._status("⚠️ 同花顺读不到代码 · " + reason[:80])
                    else:
                        self._status("⏳ 等待同花顺启动…")

                time.sleep(self._poll_ms / 1000.0)
                backoff = 1.0
            except Exception:
                traceback.print_exc()
                time.sleep(backoff)
                backoff = min(10.0, backoff * 1.5)

    # ────────────────────────────────────────────────────────────
    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._loop, daemon=True, name="HexinReadWatcher")
        self._thread.start()
        return self._thread

    def stop(self):
        self._stop.set()
