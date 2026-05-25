"""
复盘日记 Tab — 交易笔记/盈亏记录/胜率统计

组合 3 个 Mixin:
  JournalEditorMixin — 编辑器
  JournalListMixin   — 条目列表
  JournalStatsMixin  — 盈亏统计
"""
import threading
import time
import tkinter as tk
from ..tabs.base import BaseTab
from ..core.theme import get as theme
from ..app.state import state
from ..services.journal_service import JournalService
from .journal.editor import JournalEditorMixin
from .journal.list import JournalListMixin
from .journal.stats import JournalStatsMixin


class JournalTab(
    JournalEditorMixin,
    JournalListMixin,
    JournalStatsMixin,
    BaseTab,
):
    title = "复盘日记"

    def __init__(self, app):
        super().__init__(app)
        self._j_svc = JournalService()
        self._cur_entry_id = None
        self._cur_date_key = time.strftime("%Y%m%d")

    def build(self, parent):
        C = theme()
        body = tk.Frame(parent, bg=C['bg'], padx=10, pady=8)
        body.pack(fill='both', expand=True)

        from ..widgets import styled_btn
        # 工具栏
        toolbar = tk.Frame(body, bg=C['bg'])
        toolbar.pack(fill='x', pady=(0, 6))
        tk.Label(toolbar, text="复盘日记", font=('微软雅黑', 12, 'bold'),
                 bg=C['bg'], fg=C['text']).pack(side='left')
        styled_btn(toolbar, "今日", C['accent'],
                   self._go_today).pack(side='right')

        # PanedWindow: 左列表 + 右编辑器
        pw = tk.PanedWindow(body, bg=C['bg'], sashwidth=4,
                            sashrelief='flat', orient='horizontal')
        pw.pack(fill='both', expand=True)

        left = tk.Frame(pw, bg=C['bg'])
        pw.add(left, minsize=300)
        self._build_entry_list(left)

        right = tk.Frame(pw, bg=C['bg'])
        pw.add(right, minsize=350)
        self._build_editor(right)

        # 底部统计
        self._build_stats_bar(body)

        # 初始化日期
        self._j_date_var.set(self._cur_date_key)
        # 自动加载今日
        body.after(300, self._do_load_entries)

    def _go_today(self):
        self._cur_date_key = time.strftime("%Y%m%d")
        self._j_date_var.set(self._cur_date_key)
        self._do_load_entries()

    def _do_load_entries(self):
        date_key = self._j_date_var.get().strip()
        if not date_key:
            date_key = time.strftime("%Y%m%d")
            self._j_date_var.set(date_key)
        self._cur_date_key = date_key

        def _worker():
            data = self._j_svc.get_daily_summary(date_key)
            state.ui_queue.put(lambda d=data: self._on_entries_loaded(d))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_entries_loaded(self, data):
        entries = data.get("entries", [])
        self._render_entry_list(entries)
        self._render_stats(data)

    def _do_search(self):
        keyword = self._j_search_var.get().strip()
        if not keyword:
            return

        def _worker():
            results = self._j_svc.search(keyword)
            state.ui_queue.put(lambda r=results: self._render_entry_list(r))

        threading.Thread(target=_worker, daemon=True).start()

    def _do_save_entry(self):
        data = self._get_editor_data()
        if not data.get("content"):
            self._editor_status.config(text="内容不能为空")
            return

        if self._cur_entry_id:
            # 更新现有条目
            from ..repositories.journal_repository import journal_repo
            journal_repo.update(self._cur_date_key, self._cur_entry_id, **data)
            self._editor_status.config(text="已更新")
        else:
            # 新建
            entry_id = self._j_svc.create_entry(
                title=data["title"],
                content=data["content"],
                trade_type=data["trade_type"],
                pnl=data["pnl"],
                pnl_pct=data["pnl_pct"],
                tags=data["tags"],
                date_key=self._cur_date_key,
            )
            self._cur_entry_id = entry_id
            self._editor_status.config(text=f"已保存: {entry_id}")

        # 刷新列表
        self._do_load_entries()

    def _do_new_entry(self):
        self._clear_editor()
        self._editor_status.config(text="新条目")
