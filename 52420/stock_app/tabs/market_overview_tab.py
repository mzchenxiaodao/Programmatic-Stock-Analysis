"""
市场总览 Tab — 实时大盘/涨跌统计/情绪温度计/板块排名/涨停时间线

组合 5 个 Mixin:
  MarketIndicesMixin    — 指数卡片
  MarketBreadthMixin    — 涨跌家数
  MarketSentimentMixin  — 情绪温度计
  MarketSectorRankMixin — 板块涨跌排名
  MarketTimelineMixin   — 涨停时间线
"""
import threading
import tkinter as tk
from ..tabs.base import BaseTab
from ..core.theme import get as theme
from ..widgets import styled_btn
from ..app.state import state
from ..services.market_overview_service import MarketOverviewService
from .market_overview.indices import MarketIndicesMixin
from .market_overview.breadth import MarketBreadthMixin
from .market_overview.sentiment import MarketSentimentMixin
from .market_overview.sector_rank import MarketSectorRankMixin
from .market_overview.timeline import MarketTimelineMixin


class MarketOverviewTab(
    MarketIndicesMixin,
    MarketBreadthMixin,
    MarketSentimentMixin,
    MarketSectorRankMixin,
    MarketTimelineMixin,
    BaseTab,
):
    title = "市场总览"

    def __init__(self, app):
        super().__init__(app)
        self._svc = MarketOverviewService()
        self._refresh_interval = 30000  # 30 秒
        self._refresh_id = None
        self._auto_refresh = False
        self._loading = False

    def build(self, parent):
        C = theme()
        body = tk.Frame(parent, bg=C['bg'], padx=10, pady=8)
        body.pack(fill='both', expand=True)

        # ── 顶部工具栏 ──
        toolbar = tk.Frame(body, bg=C['bg'])
        toolbar.pack(fill='x', pady=(0, 6))

        tk.Label(toolbar, text="市场总览", font=('微软雅黑', 12, 'bold'),
                 bg=C['bg'], fg=C['text']).pack(side='left')

        self._status_label = tk.Label(toolbar, text="", font=('微软雅黑', 8),
                                       bg=C['bg'], fg=C['dim'])
        self._status_label.pack(side='left', padx=(10, 0))

        self._auto_var = tk.BooleanVar(value=False)
        tk.Checkbutton(toolbar, text="自动刷新", variable=self._auto_var,
                       font=('微软雅黑', 8), bg=C['bg'], fg=C['text'],
                       selectcolor=C['card'], activebackground=C['bg'],
                       command=self._toggle_auto_refresh).pack(side='right')

        styled_btn(toolbar, "刷新", C['accent'],
                   lambda: self._do_refresh(force_refresh=True)).pack(side='right', padx=(0, 8))

        # ── 指数卡片 ──
        self._build_indices_row(body)

        # ── 涨跌统计 + 情绪温度计 (并排) ──
        stat_row = tk.Frame(body, bg=C['bg'])
        stat_row.pack(fill='x', pady=(0, 6))
        # 涨跌统计 (左)
        breadth_frame = tk.Frame(stat_row, bg=C['bg'])
        breadth_frame.pack(side='left', fill='both', expand=True)
        self._build_breadth_panel(breadth_frame)
        # 情绪温度计 (右)
        sentiment_frame = tk.Frame(stat_row, bg=C['bg'])
        sentiment_frame.pack(side='left', fill='both', expand=True, padx=(6, 0))
        self._build_sentiment_meter(sentiment_frame)

        # ── 板块涨跌排名 ──
        self._build_sector_rank(body)

        # ── 涨停时间线 ──
        self._build_timeline(body)

        # 首次加载（只从缓存/数据库读取，不联网）
        self.app.root.after(500, self._initial_load)

    def _start_auto_refresh(self):
        if self._auto_refresh:
            self._refresh_id = self.app.root.after(
                self._refresh_interval, self._auto_refresh_tick)

    def _auto_refresh_tick(self):
        if self._auto_refresh:
            self._do_refresh()
            self._refresh_id = self.app.root.after(
                self._refresh_interval, self._auto_refresh_tick)

    def _toggle_auto_refresh(self):
        self._auto_refresh = self._auto_var.get()
        if self._auto_refresh:
            self._start_auto_refresh()
        elif self._refresh_id:
            self.app.root.after_cancel(self._refresh_id)
            self._refresh_id = None

    def _initial_load(self):
        """首次加载：只从缓存/数据库读取，不联网。无数据则提示用户点刷新。"""
        if self._loading:
            return
        self._loading = True
        self._status_label.config(text="加载本地数据...")

        def _worker():
            try:
                # 尝试从数据库读取各组件数据
                has_data = False
                data = self._svc.get_dashboard_data(force_refresh=False)
                # 检查是否有实际数据
                if (data.get("indices") or data.get("top_sectors")
                        or data.get("breadth", {}).get("total_count", 0) > 0):
                    has_data = True
                    state.ui_queue.put(lambda d=data: self._render_all(d))
                if has_data:
                    state.ui_queue.put(lambda: self._status_label.config(
                        text="已加载本地数据 · 点「刷新」获取最新"))
                else:
                    state.ui_queue.put(lambda: self._status_label.config(
                        text="暂无本地数据 · 请点击「刷新」按钮获取"))
            except Exception as e:
                state.ui_queue.put(lambda e=str(e): self._status_label.config(
                    text=f"加载失败: {e}"))
            finally:
                state.ui_queue.put(self._on_load_done)

        threading.Thread(target=_worker, daemon=True).start()

    def _do_refresh(self, force_refresh=False):
        if self._loading:
            return
        self._loading = True
        self._status_label.config(text="加载中...")

        def _worker():
            try:
                data = self._svc.get_dashboard_data(force_refresh=force_refresh)
                state.ui_queue.put(lambda d=data: self._render_all(d))
            except Exception as e:
                state.ui_queue.put(lambda e=str(e): self._status_label.config(
                    text=f"加载失败: {e}"))
            finally:
                state.ui_queue.put(self._on_load_done)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_load_done(self):
        self._loading = False
        import time
        self._status_label.config(text=f"更新于 {time.strftime('%H:%M:%S')}")

    def _render_all(self, data):
        try:
            self._render_indices(data.get("indices", []))
            self._render_breadth(data.get("breadth", {}))
            self._render_sentiment(data.get("sentiment", {}))
            self._render_sector_rank(
                data.get("top_sectors", []),
                data.get("bottom_sectors", []),
            )
            self._render_timeline(data.get("timeline", []))
        except Exception as e:
            self._status_label.config(text=f"渲染失败: {e}")
