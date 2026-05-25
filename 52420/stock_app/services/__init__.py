"""
services/ — 业务逻辑层 (v9.9.8 Phase 2)

按文档 八·服务层规范:
    > Service 负责: 业务规则 / 数据整合 / 副作用编排 / 外部接口协调
    > Service 内不允许写 UI / import tkinter

本包目前包含:
    history_service.py
        BatchRequeryService    — 批量重查行情 (从 history_tab._do_batch_requery 抽出)
        DailyQuotesExporter    — 当日历史 + 行情导出 Excel
        ContentEditService     — 从详情面板文本回写历史 (从 detail_view._do_save_content_to_history 抽出)
        StarredExportService   — 星标导出包装

    batch_service.py
        read_stock_data        — 读取 Excel 股票数据
        BatchTask              — 批量分析任务

    import_service.py
        read_excel_tags        — 从 Excel 读取标签映射
        load_history_records   — 加载历史记录
        backup_history_file    — 备份历史文件
        apply_tags_to_records  — 应用标签到记录
        save_history_records   — 保存历史记录

业务逻辑跟 UI 完全解耦 — 进度反馈通过 callback,UI 弹框由调用方负责。
"""
from .history_service import (
    BatchRequeryService,
    DailyQuotesExporter,
    ContentEditService,
    StarredExportService,
    build_history_index,
)
from .sector_service import (
    SectorAnalysisService,
    SectorRefreshService,
    SectorStocksSupplyService,
)
from .batch_service import read_stock_data, BatchTask
from .import_service import (
    read_excel_tags,
    load_history_records,
    backup_history_file,
    apply_tags_to_records,
    save_history_records,
)
from .llm_service import LLMService, llm_service
from .market_overview_service import MarketOverviewService
from .dragon_tiger_service import DragonTigerService
from .money_flow_service import MoneyFlowService
from .consecutive_limit_service import ConsecutiveLimitService
from .journal_service import JournalService
from .heatmap_service import HeatmapService
from .ai_service import AIService
from .hexin_service import HexinService

__all__ = [
    "BatchRequeryService",
    "DailyQuotesExporter",
    "ContentEditService",
    "StarredExportService",
    "SectorAnalysisService",
    "SectorRefreshService",
    "SectorStocksSupplyService",
    "read_stock_data",
    "BatchTask",
    "read_excel_tags",
    "load_history_records",
    "backup_history_file",
    "apply_tags_to_records",
    "save_history_records",
    "LLMService",
    "llm_service",
    "MarketOverviewService",
    "DragonTigerService",
    "MoneyFlowService",
    "ConsecutiveLimitService",
    "JournalService",
    "HeatmapService",
    "AIService",
    "HexinService",
    "build_history_index",
]
