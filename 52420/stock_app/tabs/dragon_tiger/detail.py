"""
dragon_tiger/detail.py — 个股席位明细 Mixin
"""
import tkinter as tk
from tkinter import ttk
from ...core.theme import get as theme
from ...app.state import state


class DragonTigerDetailMixin:
    """个股龙虎榜席位买卖明细"""

    def _build_detail_view(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['bg'])
        frame.pack(fill='both', expand=True)
        self._dt_detail_frame = frame

        # 输入
        toolbar = tk.Frame(frame, bg=C['bg'])
        toolbar.pack(fill='x', pady=(0, 4))
        tk.Label(toolbar, text="股票代码:", font=('微软雅黑', 9),
                 bg=C['bg'], fg=C['text']).pack(side='left')
        self._dt_detail_code_var = tk.StringVar()
        tk.Entry(toolbar, textvariable=self._dt_detail_code_var,
                 font=('微软雅黑', 9), width=10,
                 bg=C['card'], fg=C['text'], insertbackground='white'
                 ).pack(side='left', padx=(4, 8))
        from ...widgets import styled_btn
        styled_btn(toolbar, "查询", C['accent'],
                   self._do_load_detail).pack(side='left')

        # 买入席位
        tk.Label(frame, text="买入席位 TOP10", font=('微软雅黑', 9, 'bold'),
                 bg=C['bg'], fg=C['red']).pack(anchor='w', pady=(8, 2))
        cols = ("name", "buy", "sell", "net")
        self._dt_buy_tree = ttk.Treeview(frame, columns=cols, show='headings', height=5)
        for col, txt, w in [("name", "席位名称", 250), ("buy", "买入额", 100),
                             ("sell", "卖出额", 100), ("net", "净额", 100)]:
            self._dt_buy_tree.heading(col, text=txt)
            self._dt_buy_tree.column(col, width=w, anchor='center' if col != 'name' else 'w')
        self._dt_buy_tree.pack(fill='x', pady=(0, 6))
        self._dt_buy_tree.tag_configure('net_buy', foreground=C['red'])

        # 卖出席位
        tk.Label(frame, text="卖出席位 TOP10", font=('微软雅黑', 9, 'bold'),
                 bg=C['bg'], fg=C['green']).pack(anchor='w', pady=(4, 2))
        self._dt_sell_tree = ttk.Treeview(frame, columns=cols, show='headings', height=5)
        for col, txt, w in [("name", "席位名称", 250), ("buy", "买入额", 100),
                             ("sell", "卖出额", 100), ("net", "净额", 100)]:
            self._dt_sell_tree.heading(col, text=txt)
            self._dt_sell_tree.column(col, width=w, anchor='center' if col != 'name' else 'w')
        self._dt_sell_tree.pack(fill='x')
        self._dt_sell_tree.tag_configure('net_sell', foreground=C['green'])

    def _render_detail(self, detail):
        C = theme()
        buys = detail.get("buy_institutions", [])
        sells = detail.get("sell_institutions", [])

        for tree, items, tag in [
            (self._dt_buy_tree, buys, 'net_buy'),
            (self._dt_sell_tree, sells, 'net_sell'),
        ]:
            for i in tree.get_children():
                tree.delete(i)
            for it in items:
                tree.insert('', 'end', values=(
                    it.get("name", ""),
                    self._fmt_val(it.get("buy_amount", 0)),
                    self._fmt_val(it.get("sell_amount", 0)),
                    self._fmt_val(it.get("net_amount", 0)),
                ), tags=(tag,))

    def _fmt_val(self, val):
        if not val:
            return "-"
        yi = val / 1e8
        if abs(yi) >= 0.01:
            return f"{yi:.2f}亿"
        return f"{val / 1e4:.0f}万"

    def _do_load_detail(self):
        code = self._dt_detail_code_var.get().strip()
        if not code or len(code) != 6:
            return
        def _worker():
            detail = self._dt_svc.get_stock_detail(code)
            state.ui_queue.put(lambda d=detail: self._render_detail(d))
        import threading
        threading.Thread(target=_worker, daemon=True).start()
