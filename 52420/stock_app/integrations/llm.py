"""
integrations.llm — 通用 LLM 对话接口

提供轻量级的模型测试/对话能力，供 UI 层 (api_tab) 调用。
遵循 OpenAI 兼容协议，覆盖千帆/火山/DeepSeek/智谱/Kimi/阿里/MiniMax/硅基流动/MiMo 等。
"""
import json

import requests


def send_message(api_url, api_key, model, user_msg,
                 max_tokens=1024, temperature=0.7, timeout=60):
    """
    发送单条消息到 LLM API。

    参数:
        api_url:     API 端点 (如 https://api.deepseek.com/chat/completions)
        api_key:     Bearer Token
        model:       模型 ID (如 deepseek-v4-flash)
        user_msg:    用户消息文本
        max_tokens:  最大输出 token
        temperature: 温度
        timeout:     超时秒数

    返回:
        (reply_text, success, error_msg)
        - 成功: ("AI的回复内容", True, "")
        - 失败: ("", False, "错误描述")
    """
    headers = {
        "Authorization": "Bearer " + api_key,
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": user_msg}],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,
    }

    try:
        resp = requests.post(api_url, headers=headers,
                             data=json.dumps(payload), timeout=timeout)
        if resp.status_code != 200:
            return "", False, f"HTTP {resp.status_code}: {resp.text[:200]}"

        data = resp.json()
        if "error" in data:
            err = data["error"]
            msg = err.get("message", str(err)) if isinstance(err, dict) else str(err)
            return "", False, msg

        if "choices" in data and data["choices"]:
            content = data["choices"][0].get("message", {}).get("content", "")
            if content:
                return content.strip(), True, ""

        return "", False, f"无法解析响应: {json.dumps(data, ensure_ascii=False)[:200]}"

    except requests.exceptions.Timeout:
        return "", False, f"请求超时 ({timeout}s)"
    except requests.exceptions.ConnectionError:
        return "", False, "连接失败，请检查网络或 API 地址"
    except Exception as e:
        return "", False, str(e)
