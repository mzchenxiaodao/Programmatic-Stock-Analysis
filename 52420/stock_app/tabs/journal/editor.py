"""
journal/editor.py — 日记编辑器 Mixin
"""
import tkinter as tk
from ...core.theme import get as theme


TRADE_TYPES = [
    ("observation", "观察"),
    ("buy", "买入"),
    ("sell", "卖出"),
    ("hold", "持仓"),
]

TRADE_TAGS = ["追涨", "打板", "低吸", "半路", "止盈", "止损", "做T", "格局"]


class JournalEditorMixin:
    """日记编辑器: 可编辑文本 + 盈亏 + 标签"""

    def _build_editor(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['panel'],
                         highlightbackground=C['border'], highlightthickness=1)
        frame.pack(fill='both', expand=True)
        self._editor_frame = frame

        # 标题行
        title_row = tk.Frame(frame, bg=C['panel'])
        title_row.pack(fill='x', padx=10, pady=(8, 4))
        tk.Label(title_row, text="标题:", font=('微软雅黑', 9),
                 bg=C['panel'], fg=C['text']).pack(side='left')
        self._j_title_var = tk.StringVar()
        tk.Entry(title_row, textvariable=self._j_title_var,
                 font=('微软雅黑', 9), width=40,
                 bg=C['card'], fg=C['text'], insertbackground='white'
                 ).pack(side='left', padx=(4, 0), fill='x', expand=True)

        # 交易类型
        type_row = tk.Frame(frame, bg=C['panel'])
        type_row.pack(fill='x', padx=10, pady=(0, 4))
        tk.Label(type_row, text="类型:", font=('微软雅黑', 9),
                 bg=C['panel'], fg=C['text']).pack(side='left')
        self._j_type_var = tk.StringVar(value="observation")
        for val, text in TRADE_TYPES:
            tk.Radiobutton(type_row, text=text, variable=self._j_type_var,
                          value=val, font=('微软雅黑', 8), bg=C['panel'], fg=C['text'],
                          selectcolor=C['card'], activebackground=C['panel']
                          ).pack(side='left', padx=(4, 0))

        # 盈亏
        pnl_row = tk.Frame(frame, bg=C['panel'])
        pnl_row.pack(fill='x', padx=10, pady=(0, 4))
        tk.Label(pnl_row, text="盈亏:", font=('微软雅黑', 9),
                 bg=C['panel'], fg=C['text']).pack(side='left')
        self._j_pnl_var = tk.StringVar()
        tk.Entry(pnl_row, textvariable=self._j_pnl_var,
                 font=('微软雅黑', 9), width=10,
                 bg=C['card'], fg=C['text'], insertbackground='white'
                 ).pack(side='left', padx=(4, 8))
        tk.Label(pnl_row, text="元  盈亏%:", font=('微软雅黑', 9),
                 bg=C['panel'], fg=C['text']).pack(side='left')
        self._j_pnl_pct_var = tk.StringVar()
        tk.Entry(pnl_row, textvariable=self._j_pnl_pct_var,
                 font=('微软雅黑', 9), width=8,
                 bg=C['card'], fg=C['text'], insertbackground='white'
                 ).pack(side='left', padx=(4, 0))

        # 标签按钮
        tag_row = tk.Frame(frame, bg=C['panel'])
        tag_row.pack(fill='x', padx=10, pady=(0, 4))
        tk.Label(tag_row, text="标签:", font=('微软雅黑', 9),
                 bg=C['panel'], fg=C['text']).pack(side='left')
        self._j_tag_vars = {}
        for tag in TRADE_TAGS:
            var = tk.BooleanVar(value=False)
            self._j_tag_vars[tag] = var
            tk.Checkbutton(tag_row, text=tag, variable=var,
                          font=('微软雅黑', 8), bg=C['panel'], fg=C['text'],
                          selectcolor=C['card'], activebackground=C['panel']
                          ).pack(side='left', padx=(4, 0))

        # 内容编辑区
        self._j_text = tk.Text(frame, font=('微软雅黑', 9), wrap='word',
                                bg=C['card'], fg=C['text'], insertbackground='white',
                                relief='flat', padx=8, pady=8, height=10)
        self._j_text.pack(fill='both', expand=True, padx=10, pady=(0, 4))

        # 按钮行
        btn_row = tk.Frame(frame, bg=C['panel'])
        btn_row.pack(fill='x', padx=10, pady=(0, 8))
        from ...widgets import styled_btn
        styled_btn(btn_row, "保存", C['accent'],
                   self._do_save_entry).pack(side='left')
        styled_btn(btn_row, "新建", C['yellow'],
                   self._do_new_entry).pack(side='left', padx=(8, 0))
        self._editor_status = tk.Label(btn_row, text="", font=('微软雅黑', 8),
                                        bg=C['panel'], fg=C['dim'])
        self._editor_status.pack(side='right')

    def _load_entry_to_editor(self, entry):
        """将条目加载到编辑器。"""
        self._j_title_var.set(entry.get("title", ""))
        self._j_type_var.set(entry.get("trade_type", "observation"))
        pnl = entry.get("pnl")
        self._j_pnl_var.set(str(pnl) if pnl is not None else "")
        pnl_pct = entry.get("pnl_pct")
        self._j_pnl_pct_var.set(str(pnl_pct) if pnl_pct is not None else "")

        # 标签
        tags = entry.get("tags", [])
        for tag, var in self._j_tag_vars.items():
            var.set(tag in tags)

        # 内容
        self._j_text.delete('1.0', 'end')
        self._j_text.insert('1.0', entry.get("content", ""))

    def _clear_editor(self):
        """清空编辑器。"""
        self._j_title_var.set("")
        self._j_type_var.set("observation")
        self._j_pnl_var.set("")
        self._j_pnl_pct_var.set("")
        for var in self._j_tag_vars.values():
            var.set(False)
        self._j_text.delete('1.0', 'end')
        self._cur_entry_id = None

    def _get_editor_data(self):
        """从编辑器收集数据。"""
        title = self._j_title_var.get().strip()
        content = self._j_text.get('1.0', 'end').strip()
        trade_type = self._j_type_var.get()

        pnl = None
        try:
            pnl_str = self._j_pnl_var.get().strip()
            if pnl_str:
                pnl = float(pnl_str)
        except ValueError:
            pass

        pnl_pct = None
        try:
            pnl_pct_str = self._j_pnl_pct_var.get().strip()
            if pnl_pct_str:
                pnl_pct = float(pnl_pct_str)
        except ValueError:
            pass

        tags = [tag for tag, var in self._j_tag_vars.items() if var.get()]

        return {
            "title": title or "无标题",
            "content": content,
            "trade_type": trade_type,
            "pnl": pnl,
            "pnl_pct": pnl_pct,
            "tags": tags,
        }
