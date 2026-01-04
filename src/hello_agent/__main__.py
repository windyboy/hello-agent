import ast
import logging
import os
import re
from typing import List, Optional, Tuple

from .attraction import get_attraction
from .client import OpenAICompatibleClient
from .weather import get_weather

# --- 1. 配置LLM客户端 ---
# 请根据您使用的服务，将这里替换成对应的凭证和地址
API_KEY = os.getenv("YOUR_API_KEY")
BASE_URL = os.getenv("BASE_URL")
MODEL_ID = os.getenv("MODEL_ID")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
# os.environ['TAVILY_API_KEY'] = "YOUR_TAVILY_API_KEY"
if not API_KEY or not BASE_URL or not MODEL_ID:
    raise ValueError(
        "请设置环境变量 YOUR_API_KEY, BASE_URL 和 MODEL_ID 以配置LLM客户端。"
    )

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)

if not TAVILY_API_KEY:
    logger.warning("未配置 TAVILY_API_KEY，get_attraction 工具可能无法使用。")


def log_section(
    title: str,
    content: Optional[str] = None,
    level: int = logging.INFO,
) -> None:
    border = "=" * 20
    logger.log(level, "%s %s %s", border, title, border)
    if content is not None:
        for line in content.splitlines() or [""]:
            logger.log(level, "    %s", line)


def summarize_prompt_history(history: List[str]) -> str:
    total_segments = len(history)
    total_chars = sum(len(item) for item in history)
    last_entry = history[-1] if history else ""
    preview = last_entry.replace("\n", " ")[:80]
    if len(last_entry) > 80:
        preview += "..."
    return (
        f"历史段落: {total_segments}，累计字符: {total_chars}，"
        f"最新条目: {preview or '无'}"
    )


def parse_action_call(
    action: str,
    *,
    quiet: bool = False,
) -> Tuple[Optional[str], List[str], dict[str, str]]:
    action = action.strip()
    if not action:
        return None, [], {}
    try:
        expression = ast.parse(action, mode="eval")
    except SyntaxError as exc:
        if not quiet:
            logger.error("解析错误: 无法解析 Action 表达式: %s", exc)
        return None, [], {}
    call = expression.body
    if not isinstance(call, ast.Call):
        if not quiet:
            logger.error("解析错误: Action 不是有效的函数调用。")
        return None, [], {}
    if not isinstance(call.func, ast.Name):
        if not quiet:
            logger.error(
                "解析错误: 暂不支持的 Action 函数类型: %s",
                ast.dump(call.func),
            )
        return None, [], {}
    tool_name = call.func.id

    def value_to_str(node: ast.AST) -> str:
        if isinstance(node, ast.Constant):
            return str(node.value)
        if hasattr(ast, "unparse"):
            try:
                return ast.unparse(node)
            except Exception:
                pass
        return repr(node)

    positional_args = [value_to_str(arg) for arg in call.args]
    keyword_args: dict[str, str] = {}
    for keyword in call.keywords:
        key = keyword.arg or f"kwarg_{len(keyword_args)}"
        keyword_args[key] = value_to_str(keyword.value)
    return tool_name, positional_args, keyword_args


def summarize_action(action: str) -> str:
    tool_name, positional_args, keyword_args = parse_action_call(
        action,
        quiet=True,
    )
    if not tool_name:
        preview = action.strip().replace("\n", " ")[:120] or "无"
        return f"无法解析行动，内容预览: {preview}"
    if tool_name == "finish":
        preview = keyword_args.get("answer") or (
            positional_args[0] if positional_args else ""
        )
        preview = preview.replace("\n", " ")
        if len(preview) > 120:
            preview = f"{preview[:120]}..."
        return f"即将执行 finish，内容预览: {preview}"
    segments: List[str] = []
    if positional_args:
        segments.append("位置参数: " + ", ".join(positional_args))
    if keyword_args:
        formatted_kwargs = ", ".join(
            f'{key}="{value}"' for key, value in keyword_args.items()
        )
        segments.append(f"关键字参数: {formatted_kwargs}")
    summary = "；".join(segments) if segments else "无"
    return f"计划调用: {tool_name}，参数: {summary}"


def summarize_observation_content(observation: str, limit: int = 160) -> str:
    single_line = " ".join(observation.split())
    if len(single_line) > limit:
        return f"{single_line[:limit]}..."
    return single_line


AGENT_SYSTEM_PROMPT = """
你是一个智能旅行助手。你的任务是分析用户的请求，并使用可用工具一步步地解决问题。

# 可用工具:
- `get_weather(city: str)`: 查询指定城市的实时天气。
- `get_attraction(city: str, weather: str)`: 根据城市和天气搜索推荐的旅游景点。

# 行动格式:
你的回答必须严格遵循以下格式。首先是你的思考过程，然后是你要执行的具体行动，每次回复只输出一对Thought-Action：
Thought: [这里是你的思考过程和下一步计划]
Action: [这里是你要调用的工具，格式为 function_name(arg_name="arg_value")]

# 任务完成:
当你收集到足够的信息，能够回答用户的最终问题时，你必须在`Action:`字段后使用 `finish(answer="...")` 来输出最终答案。

请开始吧！
"""

llm = OpenAICompatibleClient(model=MODEL_ID, api_key=API_KEY, base_url=BASE_URL)

# 将所有工具函数放入一个字典，方便后续调用
available_tools = {
    "get_weather": get_weather,
    "get_attraction": get_attraction,
}

MAX_ITERATIONS = 5

# --- 2. 初始化 ---
user_prompt = "你好，请帮我查询一下今天北京的天气，然后根据天气推荐一个合适的旅游景点。"
prompt_history = [f"用户请求: {user_prompt}"]

log_section("用户输入", user_prompt)
log_section("对话开始")

# --- 3. 运行主循环 ---
for i in range(MAX_ITERATIONS):  # 设置最大循环次数
    log_section(f"循环 {i + 1}")
    log_section(
        "循环背景",
        summarize_prompt_history(prompt_history),
        level=logging.DEBUG,
    )

    # 3.1. 构建Prompt
    full_prompt = "\n".join(prompt_history)
    log_section("拼接提示词", full_prompt, level=logging.DEBUG)

    # 3.2. 调用LLM进行思考
    llm_output = llm.generate(full_prompt, system_prompt=AGENT_SYSTEM_PROMPT)
    # 模型可能会输出多余的Thought-Action，需要截断
    match = re.search(
        r"(Thought:.*?Action:.*?)(?=\n\s*(?:Thought:|Action:|Observation:)|\Z)",
        llm_output,
        re.DOTALL,
    )
    if match:
        truncated = match.group(1).strip()
        if truncated != llm_output.strip():
            llm_output = truncated
            logger.debug("已截断多余的 Thought-Action 对")
    log_section("模型输出", llm_output)
    prompt_history.append(llm_output)

    # 3.3. 解析并执行行动
    action_match = re.search(r"Action: (.*)", llm_output, re.DOTALL)
    if not action_match:
        logger.error("解析错误: 模型输出中未找到 Action。")
        break
    action_str = action_match.group(1).strip()
    logger.debug("解析得到的 Action: %s", action_str)
    log_section("解析动机", summarize_action(action_str))

    tool_name, positional_args, kwargs = parse_action_call(action_str)
    if not tool_name:
        logger.error("解析错误: 未能解析行动。")
        break

    if tool_name == "finish":
        final_answer = kwargs.get("answer") or (
            positional_args[0] if positional_args else ""
        )
        log_section("最终答案", final_answer)
        logger.info("任务完成，最终答案: %s", final_answer)
        break

    logger.info(
        "准备执行工具 %s，位置参数: %s，关键字参数: %s",
        tool_name,
        positional_args or "无",
        kwargs or "无",
    )

    if tool_name in available_tools:
        logger.info("调用工具 %s", tool_name)
        try:
            observation = available_tools[tool_name](*positional_args, **kwargs)
            logger.debug("工具 %s 执行完毕", tool_name)
        except Exception as exc:
            logger.exception("工具 %s 执行过程中出现异常", tool_name)
            observation = f"工具 {tool_name} 执行失败: {exc}"
    else:
        logger.error("错误: 未定义的工具 '%s'", tool_name)
        observation = f"错误:未定义的工具 '{tool_name}'"

    # 3.4. 记录观察结果
    observation_str = f"Observation: {observation}"
    logger.info("%s", observation_str)
    formatted_observation = (
        observation if isinstance(observation, str) else str(observation)
    )
    observation_summary = summarize_observation_content(formatted_observation)
    log_section("循环完成", observation_summary)
    prompt_history.append(observation_str)

else:
    logger.info("达到最大循环次数 %s，流程结束。", MAX_ITERATIONS)
