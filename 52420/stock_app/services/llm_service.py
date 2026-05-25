"""
LLM 服务
封装 LLM 对话接口，供 UI 层调用
"""
from ..integrations.llm import send_message


class LLMService:
    """LLM 对话服务"""

    def send_message(self, url, api_key, model, message,
                     max_tokens=2000, temperature=0.7, timeout=60):
        """
        发送消息到 LLM

        Args:
            url: API 端点 URL
            api_key: API Key
            model: 模型名称
            message: 消息内容
            max_tokens: 最大 token 数
            temperature: 温度
            timeout: 超时秒数

        Returns:
            (reply, ok, error)
        """
        return send_message(
            url=url,
            api_key=api_key,
            model=model,
            message=message,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout=timeout,
        )

    def test_connection(self, url, api_key, model):
        """
        测试 LLM 连接

        Args:
            url: API 端点 URL
            api_key: API Key
            model: 模型名称

        Returns:
            (reply, ok, error)
        """
        return self.send_message(
            url=url,
            api_key=api_key,
            model=model,
            message="你好，请用一句话告诉我你是什么模型。",
            max_tokens=100,
            temperature=0.1,
            timeout=30,
        )


# 全局实例
llm_service = LLMService()
