"""
market_overview/breadth.py — 涨跌家数统计 Mixin
"""
import tkinter as tk
from ...core.theme import get as theme


class MarketBreadthMixin:
    """市场广度: 上涨/下跌/涨停/跌停家数"""

    def _build_breadth_panel(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['panel'],
                         highlightbackground=C['border'], highlightthickness=1)
        frame.pack(fill='x', pady=(0, 6), ipady=6)
        self._breadth_frame = frame

        tk.Label(frame, text="涨跌统计", font=('微软雅黑', 9, 'bold'),
                 bg=C['panel'], fg=C['accent']).pack(anchor='w', padx=10)

        self._breadth_row = tk.Frame(frame, bg=C['panel'])
        self._breadth_row.pack(fill='x', padx=10, pady=(4, 0))
        self._breadth_labels = {}

    def _render_breadth(self, breadth):
        if not breadth or isinstance(breadth, dict) and "error" in breadth:
            return
        C = theme()
        # 清除旧的
        for w in self._breadth_row.winfo_children():
            w.destroy()
        self._breadth_labels.clear()

        stats = [
            ("上涨", breadth.get("up_count", 0), C['red']),
            ("下跌", breadth.get("down_count", 0), C['green']),
            ("平盘", breadth.get("flat_count", 0), C['dim']),
            ("涨停", breadth.get("limit_up_count", 0), C['star']),
            ("跌停", breadth.get("limit_down_count", 0), C['green']),
        ]
        total = breadth.get("total_count", 0)

        for label, value, color in stats:
            chip = tk.Frame(self._breadth_row, bg=C['card'])
            chip.pack(side='left', padx=(0, 8), ipadx=6, ipady=3)
            tk.Label(chip, text=label, font=('微软雅黑', 8),
                     bg=C['card'], fg=C['dim']).pack(anchor='w', padx=6)
            tk.Label(chip, text=str(value), font=('微软雅黑', 14, 'bold'),
                     bg=C['card'], fg=color).pack(anchor='w', padx=6)
            self._breadth_labels[label] = chip

        # 总数
        chip = tk.Frame(self._breadth_row, bg=C['card'])
        chip.pack(side='left', padx=(0, 8), ipadx=6, ipady=3)
        tk.Label(chip, text="总数", font=('微软雅黑', 8),
                 bg=C['card'], fg=C['dim']).pack(anchor='w', padx=6)
        tk.Label(chip, text=str(total), font=('微软雅黑', 14, 'bold'),
                 bg=C['card'], fg=C['accent']).pack(anchor='w', padx=6)
