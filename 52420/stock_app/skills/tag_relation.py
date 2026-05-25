"""
标签关联分析 Skill
封装标签对关联推理的 AI 调用
"""
from .base import BaseSkill, SkillContext, SkillResult
from .ai_caller import call_ai


class TagRelationSkill(BaseSkill):
    """标签对关联推理"""

    name = "tag_relation"
    description = "分析两个标签之间的关联关系"
    category = "tag"
    version = "1.0.0"

    default_timeout = 90
    default_priority = 5

    def execute(self, ctx: SkillContext) -> SkillResult:
        """执行标签关联分析"""
        import time
        start = time.time()

        # 提取参数
        tag_a = ctx.input_data.get("tag_a", "")
        tag_b = ctx.input_data.get("tag_b", "")
        co_count = ctx.input_data.get("co_count", 0)
        freq_a = ctx.input_data.get("freq_a", 0)
        freq_b = ctx.input_data.get("freq_b", 0)
        api_url = ctx.input_data.get("api_url", "")
        api_key = ctx.input_data.get("api_key", "")
        model = ctx.input_data.get("model", "")
        temperature = ctx.input_data.get("temperature", 0.3)

        if not all([tag_a, tag_b, api_url, api_key]):
            return SkillResult(
                success=False,
                error="缺少必要参数: tag_a, tag_b, api_url, api_key",
                skill_id=ctx.skill_id,
            )

        # 构建消息
        messages = self._build_messages(tag_a, tag_b, co_count, freq_a, freq_b)

        # 调用 AI
        result_text, success, _ = call_ai(
            api_url=api_url,
            api_key=api_key,
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=500,
            timeout=ctx.timeout,
        )

        latency_ms = int((time.time() - start) * 1000)

        if success:
            return SkillResult(
                success=True,
                data={
                    "result": result_text,
                    "tag_a": tag_a,
                    "tag_b": tag_b,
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

    def _build_messages(self, tag_a: str, tag_b: str,
                        co_count: int, freq_a: int, freq_b: int) -> list:
        """构建 AI 消息"""
        system_msg = {
            "role": "system",
            "content": "你是一个专业的股票板块分析师，擅长分析标签之间的关联关系。",
        }

        user_content = (
            "请分析以下两个标签之间的关联关系：\n"
            "标签A: {a} (出现 {fa} 次)\n"
            "标签B: {b} (出现 {fb} 次)\n"
            "共现次数: {co}\n\n"
            "请用一句话说明它们的关联程度和可能的逻辑关系。"
        ).format(a=tag_a, b=tag_b, fa=freq_a, fb=freq_b, co=co_count)

        user_msg = {
            "role": "user",
            "content": user_content,
        }

        return [system_msg, user_msg]
