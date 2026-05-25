"""
统一 AI 调用器
消除 headers 构建、千帆判断、payload 组装、响应解析的重复代码
"""
import json
import requests
from typing import Tuple, List, Optional


def _is_qianfan_endpoint(url: str) -> bool:
    """判断是否是千帆端点"""
    return "qianfan" in url.lower() or "baidu" in url.lower()


def _build_headers(api_key: str) -> dict:
    """构建请求头"""
    return {
        "Content-Type": "application/json",
        "Authorization": "Bearer {}".format(api_key),
    }


def call_ai(
    api_url: str,
    api_key: str,
    messages: List[dict],
    model: str = "",
    temperature: float = 0.7,
    max_tokens: int = 2000,
    timeout: int = 60,
    tools: Optional[List[dict]] = None,
    extra_params: Optional[dict] = None,
) -> Tuple[str, bool, List[str]]:
    """
    统一 AI 调用接口

    Args:
        api_url: API 端点 URL
        api_key: API Key
        messages: 消息列表
        model: 模型名称
        temperature: 温度
        max_tokens: 最大 token 数
        timeout: 超时秒数
        tools: 工具定义（可选）
        extra_params: 额外参数（可选）

    Returns:
        (result_text, success, sources)
    """
    headers = _build_headers(api_key)

    payload = {
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if model:
        payload["model"] = model
    if tools:
        payload["tools"] = tools
    if extra_params:
        payload.update(extra_params)

    # 千帆特殊处理
    if _is_qianfan_endpoint(api_url):
        payload["enable_search"] = True

    try:
        resp = requests.post(
            api_url,
            headers=headers,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            timeout=timeout,
        )
        resp.raise_for_status()
        data = resp.json()

        # 解析响应
        sources = []
        if "choices" in data and data["choices"]:
            choice = data["choices"][0]
            message = choice.get("message", {})
            content = message.get("content", "")

            # 提取引用来源
            if "tool_calls" in message:
                for tc in message.get("tool_calls", []):
                    if tc.get("type") == "function":
                        try:
                            args = json.loads(tc["function"].get("arguments", "{}"))
                            if "sources" in args:
                                sources.extend(args["sources"])
                        except (json.JSONDecodeError, KeyError, TypeError):
                            pass

            return content, True, sources
        elif "result" in data:
            # 千帆格式
            return data["result"], True, sources
        else:
            return str(data), False, sources

    except requests.exceptions.Timeout:
        return "请求超时", False, []
    except requests.exceptions.RequestException as e:
        return "请求失败: {}".format(str(e)), False, []
    except Exception as e:
        return "未知错误: {}".format(str(e)), False, []
