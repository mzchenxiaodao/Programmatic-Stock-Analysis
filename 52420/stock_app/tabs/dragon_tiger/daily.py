"""
dragon_tiger/daily.py — 当日龙虎榜列表 Mixin
"""
import tkinter as tk
from tkinter import ttk
from ...core.theme import get as theme


class DragonTigerDailyMixin:
    """当日龙虎榜明细列表"""

    def _build_daily_view(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['bg'])
        frame.pack(fill='both', expand=True)

        # 日期选择 + 刷新
        toolbar = tk.Frame(frame, bg=C['bg'])
        toolbar.pack(fill='x', pady=(0, 4))
        tk.Label(toolbar, text="日期:", font=('微软雅黑', 9),
                 bg=C['bg'], fg=C['text']).pack(side='left')
        self._dt_date_var = tk.StringVar()
        date_entry = tk.Entry(toolbar, textvariable=self._dt_date_var,
                              font=('微软雅黑', 9), width=12,
                              bg=C['card'], fg=C['text'], insertbackground='white')
        date_entry.pack(side='left', padx=(4, 8))
        self._dt_date_var.set("")
        tk.Label(toolbar, text="(留空=今日)", font=('微软雅黑', 8),
                 bg=C['bg'], fg=C['dim']).pack(side='left')

        from ...widgets import styled_btn
        styled_btn(toolbar, "查询", C['accent'],
                   self._do_load_daily).pack(side='left', padx=(8, 0))

        self._dt_status = tk.Label(toolbar, text="", font=('微软雅黑', 8),
                                    bg=C['bg'], fg=C['dim'])
        self._dt_status.pack(side='right')

        # Treeview
        cols = ("code", "name", "pct", "reason", "buy", "sell", "net")
        self._dt_daily_tree = ttk.Treeview(frame, columns=cols, show='headings', height=18)
        for col, txt, w, anchor in [
            ("code", "代码", 65, 'center'),
            ("name", "名称", 90, 'w'),
            ("pct", "涨幅%", 60, 'center'),
            ("reason", "上榜原因", 200, 'w'),
            ("buy", "买入额", 85, 'center'),
            ("sell", "卖出额", 85, 'center'),
            ("net", "净额", 85, 'center'),
        ]:
            self._dt_daily_tree.heading(col, text=txt)
            self._dt_daily_tree.column(col, width=w, anchor=anchor)

        scroll = ttk.Scrollbar(frame, orient='vertical', command=self._dt_daily_tree.yview)
        self._dt_daily_tree.configure(yscrollcommand=scroll.set)
        self._dt_daily_tree.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')

        self._dt_daily_tree.tag_configure('net_buy', foreground=C['red'])
        self._dt_daily_tree.tag_configure('net_sell', foreground=C['green'])

        # 双击查看明细
        self._dt_daily_tree.bind('<Double-1>', self._on_dt_double_click)
        # 右键菜单
        self._dt_daily_tree.bind('<Button-3>', self._on_dt_right_click)

    def _render_daily_list(self, items):
        C = theme()
        tree = self._dt_daily_tree
        for i in tree.get_children():
            tree.delete(i)
        self._dt_status.config(text=f"共 {len(items)} 条")
        for it in items:
            code = it.get("code", "")
            name = it.get("name", "")
            pct = it.get("change_pct", 0) or 0
            reason = it.get("reason", "")
            buy = it.get("buy_total", 0) or 0
            sell = it.get("sell_total", 0) or 0
            net = it.get("net_amount", 0) or 0

            tag = 'net_buy' if net > 0 else 'net_sell'
            tree.insert('', 'end', values=(
                code, name, f"{pct:+.2f}%", reason,
                self._fmt_amount(buy), self._fmt_amount(sell),
                self._fmt_amount(net),
            ), tags=(tag,))

    def _fmt_amount(self, val):
        if not val:
            return "-"
        yi = val / 1e8
        if abs(yi) >= 1:
            return f"{yi:.2f}亿"
        return f"{val / 1e4:.0f}万"

    def _on_dt_double_click(self, event):
        sel = self._dt_daily_tree.selection()
        if not sel:
            return
        vals = self._dt_daily_tree.item(sel[0], 'values')
        if len(vals) >= 2:
            self.app.show_stock_popup(vals[0], vals[1])

    def _on_dt_right_click(self, event):
        sel = self._dt_daily_tree.selection()
        if not sel:
            return
        C = theme()
        vals = self._dt_daily_tree.item(sel[0], 'values')
        if len(vals) < 2:
            return
        code, name = vals[0], vals[1]

        menu = tk.Menu(self.app.root, tearoff=0,
                       bg=C['card'], fg=C['text'],
                       activebackground=C['acc_dark'], activeforeground='white')
        menu.add_command(label="分析此股", command=lambda: self._dt_analyze(code, name))
        menu.add_command(label="推送同花顺", command=lambda: self.app.push_to_hexin(code))
        menu.add_command(label="查看席位明细", command=lambda: self._show_dt_detail(code))
        menu.tk_popup(event.x_root, event.y_root)

    def _dt_analyze(self, code, name):
        from ...core import config as cfg
        from ...app.event_bus import bus, Events
        bus.emit(Events.REQUEST_BATCH_RUN, [{"name": name, "code": code}], "龙虎榜")

    def _show_dt_detail(self, code):
        """加载并显示个股席位明细。"""
        if hasattr(self, '_switch_to_detail_tab'):
            self._switch_to_detail_tab(code)
