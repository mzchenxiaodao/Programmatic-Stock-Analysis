"""
market_overview/timeline.py — 涨停时间线 Mixin
"""
import tkinter as tk
from tkinter import ttk
from ...core.theme import get as theme
from ...widgets import attach_code_links


class MarketTimelineMixin:
    """涨停时间分布 Treeview"""

    def _build_timeline(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['panel'],
                         highlightbackground=C['border'], highlightthickness=1)
        frame.pack(fill='both', expand=True, pady=(0, 4))
        self._tl_frame = frame

        hdr = tk.Frame(frame, bg=C['panel'])
        hdr.pack(fill='x')
        tk.Label(hdr, text="涨停时间线", font=('微软雅黑', 9, 'bold'),
                 bg=C['panel'], fg=C['accent']).pack(side='left', padx=10, pady=4)
        self._tl_count_label = tk.Label(hdr, text="", font=('微软雅黑', 8),
                                         bg=C['panel'], fg=C['dim'])
        self._tl_count_label.pack(side='left', pady=4)

        cols = ("time", "code", "name", "pct", "amount", "streak", "reason")
        self._tl_tree = ttk.Treeview(frame, columns=cols, show='headings', height=8)
        for col, txt, w, anchor in [
            ("time", "涨停时间", 80, 'center'),
            ("code", "代码", 65, 'center'),
            ("name", "名称", 90, 'w'),
            ("pct", "涨幅%", 60, 'center'),
            ("amount", "成交额", 80, 'center'),
            ("streak", "连板", 45, 'center'),
            ("reason", "板块/原因", 150, 'w'),
        ]:
            self._tl_tree.heading(col, text=txt)
            self._tl_tree.column(col, width=w, anchor=anchor)

        scroll = ttk.Scrollbar(frame, orient='vertical', command=self._tl_tree.yview)
        self._tl_tree.configure(yscrollcommand=scroll.set)
        self._tl_tree.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')

        self._tl_tree.tag_configure('streak3', foreground=C['star'])
        self._tl_tree.tag_configure('streak2', foreground=C['orange'])
        self._tl_tree.tag_configure('normal', foreground=C['text'])

        # 双击分析
        self._tl_tree.bind('<Double-1>', self._on_timeline_double_click)

    def _render_timeline(self, timeline_data):
        if timeline_data is None:
            timeline_data = []
        C = theme()
        tree = self._tl_tree
        for i in tree.get_children():
            tree.delete(i)

        self._tl_count_label.config(text=f"共 {len(timeline_data)} 只")

        for item in timeline_data:
            code = item.get("code", "")
            name = item.get("name", "")
            pct = item.get("change_pct", 0) or 0
            amount = item.get("amount", 0) or 0
            streak = item.get("streak", 1) or 1
            reason = item.get("reason", "")
            time_str = item.get("limit_up_time", "")

            # 格式化时间 (通常为 HHMMSS)
            if time_str and len(str(time_str)) == 6:
                ts = str(time_str)
                time_str = f"{ts[:2]}:{ts[2:4]}:{ts[4:6]}"

            amount_str = f"{amount / 1e8:.1f}亿" if amount >= 1e8 else f"{amount / 1e4:.0f}万" if amount >= 1e4 else str(amount)

            if streak >= 3:
                tag = 'streak3'
            elif streak >= 2:
                tag = 'streak2'
            else:
                tag = 'normal'

            tree.insert('', 'end', values=(
                time_str, code, name, f"{pct:+.2f}%", amount_str,
                f"{streak}板" if streak > 1 else "-", reason,
            ), tags=(tag,))

    def _on_timeline_double_click(self, event):
        tree = self._tl_tree
        sel = tree.selection()
        if not sel:
            return
        vals = tree.item(sel[0], 'values')
        if len(vals) >= 3:
            code, name = vals[1], vals[2]
            self.app.show_stock_popup(code, name)
