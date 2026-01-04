# Hello Agent

A ReAct (Reasoning and Acting) agent implementation in Python that demonstrates autonomous LLM-based problem solving with tool use.

## Overview

This project implements an intelligent travel assistant agent that can:
- Query real-time weather information for any city
- Search and recommend tourist attractions based on weather conditions
- Reason through multi-step tasks using the ReAct pattern

The agent uses a Thought-Action-Observation loop to iteratively break down problems, execute tools, and synthesize information to answer user queries.

## Features

- **ReAct Agent Pattern**: Implements the Reasoning and Acting framework for autonomous task completion
- **Weather Integration**: Real-time weather data via wttr.in API
- **Attraction Search**: AI-powered travel recommendations using Tavily Search API
- **OpenAI-Compatible**: Works with any OpenAI-compatible LLM API (OpenAI, Azure, local models)
- **Comprehensive Logging**: Detailed logging for debugging and understanding agent behavior

## Requirements

- Python 3.12+
- OpenAI-compatible LLM API access
- Tavily API key (for attraction search)

## Installation

### Using uv (recommended)

```bash
# Install dependencies
uv sync
```

### Using pip

```bash
# Install in editable mode
pip install -e .
```

## Configuration

Set the following environment variables before running the agent:

```bash
# Required: LLM API configuration
export YOUR_API_KEY="your-api-key-here"
export BASE_URL="https://api.openai.com/v1"  # Or your API endpoint
export MODEL_ID="gpt-4"  # Or your model name

# Required: Tavily Search API
export TAVILY_API_KEY="your-tavily-api-key"
```

**Note**: The agent will raise an error if `YOUR_API_KEY`, `BASE_URL`, or `MODEL_ID` are not set. If `TAVILY_API_KEY` is missing, a warning will be logged but the agent will still run (though attraction search will fail).

## Usage

Run the agent:

```bash
python -m hello_agent
```

The agent will execute a predefined task (querying Beijing weather and recommending attractions). To modify the task, edit the `user_prompt` variable in `src/hello_agent/__main__.py`.

## How It Works

The agent implements the **ReAct (Reasoning and Acting)** pattern:

1. **Thought**: The LLM reasons about what to do next
2. **Action**: The LLM decides which tool to call with what parameters
3. **Observation**: The tool executes and returns results
4. **Repeat**: Steps 1-3 continue until the agent calls `finish(answer="...")`

The agent has access to two tools:
- `get_weather(city)` - Queries real-time weather via wttr.in
- `get_attraction(city, weather)` - Searches attractions via Tavily API

The loop runs for a maximum of 5 iterations (configurable via `MAX_ITERATIONS`).

## Project Structure

```
src/hello_agent/
├── __init__.py          # Package exports
├── __main__.py          # Main agent loop (ReAct implementation)
├── client.py            # OpenAICompatibleClient wrapper
├── weather.py           # Weather tool (wttr.in API)
└── attraction.py        # Attraction search tool (Tavily API)
```

## Example Output

When you run the agent, you'll see logs showing the Thought-Action-Observation loop:

```
==================== 用户输入 ====================
    你好，请帮我查询一下今天北京的天气，然后根据天气推荐一个合适的旅游景点。
==================== 循环 1 ====================
==================== 模型输出 ====================
    Thought: 用户想要查询北京的天气，然后根据天气推荐景点。我需要先调用get_weather工具。
    Action: get_weather(city="北京")
==================== 循环完成 ====================
    北京当前天气:Sunny，气温5摄氏度
...
==================== 最终答案 ====================
    根据今天北京的天气情况（晴天，5摄氏度），推荐您去...
```

## Development

For more detailed development guidance, see [CLAUDE.md](CLAUDE.md) and [AGENTS.md](AGENTS.md).
