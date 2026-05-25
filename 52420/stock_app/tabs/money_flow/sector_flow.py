"""
money_flow/sector_flow.py — 板块资金流向 Mixin
"""
import tkinter as tk
from tkinter import ttk
from ...core.theme import get as theme


class MoneyFlowSectorMixin:
    """板块资金流向排行"""

    def _build_sector_flow(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['bg'])
        frame.pack(fill='both', expand=True)

        # 工具栏
        toolbar = tk.Frame(frame, bg=C['bg'])
        toolbar.pack(fill='x', pady=(0, 4))
        self._flow_sector_type = tk.StringVar(value="concept")
        for val, text in [("concept", "概念板块"), ("industry", "行业板块")]:
            tk.Radiobutton(toolbar, text=text, variable=self._flow_sector_type,
                          value=val, font=('微软雅黑', 8), bg=C['bg'], fg=C['text'],
                          selectcolor=C['card'], activebackground=C['bg'],
                          command=self._do_load_sector_flow).pack(side='left', padx=(0, 8))
        from ...widgets import styled_btn
        styled_btn(toolbar, "刷新", C['accent'],
                   self._do_load_sector_flow).pack(side='left')

        # 统计卡片 — 3 个卡片平均分配宽度
        self._flow_stats_row = tk.Frame(frame, bg=C['bg'])
        self._flow_stats_row.pack(fill='x', pady=(0, 4))
        self._flow_stat_labels = {}
        # 让三列平均分配，设置最小宽度
        for i in range(3):
            self._flow_stats_row.columnconfigure(i, weight=1, minsize=80)

        # Treeview — 占满所有剩余空间
        tree_frame = tk.Frame(frame, bg=C['bg'])
        tree_frame.pack(fill='both', expand=True)

        cols = ("rank", "name", "pct", "main_inflow", "main_pct", "super_large", "large")
        self._flow_sector_tree = ttk.Treeview(tree_frame, columns=cols, show='headings')
        # 不设置固定 height，让它自动填满
        for col, txt, w, anchor in [
            ("rank", "#", 40, 'center'),
            ("name", "板块", 120, 'w'),
            ("pct", "涨幅%", 65, 'center'),
            ("main_inflow", "主力净流入", 110, 'center'),
            ("main_pct", "主力占比%", 80, 'center'),
            ("super_large", "超大单", 100, 'center'),
            ("large", "大单", 100, 'center'),
        ]:
            self._flow_sector_tree.heading(col, text=txt)
            self._flow_sector_tree.column(col, width=w, anchor=anchor, minwidth=30)

        scroll = ttk.Scrollbar(tree_frame, orient='vertical', command=self._flow_sector_tree.yview)
        self._flow_sector_tree.configure(yscrollcommand=scroll.set)
        self._flow_sector_tree.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')

        self._flow_sector_tree.tag_configure('inflow', foreground=C['red'])
        self._flow_sector_tree.tag_configure('outflow', foreground=C['green'])

    def _render_sector_flow(self, data):
        C = theme()
        tree = self._flow_sector_tree
        for i in tree.get_children():
            tree.delete(i)

        sectors = data.get("sectors", [])
        # 更新统计卡片 — 3 个卡片平均分配宽度
        for w in self._flow_stats_row.winfo_children():
            w.destroy()

        net = data.get("net", 0)
        total_in = data.get("total_inflow", 0)
        total_out = data.get("total_outflow", 0)
        for col_idx, (label, value, color) in enumerate([
            ("净流入", net, C['red'] if net >= 0 else C['green']),
            ("总流入", total_in, C['red']),
            ("总流出", total_out, C['green']),
        ]):
            chip = tk.Frame(self._flow_stats_row, bg=C['card'])
            chip.grid(row=0, column=col_idx, sticky='nsew', padx=(0, 4), ipadx=12, ipady=6)
            self._flow_stats_row.columnconfigure(col_idx, weight=1)
            tk.Label(chip, text=label, font=('微软雅黑', 9),
                     bg=C['card'], fg=C['dim']).pack(anchor='w', padx=8, pady=(2, 0))
            tk.Label(chip, text=self._fmt_val(value), font=('微软雅黑', 14, 'bold'),
                     bg=C['card'], fg=color).pack(anchor='w', padx=8, pady=(0, 2))

        for idx, s in enumerate(sectors, 1):
            mf = s.get("main_inflow", 0) or 0
            tag = 'inflow' if mf > 0 else 'outflow'
            tree.insert('', 'end', values=(
                idx, s.get("name", ""),
                f"{s.get('change_pct', 0) or 0:+.2f}%",
                self._fmt_val(mf),
                f"{s.get('main_pct', 0) or 0:.1f}%",
                self._fmt_val(s.get("super_large", 0)),
                self._fmt_val(s.get("large", 0)),
            ), tags=(tag,))

    def _fmt_val(self, val):
        if not val:
            return "-"
        yi = val / 1e8
        if abs(yi) >= 0.01:
            return f"{yi:+.2f}亿"
        return f"{val / 1e4:+.0f}万"
