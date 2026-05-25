"""
AIService — AI 分析统一入口

封装 call_qianfan，提供统一的 AI 分析接口。
batch_tab / single_tab / user_sector 共用此服务。
"""
from ..integrations.qianfan.client import call_qianfan
from ..core.data_logger import data_logger


class AIService:
    """AI 分析服务。"""

    def analyze_stock(self, stock_name, stock_code, api_key, cfg,
                      on_log=None, category=None):
        """
        单股 AI 分析。

        Args:
            stock_name: 股票名称
            stock_code: 股票代码
            api_key: API 密钥
            cfg: 配置字典
            on_log: 日志回调 (可选)
            category: 涨停类别 (可选，上下文增强)

        Returns:
            (result_text, success_bool, sources_list)
        """
        try:
            result, ok, sources = call_qianfan(
                stock_name, stock_code, api_key, cfg,
                on_log=on_log, category=category)
            return result, ok, sources
        except Exception as e:
            data_logger.error("ai", f"AI 分析异常: {stock_name}({stock_code}) -> {e}")
            return f"分析异常: {e}", False, []
