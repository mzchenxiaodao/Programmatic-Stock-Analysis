"""
consecutive/history.py — 连板历史统计 Mixin
"""
import tkinter as tk
from tkinter import ttk
from ...core.theme import get as theme


class ConsecutiveHistoryMixin:
    """连板历史统计趋势"""

    def _build_history_view(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['panel'],
                         highlightbackground=C['border'], highlightthickness=1)
        frame.pack(fill='both', expand=True, pady=(6, 0))
        self._cl_hist_frame = frame

        tk.Label(frame, text="历史连板统计", font=('微软雅黑', 9, 'bold'),
                 bg=C['panel'], fg=C['accent']).pack(anchor='w', padx=10, pady=(6, 2))

        cols = ("date", "total", "c2", "c3", "c4plus")
        self._cl_hist_tree = ttk.Treeview(frame, columns=cols, show='headings', height=8)
        for col, txt, w, anchor in [
            ("date", "日期", 85, 'center'),
            ("total", "涨停总数", 70, 'center'),
            ("c2", "2板", 50, 'center'),
            ("c3", "3板", 50, 'center'),
            ("c4plus", "4板+", 50, 'center'),
        ]:
            self._cl_hist_tree.heading(col, text=txt)
            self._cl_hist_tree.column(col, width=w, anchor=anchor)
        self._cl_hist_tree.pack(fill='both', expand=True, padx=4, pady=(0, 4))

        self._cl_hist_tree.tag_configure('high', foreground=C['star'])
        self._cl_hist_tree.tag_configure('mid', foreground=C['orange'])
        self._cl_hist_tree.tag_configure('low', foreground=C['text'])

    def _render_history(self, stats):
        tree = self._cl_hist_tree
        for i in tree.get_children():
            tree.delete(i)
        for s in stats:
            sc = s.get("streak_counts", {})
            c2 = sc.get(2, 0)
            c3 = sc.get(3, 0)
            c4 = sum(v for k, v in sc.items() if k >= 4)
            total = s.get("total", 0)
            tag = 'high' if c3 > 0 else ('mid' if c2 > 2 else 'low')
            tree.insert('', 'end', values=(
                s.get("date", ""), total, c2, c3, c4
            ), tags=(tag,))
