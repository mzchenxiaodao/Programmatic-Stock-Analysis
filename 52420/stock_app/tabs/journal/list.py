"""
journal/list.py — 日记列表 Mixin
"""
import tkinter as tk
from tkinter import ttk
from ...core.theme import get as theme


class JournalListMixin:
    """日记条目列表 + 日期导航 + 搜索"""

    def _build_entry_list(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['panel'],
                         highlightbackground=C['border'], highlightthickness=1)
        frame.pack(fill='both', expand=True)
        self._list_frame = frame

        # 工具栏
        toolbar = tk.Frame(frame, bg=C['panel'])
        toolbar.pack(fill='x', padx=6, pady=(6, 2))

        tk.Label(toolbar, text="日期:", font=('微软雅黑', 9),
                 bg=C['panel'], fg=C['text']).pack(side='left')
        self._j_date_var = tk.StringVar()
        tk.Entry(toolbar, textvariable=self._j_date_var,
                 font=('微软雅黑', 9), width=12,
                 bg=C['card'], fg=C['text'], insertbackground='white'
                 ).pack(side='left', padx=(4, 4))

        from ...widgets import styled_btn
        styled_btn(toolbar, "加载", C['accent'],
                   self._do_load_entries).pack(side='left', padx=(0, 4))

        # 搜索
        self._j_search_var = tk.StringVar()
        tk.Entry(toolbar, textvariable=self._j_search_var,
                 font=('微软雅黑', 9), width=12,
                 bg=C['card'], fg=C['text'], insertbackground='white'
                 ).pack(side='right')
        styled_btn(toolbar, "搜索", C['dim'],
                   self._do_search).pack(side='right', padx=(0, 4))

        self._j_list_status = tk.Label(toolbar, text="", font=('微软雅黑', 8),
                                        bg=C['panel'], fg=C['dim'])
        self._j_list_status.pack(side='right', padx=(0, 8))

        # Treeview
        cols = ("time", "title", "type", "pnl", "tags")
        self._j_list_tree = ttk.Treeview(frame, columns=cols, show='headings', height=10)
        for col, txt, w, anchor in [
            ("time", "时间", 65, 'center'),
            ("title", "标题", 150, 'w'),
            ("type", "类型", 50, 'center'),
            ("pnl", "盈亏", 70, 'center'),
            ("tags", "标签", 120, 'w'),
        ]:
            self._j_list_tree.heading(col, text=txt)
            self._j_list_tree.column(col, width=w, anchor=anchor)

        scroll = ttk.Scrollbar(frame, orient='vertical', command=self._j_list_tree.yview)
        self._j_list_tree.configure(yscrollcommand=scroll.set)
        self._j_list_tree.pack(fill='both', expand=True, padx=6, pady=(0, 6))
        scroll.pack(side='right', fill='y', padx=(0, 6))

        self._j_list_tree.tag_configure('profit', foreground=C['red'])
        self._j_list_tree.tag_configure('loss', foreground=C['green'])
        self._j_list_tree.tag_configure('normal', foreground=C['text'])

        self._j_list_tree.bind('<<TreeviewSelect>>', self._on_entry_select)

        # 存储条目数据
        self._j_entries = []

    def _render_entry_list(self, entries):
        self._j_entries = entries
        tree = self._j_list_tree
        for i in tree.get_children():
            tree.delete(i)

        type_map = {
            "observation": "观察", "buy": "买入",
            "sell": "卖出", "hold": "持仓",
        }

        for entry in entries:
            pnl = entry.get("pnl")
            if pnl is not None:
                tag = 'profit' if pnl > 0 else ('loss' if pnl < 0 else 'normal')
                pnl_str = f"{pnl:+.0f}" if isinstance(pnl, (int, float)) else str(pnl)
            else:
                tag = 'normal'
                pnl_str = "-"

            tags_str = ", ".join(entry.get("tags", []))
            tree.insert('', 'end', values=(
                entry.get("time", ""),
                entry.get("title", ""),
                type_map.get(entry.get("trade_type", ""), entry.get("trade_type", "")),
                pnl_str,
                tags_str,
            ), tags=(tag,))

        self._j_list_status.config(text=f"共 {len(entries)} 条")

    def _on_entry_select(self, event):
        sel = self._j_list_tree.selection()
        if not sel:
            return
        idx = self._j_list_tree.index(sel[0])
        if 0 <= idx < len(self._j_entries):
            entry = self._j_entries[idx]
            self._cur_entry_id = entry.get("id")
            self._load_entry_to_editor(entry)
