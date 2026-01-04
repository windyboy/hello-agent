from openai import OpenAI


class OpenAICompatibleClient:
    """OpenAI兼容接口的LLM客户端"""

    def __init__(self, model: str, api_key: str, base_url: str):
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def generate(self, prompt: str, system_prompt: str) -> str:
        """调用LLM生成回应"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                stream=False,
            )

            answer = response.choices[0].message.content if response.choices else None
            if not answer:
                raise ValueError("未获得有效响应")

            # 打印token使用情况（如果可用）
            if hasattr(response, 'usage') and response.usage:
                print(f"   Token使用: {response.usage.total_tokens} "
                      f"(输入: {response.usage.prompt_tokens}, "
                      f"输出: {response.usage.completion_tokens})")

            return answer.strip()

        except Exception as e:
            print(f"❌ LLM调用失败: {e}")
            return f"错误: 调用语言模型服务时出错 - {e}"
