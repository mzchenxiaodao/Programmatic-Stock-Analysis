"""
JournalService — 复盘日记业务逻辑

纯业务逻辑,不 import tkinter。
"""
import re
import time
from ..repositories.journal_repository import journal_repo

_CODE_PATTERN = re.compile(r'\b(\d{6})\b')


class JournalService:

    def __init__(self, repo=None):
        self._repo = repo or journal_repo

    def create_entry(self, title, content, trade_type="observation",
                     pnl=None, pnl_pct=None, tags=None, date_key=None):
        """创建日记条目,自动识别内容中的股票代码。"""
        if not date_key:
            date_key = time.strftime("%Y%m%d")

        # 自动识别股票代码
        linked = []
        for code in set(_CODE_PATTERN.findall(content + " " + title)):
            linked.append({"code": code, "name": ""})

        entry = {
            "date": date_key,
            "time": time.strftime("%H:%M:%S"),
            "title": title,
            "content": content,
            "trade_type": trade_type,
            "pnl": pnl,
            "pnl_pct": pnl_pct,
            "tags": tags or [],
            "linked_stocks": linked,
            "starred": False,
        }
        return self._repo.save(entry)

    def get_daily_summary(self, date_key):
        """获取某天摘要。"""
        entries = self._repo.load_day(date_key)
        pnl = self._repo.get_pnl_summary(date_key)
        return {
            "entries": entries,
            **pnl,
        }

    def search(self, keyword):
        return self._repo.search(keyword)
