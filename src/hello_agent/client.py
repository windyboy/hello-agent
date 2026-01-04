import json
import logging
from typing import List

from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

logger = logging.getLogger(__name__)

MAX_PREVIEW_LEN = 500


def _format_multiline(label: str, content: str) -> str:
    text = (content or "").strip()
    if len(text) > MAX_PREVIEW_LEN:
        text = f"{text[:MAX_PREVIEW_LEN]}..."
    indented = "\n".join(f"    {line}" for line in (text.splitlines() or [""]))
    return f"{label}:\n{indented}"


class OpenAICompatibleClient:
    """
    一个用于调用任何兼容OpenAI接口的LLM服务的客户端。
    """

    def __init__(self, model: str, api_key: str, base_url: str):
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def generate(self, prompt: str, system_prompt: str) -> str:
        """调用LLM API来生成回应。"""
        logger.info("正在调用大语言模型...")
        logger.debug("目标模型: %s", self.model)
        logger.debug(_format_multiline("系统提示", system_prompt))
        logger.debug(_format_multiline("用户提示", prompt))
        try:
            messages: List[ChatCompletionMessageParam] = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ]
            logger.debug(
                "LLM请求消息体:\n%s",
                json.dumps(messages, ensure_ascii=False, indent=2),
            )
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=False,
            )
            logger.debug(
                "LLM响应元数据: id=%s, created=%s, usage=%s",
                getattr(response, "id", "unknown"),
                getattr(response, "created", "unknown"),
                getattr(response, "usage", None),
            )
            answer = response.choices[0].message.content if response.choices else None
            if not answer:
                raise ValueError("未从大语言模型获得有效响应内容。")
            logger.info("大语言模型响应成功。")
            logger.debug(_format_multiline("LLM响应内容", answer))
            return answer.strip()
        except Exception:
            logger.exception(
                "调用LLM API时发生错误，模型: %s，系统提示: %s，用户提示: %s",
                self.model,
                system_prompt[:200],
                prompt[:200],
            )
            return "错误: 调用语言模型服务时出错。"
