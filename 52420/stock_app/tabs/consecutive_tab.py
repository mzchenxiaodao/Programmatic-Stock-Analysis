"""
连板追踪 Tab — 2板/3板/4板...连板阶梯，龙头识别利器

组合 2 个 Mixin:
  ConsecutiveLadderMixin  — 连板阶梯视图
  ConsecutiveHistoryMixin — 历史连板统计
"""
import threading
import tkinter as tk
from ..tabs.base import BaseTab
from ..core.theme import get as theme
from ..widgets import styled_btn
from ..app.state import state
from ..services.consecutive_limit_service import ConsecutiveLimitService
from .consecutive.ladder import ConsecutiveLadderMixin
from .consecutive.history import ConsecutiveHistoryMixin


class ConsecutiveTab(
    ConsecutiveLadderMixin,
    ConsecutiveHistoryMixin,
    BaseTab,
):
    title = "连板追踪"

    def __init__(self, app):
        super().__init__(app)
        self._cl_svc = ConsecutiveLimitService()
        self._loading = False

    def build(self, parent):
        C = theme()
        body = tk.Frame(parent, bg=C['bg'], padx=10, pady=8)
        body.pack(fill='both', expand=True)

        # 工具栏
        toolbar = tk.Frame(body, bg=C['bg'])
        toolbar.pack(fill='x', pady=(0, 6))

        tk.Label(toolbar, text="连板追踪", font=('微软雅黑', 12, 'bold'),
                 bg=C['bg'], fg=C['text']).pack(side='left')

        styled_btn(toolbar, "刷新", C['accent'],
                   lambda: self._do_refresh(force_refresh=True)).pack(side='right')

        self._cl_status = tk.Label(toolbar, text="", font=('微软雅黑', 8),
                                    bg=C['bg'], fg=C['dim'])
        self._cl_status.pack(side='right', padx=(0, 8))

        # 上半: 连板阶梯
        self._build_ladder_view(body)

        # 下半: 历史统计
        self._build_history_view(body)

        # 首次加载
        body.after(300, self._do_refresh)

    def _do_refresh(self, force_refresh=False):
        if self._loading:
            return
        self._loading = True
        self._cl_status.config(text="加载中...")

        def _worker():
            try:
                data = self._cl_svc.get_today_streaks(force_refresh=force_refresh)
                stats = self._cl_svc.get_history_stats(days=20)
                state.ui_queue.put(lambda d=data, s=stats: self._render_all(d, s))
            except Exception as e:
                state.ui_queue.put(lambda e=str(e): self._cl_status.config(
                    text=f"加载失败: {e}"))
            finally:
                state.ui_queue.put(self._on_done)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_done(self):
        self._loading = False
        self._cl_status.config(text="")

    def _render_all(self, data, stats):
        self._render_ladder(data)
        self._render_history(stats)
