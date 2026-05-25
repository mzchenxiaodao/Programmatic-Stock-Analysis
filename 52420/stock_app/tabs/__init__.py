from .base import BaseTab
from .batch_tab import BatchTab
from .single_tab import SingleTab
# RadarTab 类保留（其逻辑已合并到 SectorTab，但保留 import 以兼容旧引用）
from .radar_tab import RadarTab
from .sector_tab import SectorTab
from .my_sectors_tab import MySectorsTab
from .replay_tab import ReplayTab
from .history_tab import HistoryTab
from .api_tab import ApiTab
from .prompt_tab import PromptTab
from .settings_tab import SettingsTab
# ── v11.0 新增 Tab ──
from .market_overview_tab import MarketOverviewTab
from .dragon_tiger_tab import DragonTigerTab
from .money_flow_tab import MoneyFlowTab
from .heatmap_tab import HeatmapTab
from .consecutive_tab import ConsecutiveTab
from .journal_tab import JournalTab


# ═══════════════════════════════════════
# Tab 注册系统
# ═══════════════════════════════════════
# 内置 Tab（顺序即显示顺序）
_BUILTIN_TABS = [
    ("  🌐  市场总览  ", MarketOverviewTab),
    ("  📊  批量分析  ", BatchTab),
    ("  🔍  单股搜索  ", SingleTab),
    ("  🗂️  我的板块  ", MySectorsTab),
    ("  🎯  复盘中心  ", ReplayTab),
    ("  🏭  板块分析  ", SectorTab),
    ("  📋  龙虎榜   ", DragonTigerTab),
    ("  💰  资金流向  ", MoneyFlowTab),
    ("  🔥  热力图   ", HeatmapTab),
    ("  ⛓️  连板追踪  ", ConsecutiveTab),
    ("  📝  复盘日记  ", JournalTab),
    ("  📜  历史记录  ", HistoryTab),
    ("  🔑  API管理   ", ApiTab),
    ("  📝  提示词     ", PromptTab),
    ("  ⚙️  设置       ", SettingsTab),
]

# 自定义 Tab（插件注册）
_custom_tabs: list = []


def register_tab(title: str, tab_class, position: int = -1):
    """
    注册自定义 Tab（插件系统入口）。

    Args:
        title: Tab 显示标题（如 "  🤖  自动交易  "）
        tab_class: Tab 类（必须继承 BaseTab）
        position: 插入位置，-1 表示追加到末尾

    用法:
        from stock_app.tabs import register_tab
        from my_plugin.trading_tab import TradingTab
        register_tab("  🤖  自动交易  ", TradingTab)
    """
    if not issubclass(tab_class, BaseTab):
        raise TypeError(f"{tab_class} 必须继承 BaseTab")
    if position < 0:
        _custom_tabs.append((title, tab_class))
    else:
        _custom_tabs.insert(position, (title, tab_class))


def unregister_tab(tab_class):
    """注销自定义 Tab。"""
    global _custom_tabs
    _custom_tabs = [(t, c) for t, c in _custom_tabs if c is not tab_class]


def get_all_tabs():
    """获取所有 Tab（内置 + 自定义）。"""
    return _BUILTIN_TABS + _custom_tabs


# 向后兼容
ALL_TABS = get_all_tabs()
