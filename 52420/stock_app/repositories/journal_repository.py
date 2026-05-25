"""
JournalRepository — 复盘日记数据访问

包装 core/journal。
"""
from ..core import journal as journal_core


class JournalRepository:

    def save(self, entry):
        return journal_core.save_entry(entry)

    def load_day(self, date_key):
        return journal_core.load_day(date_key)

    def list_dates(self):
        return journal_core.list_dates()

    def update(self, date_key, entry_id, **kwargs):
        return journal_core.update_entry(date_key, entry_id, **kwargs)

    def delete(self, date_key, entry_id):
        return journal_core.delete_entry(date_key, entry_id)

    def search(self, keyword, limit=100):
        return journal_core.search_entries(keyword, limit)

    def get_pnl_summary(self, date_key=None):
        return journal_core.get_pnl_summary(date_key)

    def get_tag_distribution(self, days=30):
        return journal_core.get_tag_distribution(days)


journal_repo = JournalRepository()
