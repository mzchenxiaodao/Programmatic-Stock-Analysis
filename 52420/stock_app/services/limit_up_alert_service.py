"""
LimitUpAlertService — 涨停异动提醒

后台线程定时拉东方财富涨停雷达，对比上一轮快照，识别：
  • new_lu       新涨停（首次封板）
  • opened       打开涨停（炸板）
  • re_closed    打开后再封
  • sealed       从上轮的"接近涨停"变为本轮"已涨停"

通过回调把异动事件交给 UI 层（弹窗/声音/写日志/写文件等）。

设计：
  • 不直接操作 UI，只 callback
  • 服务对象保存 last_snapshot，外部启动/停止/暂停
  • 默认 60s 一轮，可配置
  • 单独的 daemon 线程，shutdown 时自动停
"""
import threading
import time

from ..integrations.eastmoney import limit_up as lu_api
from ..infrastructure.logging import get_logger

log = get_logger(__name__)


LIMIT_UP_THRESHOLD = 9.7


class LimitUpAlertService:
    def __init__(self, on_event=None, interval_sec=60,
                  min_pct=9.5, max_pages=3):
        """
        Args:
            on_event(kind, stocks): 异动回调，kind ∈
                'new_lu' / 'opened' / 're_closed' / 'sealed'
                stocks 是 list[dict]
            interval_sec: 轮询间隔（秒）
            min_pct:      雷达过滤阈值
            max_pages:    拉取页数
        """
        self.on_event     = on_event
        self.interval_sec = max(15, int(interval_sec))
        self.min_pct      = float(min_pct)
        self.max_pages    = int(max_pages)

        self._thread = None
        self._stop   = threading.Event()
        self._pause  = threading.Event()
        self._last   = {}   # {code: {'name', 'pct', 'state'}} 上一轮快照

    # ── 状态控制 ───────────────────────────────
    def is_running(self):
        return (self._thread is not None and
                self._thread.is_alive() and
                not self._stop.is_set())

    def start(self):
        if self.is_running():
            return
        self._stop.clear()
        self._pause.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        log.info("LimitUpAlertService started (interval=%ds)",
                  self.interval_sec)

    def stop(self):
        self._stop.set()
        log.info("LimitUpAlertService stop requested")

    def pause(self):    self._pause.set()
    def resume(self):   self._pause.clear()

    def set_interval(self, sec):
        self.interval_sec = max(15, int(sec))

    # ── 主循环 ─────────────────────────────────
    def _loop(self):
        # 启动后立即跑一轮（不发提醒，只填基线）
        try:
            self._last = self._fetch_state()
            log.info("baseline filled: %d limit-up", len(self._last))
        except Exception as e:
            log.exception("baseline fetch failed: %s", e)

        while not self._stop.wait(self.interval_sec):
            if self._pause.is_set():
                continue
            try:
                cur = self._fetch_state()
            except Exception as e:
                log.warning("alert fetch failed: %s", e)
                continue
            self._diff_and_emit(self._last, cur)
            self._last = cur

    def _fetch_state(self):
        """拉一轮，返回 {code: stock_with_state}"""
        data = lu_api.fetch_limit_up_stocks(
            min_pct=self.min_pct, max_pages=self.max_pages)
        if isinstance(data, dict) and 'error' in data:
            raise RuntimeError(data['error'])
        state = {}
        for s in data:
            code = str(s.get('code', '')).zfill(6)
            if not code:
                continue
            pct = float(s.get('change_pct', 0))
            # 涨停判定：pct ≥ 9.7 视为封板
            # 但 "今日是否打开过" 没法只从这一帧拿，我们用涨幅做近似：
            #   pct ≥ 9.7 → sealed
            #   9.5 ≤ pct < 9.7 → near (准备封 or 刚打开)
            cur_state = 'sealed' if pct >= LIMIT_UP_THRESHOLD else 'near'
            state[code] = {
                'name':  s.get('name', ''),
                'pct':   pct,
                'state': cur_state,
                'price': s.get('price', 0),
            }
        return state

    def _diff_and_emit(self, old, new):
        if not callable(self.on_event):
            return

        new_lu     = []     # 上轮没有 / 上轮 near，本轮 sealed
        opened     = []     # 上轮 sealed，本轮 near
        re_closed  = []     # 上轮 near，本轮 sealed（炸板再封）
        sealed_new = []     # 全新出现且 sealed（首板）

        for code, info in new.items():
            old_info = old.get(code)
            if info['state'] == 'sealed':
                if not old_info:
                    sealed_new.append(dict(info, code=code))
                elif old_info['state'] == 'near':
                    re_closed.append(dict(info, code=code))
                # else: 上轮已 sealed 本轮仍 sealed → 无事件
            else:  # near
                if old_info and old_info['state'] == 'sealed':
                    opened.append(dict(info, code=code))

        # 完全没出现过且本轮是 sealed → "new_lu"
        # （sealed_new 列表本质就是首次封板）
        if sealed_new:
            self._safe_emit('new_lu', sealed_new)
        if opened:
            self._safe_emit('opened', opened)
        if re_closed:
            self._safe_emit('re_closed', re_closed)

    def _safe_emit(self, kind, stocks):
        try:
            self.on_event(kind, stocks)
        except Exception as e:
            log.exception("alert on_event failed: %s", e)
