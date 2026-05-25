"""
market_overview/sector_rank.py — 板块涨跌排名 Mixin
"""
import tkinter as tk
from tkinter import ttk
from ...core.theme import get as theme


class MarketSectorRankMixin:
    """板块涨跌排名 (Top 5 + Bottom 5)"""

    def _build_sector_rank(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['bg'])
        frame.pack(fill='both', expand=True, pady=(0, 6))
        self._rank_frame = frame

        pw = tk.PanedWindow(frame, bg=C['bg'], sashwidth=4,
                            sashrelief='flat', orient='horizontal')
        pw.pack(fill='both', expand=True)

        # Top 涨幅板块
        left = tk.Frame(pw, bg=C['bg'])
        pw.add(left, minsize=250)
        tk.Label(left, text="  领涨板块", font=('微软雅黑', 9, 'bold'),
                 bg=C['bg'], fg=C['red']).pack(anchor='w', pady=(0, 4))
        self._top_tree = self._make_rank_tree(left)

        # Bottom 跌幅板块
        right = tk.Frame(pw, bg=C['bg'])
        pw.add(right, minsize=250)
        tk.Label(right, text="  领跌板块", font=('微软雅黑', 9, 'bold'),
                 bg=C['bg'], fg=C['green']).pack(anchor='w', pady=(0, 4))
        self._bottom_tree = self._make_rank_tree(right)

    def _make_rank_tree(self, parent):
        C = theme()
        cols = ("name", "pct", "inflow", "leader")
        tree = ttk.Treeview(parent, columns=cols, show='headings', height=6)
        for col, txt, w, anchor in [
            ("name", "板块", 120, 'w'),
            ("pct", "涨幅%", 65, 'center'),
            ("inflow", "主力净流入", 90, 'center'),
            ("leader", "龙头", 100, 'w'),
        ]:
            tree.heading(col, text=txt)
            tree.column(col, width=w, anchor=anchor)
        tree.pack(fill='both', expand=True)
        # 标签颜色
        tree.tag_configure('up_strong', foreground=C['red'])
        tree.tag_configure('up', foreground=C['orange'])
        tree.tag_configure('down', foreground=C['green'])
        return tree

    def _render_sector_rank(self, top_sectors, bottom_sectors):
        C = theme()
        for tree, sectors, base_tag in [
            (self._top_tree, top_sectors, 'up'),
            (self._bottom_tree, bottom_sectors, 'down'),
        ]:
            for i in tree.get_children():
                tree.delete(i)
            for s in sectors:
                pct = s.get("change_pct", 0) or 0
                inflow_yi = (s.get("main_inflow", 0) or 0) / 1e8
                leader = s.get("leader_name", "")
                tag = 'up_strong' if pct >= 3 else base_tag
                tree.insert('', 'end', values=(
                    s.get("name", ""),
                    f"{pct:+.2f}%",
                    f"{inflow_yi:+.1f}亿",
                    leader,
                ), tags=(tag,))
