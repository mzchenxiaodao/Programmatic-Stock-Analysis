"""
龙虎榜 Tab — 机构买卖明细/上榜原因/机构活跃度排行

组合 3 个 Mixin:
  DragonTigerDailyMixin      — 当日龙虎榜列表
  DragonTigerDetailMixin     — 个股席位明细
  DragonTigerInstitutionMixin — 机构活跃度排行
"""
import threading
import tkinter as tk
from tkinter import ttk
from ..tabs.base import BaseTab
from ..core.theme import get as theme
from ..widgets import styled_btn
from ..app.state import state
from ..services.dragon_tiger_service import DragonTigerService
from .dragon_tiger.daily import DragonTigerDailyMixin
from .dragon_tiger.detail import DragonTigerDetailMixin
from .dragon_tiger.institution import DragonTigerInstitutionMixin


class DragonTigerTab(
    DragonTigerDailyMixin,
    DragonTigerDetailMixin,
    DragonTigerInstitutionMixin,
    BaseTab,
):
    title = "龙虎榜"

    def __init__(self, app):
        super().__init__(app)
        self._dt_svc = DragonTigerService()

    def build(self, parent):
        C = theme()
        body = tk.Frame(parent, bg=C['bg'], padx=10, pady=8)
        body.pack(fill='both', expand=True)

        # Sub-notebook
        style_name = 'DragonTiger.TNotebook'
        style = ttk.Style()
        style.configure(style_name, background=C['bg'], borderwidth=0, tabmargins=0)
        style.configure(f'{style_name}.Tab', background=C['panel'], foreground=C['dim'],
                        font=('微软雅黑', 9), padding=[14, 6], borderwidth=0)
        style.map(f'{style_name}.Tab',
                  background=[('selected', C['bg'])],
                  foreground=[('selected', 'white')])

        sub_nb = ttk.Notebook(body, style=style_name)
        sub_nb.pack(fill='both', expand=True)

        # Tab 1: 当日龙虎榜
        daily_frame = tk.Frame(sub_nb, bg=C['bg'])
        sub_nb.add(daily_frame, text="  当日龙虎榜  ")
        self._build_daily_view(daily_frame)

        # Tab 2: 个股明细
        detail_frame = tk.Frame(sub_nb, bg=C['bg'])
        sub_nb.add(detail_frame, text="  席位明细  ")
        self._build_detail_view(detail_frame)

        # Tab 3: 机构排行
        inst_frame = tk.Frame(sub_nb, bg=C['bg'])
        sub_nb.add(inst_frame, text="  机构排行  ")

        # 🆕 v11+ responsive: sub_nb
        try:
            from ..ui.responsive_notebook import make_responsive
            make_responsive(sub_nb, full_threshold=85, short_threshold=50)
        except Exception:
            import traceback; traceback.print_exc()
        self._build_institution_view(inst_frame)

        self._sub_nb = sub_nb

    def _do_load_daily(self):
        date_str = self._dt_date_var.get().strip() or None
        def _worker():
            data = self._dt_svc.get_daily_analysis(date_str)
            state.ui_queue.put(lambda d=data: self._render_daily_list(d.get("items", [])))
        threading.Thread(target=_worker, daemon=True).start()

    def _switch_to_detail_tab(self, code):
        """从当日列表切换到明细 Tab 并加载。"""
        self._dt_detail_code_var.set(code)
        self._sub_nb.select(1)
        self._do_load_detail()
