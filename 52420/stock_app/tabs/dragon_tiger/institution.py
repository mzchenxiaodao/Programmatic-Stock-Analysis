"""
dragon_tiger/institution.py — 机构活跃度排行 Mixin
"""
import tkinter as tk
from tkinter import ttk
from ...core.theme import get as theme
from ...app.state import state


class DragonTigerInstitutionMixin:
    """机构活跃度排行"""

    def _build_institution_view(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['bg'])
        frame.pack(fill='both', expand=True)
        self._dt_inst_frame = frame

        toolbar = tk.Frame(frame, bg=C['bg'])
        toolbar.pack(fill='x', pady=(0, 4))
        tk.Label(toolbar, text="统计天数:", font=('微软雅黑', 9),
                 bg=C['bg'], fg=C['text']).pack(side='left')
        self._dt_days_var = tk.StringVar(value="30")
        tk.Entry(toolbar, textvariable=self._dt_days_var,
                 font=('微软雅黑', 9), width=6,
                 bg=C['card'], fg=C['text'], insertbackground='white'
                 ).pack(side='left', padx=(4, 8))
        from ...widgets import styled_btn
        styled_btn(toolbar, "查询", C['accent'],
                   self._do_load_institutions).pack(side='left')

        self._dt_inst_status = tk.Label(toolbar, text="", font=('微软雅黑', 8),
                                         bg=C['bg'], fg=C['dim'])
        self._dt_inst_status.pack(side='right')

        # Treeview
        cols = ("rank", "name", "buy", "sell", "net", "stocks")
        self._dt_inst_tree = ttk.Treeview(frame, columns=cols, show='headings', height=16)
        for col, txt, w, anchor in [
            ("rank", "#", 35, 'center'),
            ("name", "机构名称", 200, 'w'),
            ("buy", "累计买入", 100, 'center'),
            ("sell", "累计卖出", 100, 'center'),
            ("net", "净额", 100, 'center'),
            ("stocks", "涉及股票数", 80, 'center'),
        ]:
            self._dt_inst_tree.heading(col, text=txt)
            self._dt_inst_tree.column(col, width=w, anchor=anchor)

        scroll = ttk.Scrollbar(frame, orient='vertical', command=self._dt_inst_tree.yview)
        self._dt_inst_tree.configure(yscrollcommand=scroll.set)
        self._dt_inst_tree.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')

        self._dt_inst_tree.tag_configure('top3', foreground=C['star'])
        self._dt_inst_tree.tag_configure('net_buy', foreground=C['red'])
        self._dt_inst_tree.tag_configure('net_sell', foreground=C['green'])

    def _render_institutions(self, institutions):
        C = theme()
        tree = self._dt_inst_tree
        for i in tree.get_children():
            tree.delete(i)
        self._dt_inst_status.config(text=f"共 {len(institutions)} 家")
        for idx, inst in enumerate(institutions[:50], 1):
            net = inst.get("net", 0)
            tag = 'top3' if idx <= 3 else ('net_buy' if net > 0 else 'net_sell')
            tree.insert('', 'end', values=(
                idx,
                inst.get("institution_name", ""),
                self._fmt_val(inst.get("total_buy", 0)),
                self._fmt_val(inst.get("total_sell", 0)),
                self._fmt_val(net),
                inst.get("stock_count", 0),
            ), tags=(tag,))

    def _fmt_val(self, val):
        if not val:
            return "-"
        yi = val / 1e8
        if abs(yi) >= 0.01:
            return f"{yi:.2f}亿"
        return f"{val / 1e4:.0f}万"

    def _do_load_institutions(self):
        try:
            days = int(self._dt_days_var.get())
        except ValueError:
            days = 30
        def _worker():
            data = self._dt_svc.get_institution_ranking(days)
            state.ui_queue.put(lambda d=data: self._render_institutions(d))
        import threading
        threading.Thread(target=_worker, daemon=True).start()
