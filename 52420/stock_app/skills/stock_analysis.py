"""
股票分析 Skill
封装单股/批量分析的 AI 调用
"""
from .base import BaseSkill, SkillContext, SkillResult
from .ai_caller import call_ai


class StockAnalysisSkill(BaseSkill):
    """股票涨停原因分析"""

    name = "stock_analysis"
    description = "分析股票涨停原因、板块识别、情绪分析"
    category = "analysis"
    version = "1.0.0"

    default_timeout = 120
    default_priority = 3

    def execute(self, ctx: SkillContext) -> SkillResult:
        """执行股票分析"""
        import time
        start = time.time()

        # 提取参数
        stock_name = ctx.input_data.get("stock_name", "")
        stock_code = ctx.input_data.get("stock_code", "")
        api_url = ctx.input_data.get("api_url", "")
        api_key = ctx.input_data.get("api_key", "")
        model = ctx.input_data.get("model", "")
        prompt = ctx.input_data.get("prompt", "")
        category = ctx.input_data.get("category", "")
        temperature = ctx.input_data.get("temperature", 0.7)
        max_tokens = ctx.input_data.get("max_tokens", 2000)

        if not all([stock_name, stock_code, api_url, api_key]):
            return SkillResult(
                success=False,
                error="缺少必要参数: stock_name, stock_code, api_url, api_key",
                skill_id=ctx.skill_id,
            )

        # 构建消息
        messages = self._build_messages(stock_name, stock_code, prompt, category)

        # 调用 AI
        result_text, success, sources = call_ai(
            api_url=api_url,
            api_key=api_key,
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=ctx.timeout,
        )

        latency_ms = int((time.time() - start) * 1000)

        if success:
            return SkillResult(
                success=True,
                data={
                    "result": result_text,
                    "sources": sources,
                    "stock_name": stock_name,
                    "stock_code": stock_code,
                },
                latency_ms=latency_ms,
                skill_id=ctx.skill_id,
            )
        else:
            return SkillResult(
                success=False,
                error=result_text,
                latency_ms=latency_ms,
                skill_id=ctx.skill_id,
            )

    def _build_messages(self, stock_name: str, stock_code: str,
                        prompt: str, category: str) -> list:
        """构建 AI 消息"""
        system_msg = {
            "role": "system",
            "content": "你是一个专业的股票分析师，擅长分析涨停原因和板块概念。",
        }

        user_content = prompt or "请分析股票 {name}({code}) 的涨停原因。".format(
            name=stock_name, code=stock_code
        )

        if category:
            user_content += "\n涨停类别: {}".format(category)

        user_msg = {
            "role": "user",
            "content": user_content,
        }

        return [system_msg, user_msg]
