"""
标签聚类分析 Skill
封装批量标签聚类的 AI 调用
"""
from .base import BaseSkill, SkillContext, SkillResult
from .ai_caller import call_ai


class TagClusteringSkill(BaseSkill):
    """批量标签聚类分析"""

    name = "tag_clustering"
    description = "对多个标签进行聚类分析"
    category = "tag"
    version = "1.0.0"

    default_timeout = 180
    default_priority = 5

    def execute(self, ctx: SkillContext) -> SkillResult:
        """执行标签聚类分析"""
        import time
        start = time.time()

        # 提取参数
        tag_freq = ctx.input_data.get("tag_freq", {})  # {tag: freq}
        cooccur = ctx.input_data.get("cooccur", {})    # {(tag_a, tag_b): count}
        api_url = ctx.input_data.get("api_url", "")
        api_key = ctx.input_data.get("api_key", "")
        model = ctx.input_data.get("model", "")
        custom_prompt = ctx.input_data.get("custom_prompt", "")
        temperature = ctx.input_data.get("temperature", 0.3)

        if not all([api_url, api_key]):
            return SkillResult(
                success=False,
                error="缺少必要参数: api_url, api_key",
                skill_id=ctx.skill_id,
            )

        # 构建消息
        messages = self._build_messages(tag_freq, cooccur, custom_prompt)

        # 调用 AI
        result_text, success, _ = call_ai(
            api_url=api_url,
            api_key=api_key,
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=3000,
            timeout=ctx.timeout,
        )

        latency_ms = int((time.time() - start) * 1000)

        if success:
            return SkillResult(
                success=True,
                data={
                    "result": result_text,
                    "tag_count": len(tag_freq),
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

    def _build_messages(self, tag_freq: dict, cooccur: dict,
                        custom_prompt: str) -> list:
        """构建 AI 消息"""
        system_msg = {
            "role": "system",
            "content": "你是一个专业的股票板块分析师，擅长对标签进行聚类分析。",
        }

        # 构建标签频率描述
        freq_lines = []
        for tag, freq in sorted(tag_freq.items(), key=lambda x: -x[1])[:50]:
            freq_lines.append("{}: {}次".format(tag, freq))
        freq_text = "\n".join(freq_lines)

        # 构建共现描述
        co_lines = []
        for (a, b), count in sorted(cooccur.items(), key=lambda x: -x[1])[:100]:
            co_lines.append("{} & {}: {}次".format(a, b, count))
        co_text = "\n".join(co_lines)

        if custom_prompt:
            user_content = custom_prompt.replace("{tag_freq}", freq_text).replace("{cooccur}", co_text)
        else:
            user_content = (
                "请对以下标签进行聚类分析：\n\n"
                "## 标签频率\n{freq}\n\n"
                "## 共现关系\n{co}\n\n"
                "请将这些标签分为几个主题类别，并说明每个类别的含义。"
            ).format(freq=freq_text, co=co_text)

        user_msg = {
            "role": "user",
            "content": user_content,
        }

        return [system_msg, user_msg]
