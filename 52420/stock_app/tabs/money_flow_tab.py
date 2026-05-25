"""
资金流向 Tab — 板块资金/个股排行/趋势图

组合 3 个 Mixin:
  MoneyFlowSectorMixin — 板块资金流向
  MoneyFlowStockMixin  — 个股资金排行
  MoneyFlowChartMixin  — Canvas 柱状图
"""
import threading
import tkinter as tk
from tkinter import ttk
from ..tabs.base import BaseTab
from ..core.theme import get as theme
from ..app.state import state
from ..services.money_flow_service import MoneyFlowService
from .money_flow.sector_flow import MoneyFlowSectorMixin
from .money_flow.stock_flow import MoneyFlowStockMixin
from .money_flow.flow_chart import MoneyFlowChartMixin


class MoneyFlowTab(
    MoneyFlowSectorMixin,
    MoneyFlowStockMixin,
    MoneyFlowChartMixin,
    BaseTab,
):
    title = "资金流向"

    def __init__(self, app):
        super().__init__(app)
        self._mf_svc = MoneyFlowService()

    def build(self, parent):
        C = theme()
        body = tk.Frame(parent, bg=C['bg'], padx=10, pady=8)
        body.pack(fill='both', expand=True)

        # Sub-notebook
        style_name = 'MoneyFlow.TNotebook'
        style = ttk.Style()
        style.configure(style_name, background=C['bg'], borderwidth=0, tabmargins=0)
        style.configure(f'{style_name}.Tab', background=C['panel'], foreground=C['dim'],
                        font=('微软雅黑', 9), padding=[14, 6], borderwidth=0)
        style.map(f'{style_name}.Tab',
                  background=[('selected', C['bg'])],
                  foreground=[('selected', 'white')])

        sub_nb = ttk.Notebook(body, style=style_name)
        sub_nb.pack(fill='both', expand=True)

        # Tab 1: 板块资金
        sector_frame = tk.Frame(sub_nb, bg=C['bg'])
        sub_nb.add(sector_frame, text="  板块资金  ")
        self._build_sector_flow(sector_frame)

        # Tab 2: 个股排行
        stock_frame = tk.Frame(sub_nb, bg=C['bg'])
        sub_nb.add(stock_frame, text="  个股排行  ")
        self._build_stock_flow(stock_frame)

        # Tab 3: 趋势图
        chart_frame = tk.Frame(sub_nb, bg=C['bg'])
        sub_nb.add(chart_frame, text="  趋势图  ")

        # 🆕 v11+ responsive: sub_nb
        try:
            from ..ui.responsive_notebook import make_responsive
            make_responsive(sub_nb, full_threshold=85, short_threshold=50)
        except Exception:
            import traceback; traceback.print_exc()
        self._build_flow_chart(chart_frame)

        # 自动加载板块资金
        body.after(300, self._do_load_sector_flow)

    def _do_load_sector_flow(self):
        sector_type = self._flow_sector_type.get()
        def _worker():
            data = self._mf_svc.get_sector_flow_analysis(sector_type)
            state.ui_queue.put(lambda d=data: self._render_sector_flow(d))
        threading.Thread(target=_worker, daemon=True).start()

    def _do_load_stock_flow(self):
        market = self._flow_market.get()
        def _worker():
            data = self._mf_svc.get_stock_flow_ranking(market=market)
            state.ui_queue.put(lambda d=data: self._render_stock_flow(d))
        threading.Thread(target=_worker, daemon=True).start()
