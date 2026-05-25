"""
journal/stats.py — 盈亏统计 Mixin
"""
import tkinter as tk
from ...core.theme import get as theme


class JournalStatsMixin:
    """盈亏统计卡片"""

    def _build_stats_bar(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['panel'],
                         highlightbackground=C['border'], highlightthickness=1)
        frame.pack(fill='x', pady=(4, 0))
        self._stats_frame = frame

        tk.Label(frame, text="盈亏统计", font=('微软雅黑', 9, 'bold'),
                 bg=C['panel'], fg=C['accent']).pack(anchor='w', padx=10, pady=(6, 2))

        self._stats_row = tk.Frame(frame, bg=C['panel'])
        self._stats_row.pack(fill='x', padx=10, pady=(0, 6))

    def _render_stats(self, pnl_data):
        C = theme()
        for w in self._stats_row.winfo_children():
            w.destroy()

        total = pnl_data.get("total_pnl", 0) or 0
        trades = pnl_data.get("total_trades", 0)
        wins = pnl_data.get("win_count", 0)
        losses = pnl_data.get("loss_count", 0)
        win_rate = pnl_data.get("win_rate", 0)

        stats = [
            ("总盈亏", f"{total:+.0f}", C['red'] if total > 0 else (C['green'] if total < 0 else C['dim'])),
            ("交易次数", str(trades), C['accent']),
            ("盈利", str(wins), C['red']),
            ("亏损", str(losses), C['green']),
            ("胜率", f"{win_rate}%", C['star'] if win_rate >= 50 else C['dim']),
        ]

        for label, value, color in stats:
            chip = tk.Frame(self._stats_row, bg=C['card'])
            chip.pack(side='left', padx=(0, 8), ipadx=6, ipady=3)
            tk.Label(chip, text=label, font=('微软雅黑', 8),
                     bg=C['card'], fg=C['dim']).pack(anchor='w', padx=6)
            tk.Label(chip, text=value, font=('微软雅黑', 12, 'bold'),
                     bg=C['card'], fg=color).pack(anchor='w', padx=6)
