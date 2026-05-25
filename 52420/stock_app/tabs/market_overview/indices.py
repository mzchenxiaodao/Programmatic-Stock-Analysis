"""
market_overview/indices.py — 指数卡片 Mixin
"""
import tkinter as tk
from ...core.theme import get as theme


class MarketIndicesMixin:
    """主要指数卡片 (上证/深证/创业板)"""

    def _build_indices_row(self, parent):
        C = theme()
        self._idx_frame = tk.Frame(parent, bg=C['bg'])
        self._idx_frame.pack(fill='x', pady=(0, 6))
        self._idx_widgets = []

    def _render_indices(self, indices):
        if not indices:
            return
        C = theme()
        # 清除旧的
        for w in self._idx_widgets:
            w.destroy()
        self._idx_widgets.clear()

        for idx in indices:
            name = idx.get("name", "")
            price = idx.get("price", 0)
            pct = idx.get("change_pct", 0)
            amt = idx.get("change_amt", 0)

            color = C['red'] if pct > 0 else (C['green'] if pct < 0 else C['dim'])
            bg = C['panel']

            card = tk.Frame(self._idx_frame, bg=bg,
                            highlightbackground=C['border'], highlightthickness=1)
            card.pack(side='left', fill='both', expand=True, padx=(0, 6), ipady=6, ipadx=8)
            self._idx_widgets.append(card)

            # 指数名
            tk.Label(card, text=name, font=('微软雅黑', 9),
                     bg=bg, fg=C['dim']).pack(anchor='w', padx=8)
            # 点位
            tk.Label(card, text=f"{price:.2f}" if isinstance(price, (int, float)) else str(price),
                     font=('微软雅黑', 16, 'bold'), bg=bg, fg=color).pack(anchor='w', padx=8)
            # 涨跌幅 + 涨跌额
            pct_str = f"{pct:+.2f}%" if isinstance(pct, (int, float)) else str(pct)
            amt_str = f"{amt:+.2f}" if isinstance(amt, (int, float)) else str(amt)
            row = tk.Frame(card, bg=bg)
            row.pack(anchor='w', padx=8)
            tk.Label(row, text=pct_str, font=('微软雅黑', 10, 'bold'),
                     bg=bg, fg=color).pack(side='left')
            tk.Label(row, text=f"  {amt_str}", font=('微软雅黑', 9),
                     bg=bg, fg=C['dim']).pack(side='left')
