"""
money_flow/stock_flow.py — 个股资金流向排行 Mixin
"""
import tkinter as tk
from tkinter import ttk
from ...core.theme import get as theme


class MoneyFlowStockMixin:
    """个股资金流向排行"""

    def _build_stock_flow(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['bg'])
        frame.pack(fill='both', expand=True)

        toolbar = tk.Frame(frame, bg=C['bg'])
        toolbar.pack(fill='x', pady=(0, 4))
        self._flow_market = tk.StringVar(value="all")
        for val, text in [("all", "全部"), ("sh", "沪市"), ("sz", "深市")]:
            tk.Radiobutton(toolbar, text=text, variable=self._flow_market,
                          value=val, font=('微软雅黑', 8), bg=C['bg'], fg=C['text'],
                          selectcolor=C['card'], activebackground=C['bg'],
                          command=self._do_load_stock_flow).pack(side='left', padx=(0, 8))
        from ...widgets import styled_btn
        styled_btn(toolbar, "刷新", C['accent'],
                   self._do_load_stock_flow).pack(side='left')

        # Treeview
        cols = ("rank", "code", "name", "pct", "price", "main_inflow", "main_pct")
        self._flow_stock_tree = ttk.Treeview(frame, columns=cols, show='headings', height=16)
        for col, txt, w, anchor in [
            ("rank", "#", 35, 'center'),
            ("code", "代码", 65, 'center'),
            ("name", "名称", 90, 'w'),
            ("pct", "涨幅%", 60, 'center'),
            ("price", "现价", 70, 'center'),
            ("main_inflow", "主力净流入", 100, 'center'),
            ("main_pct", "主力占比%", 70, 'center'),
        ]:
            self._flow_stock_tree.heading(col, text=txt)
            self._flow_stock_tree.column(col, width=w, anchor=anchor)

        scroll = ttk.Scrollbar(frame, orient='vertical', command=self._flow_stock_tree.yview)
        self._flow_stock_tree.configure(yscrollcommand=scroll.set)
        self._flow_stock_tree.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')

        self._flow_stock_tree.tag_configure('inflow', foreground=C['red'])
        self._flow_stock_tree.tag_configure('outflow', foreground=C['green'])
        self._flow_stock_tree.bind('<Double-1>', self._on_stock_flow_double)

    def _render_stock_flow(self, stocks):
        tree = self._flow_stock_tree
        for i in tree.get_children():
            tree.delete(i)
        for idx, s in enumerate(stocks, 1):
            mf = s.get("main_inflow", 0) or 0
            tag = 'inflow' if mf > 0 else 'outflow'
            tree.insert('', 'end', values=(
                idx, s.get("code", ""), s.get("name", ""),
                f"{s.get('change_pct', 0) or 0:+.2f}%",
                s.get("price", 0),
                self._fmt_val(mf),
                f"{s.get('main_pct', 0) or 0:.1f}%",
            ), tags=(tag,))

    def _fmt_val(self, val):
        if not val:
            return "-"
        yi = val / 1e8
        if abs(yi) >= 0.01:
            return f"{yi:+.2f}亿"
        return f"{val / 1e4:+.0f}万"

    def _on_stock_flow_double(self, event):
        sel = self._flow_stock_tree.selection()
        if not sel:
            return
        vals = self._flow_stock_tree.item(sel[0], 'values')
        if len(vals) >= 3:
            self.app.show_stock_popup(vals[1], vals[2])
