import os
import re

from .attraction import get_attraction
from .client import OpenAICompatibleClient
from .weather import get_weather

# --- 1. 配置 ---
API_KEY = os.environ.get("API_KEY")
BASE_URL = os.environ.get("BASE_URL")
MODEL_ID = os.environ.get("MODEL_ID")

if not API_KEY or not BASE_URL or not MODEL_ID:
    raise ValueError("请设置环境变量: API_KEY, BASE_URL, MODEL_ID")

if not os.environ.get("TAVILY_API_KEY"):
    print("⚠️  未配置 TAVILY_API_KEY，景点推荐功能将无法使用\n")


def print_step(step_num: int, title: str, content: str = ""):
    """打印格式化的步骤信息"""
    print(f"\n{'=' * 60}")
    print(f"📍 步骤 {step_num}: {title}")
    print("=" * 60)
    if content:
        print(content)


def parse_action(action_str: str) -> tuple[str | None, dict[str, str]]:
    """简单解析 Action 字符串，提取函数名和参数"""
    cleaned = action_str.strip()

    # 去除常见的 Markdown 强调或行内代码包裹
    cleaned = re.sub(r"^(?:\*\*|__)+", "", cleaned)
    cleaned = re.sub(r"(?:\*\*|__)+$", "", cleaned)
    cleaned = cleaned.strip("`*_ ")
    if cleaned.startswith("[") and cleaned.endswith("]"):
        cleaned = cleaned[1:-1].strip()

    if cleaned.startswith("```") and cleaned.endswith("```"):
        cleaned = cleaned[3:-3].strip()
    elif cleaned.startswith("``") and cleaned.endswith("``"):
        cleaned = cleaned[2:-2].strip()
    elif cleaned.startswith("`") and cleaned.endswith("`"):
        cleaned = cleaned[1:-1].strip()

    if cleaned.endswith(")") and ")" in cleaned:
        cleaned = cleaned[: cleaned.rfind(")") + 1]

    call_match = re.search(r"\w+\(.*?\)", cleaned)
    if call_match:
        cleaned = call_match.group(0)

    # 匹配 function_name(arg="value") 或 function_name(arg='value')
    match = re.match(r"(\w+)\((.*)\)\s*$", cleaned)
    if not match:
        return None, {}

    func_name = match.group(1)
    args_str = match.group(2)

    # 解析参数
    kwargs = {}
    if args_str:
        # 匹配 key="value" 或 key='value'
        for arg_match in re.finditer(r'(\w+)\s*=\s*(["\'])(.*?)\2', args_str):
            kwargs[arg_match.group(1)] = arg_match.group(3)

    return func_name, kwargs


def extract_action_payload(response: str) -> tuple[str | None, bool]:
    """提取 Action 后的调用内容，兼容换行与代码块"""
    action_match = re.search(
        r"^\s*\*{0,2}Action\*{0,2}\s*:\s*(.*)$", response, re.MULTILINE
    )
    if not action_match:
        return None, False

    first_line = action_match.group(1).strip()
    if first_line:
        marker_match = re.search(r"\b(?:Thought|Action|Observation|Final):", first_line)
        if marker_match:
            first_line = first_line[: marker_match.start()].strip()
        return first_line, True

    lines = response[action_match.end() :].splitlines()
    collected: list[str] = []
    line_iter = iter(lines)
    for line in line_iter:
        stripped = line.strip()
        if not stripped:
            if collected:
                break
            continue
        if re.match(r"^(Thought|Observation|Final):", stripped):
            break
        marker_match = re.search(r"\b(?:Thought|Action|Observation|Final):", stripped)
        if marker_match:
            stripped = stripped[: marker_match.start()].strip()
            if stripped:
                collected.append(stripped)
            break
        collected.append(stripped)
        if stripped.startswith("```"):
            for fence_line in line_iter:
                collected.append(fence_line.strip())
                if fence_line.strip().startswith("```"):
                    break
            break
        if stripped.endswith(")"):
            break

    payload = "\n".join(collected).strip() if collected else None
    return payload, True


def parse_action_from_response(
    response: str,
) -> tuple[str | None, dict[str, str], bool]:
    """从模型输出中解析 Action 或 fallback 的 finish 调用"""
    action_payload, has_action = extract_action_payload(response)
    if action_payload:
        func_name, kwargs = parse_action(action_payload)
        return func_name, kwargs, True

    finish_match = re.search(r"\bfinish\s*\((.*)\)", response, re.DOTALL)
    if finish_match:
        func_name, kwargs = parse_action(f"finish({finish_match.group(1).strip()})")
        return func_name, kwargs, False

    if has_action:
        return None, {}, True
    return None, {}, False


def extract_final_answer(response: str) -> str:
    """在缺少 Action 时，从输出中提取可读答案"""
    cleaned = response.strip()
    cleaned = re.sub(r"^\s*Thought:\s*", "", cleaned)
    cleaned = cleaned.strip()
    return cleaned


# --- 2. 系统提示词 ---
SYSTEM_PROMPT = """你是一个智能旅行助手。你的任务是使用可用工具一步步解决问题。

可用工具:
- get_weather(city="城市名"): 查询城市的实时天气
- get_attraction(city="城市名", weather="天气描述"): 根据城市和天气推荐旅游景点

回答格式（每次只输出一对）:
Thought: [你的思考过程]
Action: [工具调用，如 get_weather(city="北京")]

完成任务时使用: finish(answer="最终答案")
"""

# --- 3. 初始化 ---
llm = OpenAICompatibleClient(model=MODEL_ID, api_key=API_KEY, base_url=BASE_URL)

tools = {
    "get_weather": get_weather,
    "get_attraction": get_attraction,
}

MAX_ITERATIONS = 5
user_query = "请帮我查询今天北京的天气，然后根据天气推荐一个合适的旅游景点。"
history = [f"用户请求: {user_query}"]

print_step(0, "用户输入", user_query)

# --- 4. 主循环 (ReAct) ---
for iteration in range(1, MAX_ITERATIONS + 1):
    print_step(iteration, f"ReAct 循环 {iteration}/{MAX_ITERATIONS}")

    # 4.1 调用 LLM
    prompt = "\n".join(history)
    print("🤖 正在调用大模型...")
    response = llm.generate(prompt, system_prompt=SYSTEM_PROMPT)

    # 保留模型原始输出，避免截断 Thought-Action，方便完整解析

    print(f"\n💭 模型输出:\n{response}\n")
    history.append(response)
    if response.strip().startswith("错误:"):
        print_step(iteration + 1, "任务失败", response.strip())
        break

    # 4.2 解析 Action
    func_name, kwargs, has_action = parse_action_from_response(response)

    if not func_name:
        if has_action:
            print("❌ 错误: 无法解析 Action")
            break
        final_answer = extract_final_answer(response)
        print_step(iteration + 1, "任务完成", f"✅ 最终答案:\n{final_answer}")
        break

    # 4.3 执行 Action
    if func_name == "finish":
        answer = kwargs.get("answer", "")
        print_step(iteration + 1, "任务完成", f"✅ 最终答案:\n{answer}")
        break

    print(
        f"🔧 执行工具: {func_name}({', '.join(f'{k}={v}' for k, v in kwargs.items())})"
    )

    if func_name in tools:
        try:
            result = tools[func_name](**kwargs)
            observation = f"Observation: {result}"
            print(f"\n📊 观察结果:\n{result}\n")
        except Exception as e:
            observation = f"Observation: 工具执行失败 - {e}"
            print(f"\n❌ 工具执行失败: {e}\n")
            break
    else:
        observation = f"Observation: 错误 - 未知工具 '{func_name}'"
        print(f"\n❌ 未知工具: {func_name}\n")

    history.append(observation)

else:
    print(f"\n⚠️  达到最大循环次数 {MAX_ITERATIONS}，流程结束")
