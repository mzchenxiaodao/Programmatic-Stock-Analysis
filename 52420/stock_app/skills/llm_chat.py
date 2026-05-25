"""
通用 LLM 对话 Skill
封装通用的 LLM 对话接口
"""
from .base import BaseSkill, SkillContext, SkillResult
from .ai_caller import call_ai


class LLMChatSkill(BaseSkill):
    """通用 LLM 对话"""

    name = "llm_chat"
    description = "通用 LLM 对话接口"
    category = "chat"
    version = "1.0.0"

    default_timeout = 60
    default_priority = 5

    def execute(self, ctx: SkillContext) -> SkillResult:
        """执行 LLM 对话"""
        import time
        start = time.time()

        # 提取参数
        api_url = ctx.input_data.get("api_url", "")
        api_key = ctx.input_data.get("api_key", "")
        model = ctx.input_data.get("model", "")
        message = ctx.input_data.get("message", "")
        system_prompt = ctx.input_data.get("system_prompt", "")
        temperature = ctx.input_data.get("temperature", 0.7)
        max_tokens = ctx.input_data.get("max_tokens", 2000)

        if not all([api_url, api_key, message]):
            return SkillResult(
                success=False,
                error="缺少必要参数: api_url, api_key, message",
                skill_id=ctx.skill_id,
            )

        # 构建消息
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": message})

        # 调用 AI
        result_text, success, _ = call_ai(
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
                data={"result": result_text},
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
