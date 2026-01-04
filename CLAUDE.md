# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a ReAct (Reasoning and Acting) agent implementation in Python that demonstrates autonomous LLM-based problem solving. The agent uses a Thought-Action-Observation loop to iteratively reason about tasks and execute tools. It can query weather information and provide travel attraction recommendations based on weather conditions.

## Development Commands

### Dependency Management
- `uv sync` - Install/sync dependencies from pyproject.toml and uv.lock
- `python -m pip install -e .` - Install project in editable mode (alternative to uv)

### Running the Application
- `python -m hello_agent` - Run the main agent loop (after installing with `uv sync`)
- `python -m src.hello_agent` - Alternative way to run the agent
- `python -m hello_agent.weather` - Test weather API functionality directly
- `python -m hello_agent.attraction` - Test attraction search functionality directly

## Architecture

### Module Structure

The project is organized as a Python package in `src/hello_agent/`:

- **src/hello_agent/__main__.py** - Main agent loop implementing ReAct pattern
- **src/hello_agent/client.py** - OpenAICompatibleClient wrapper for LLM API calls
- **src/hello_agent/weather.py** - Weather API integration using wttr.in
- **src/hello_agent/attraction.py** - Travel attraction search using Tavily Search API
- **src/hello_agent/__init__.py** - Package exports for get_weather and get_attraction

### Tool Functions

The agent implements two main tool functions that can be called by an LLM:

1. **get_weather(city: str)** - Queries wttr.in API for current weather
   - Returns formatted weather description and temperature in Celsius
   - Handles network errors and invalid city names gracefully

2. **get_attraction(city: str, weather: str)** - Searches for attractions using Tavily
   - Takes city name and weather condition as context
   - Returns AI-generated recommendations based on search results
   - Requires TAVILY_API_KEY environment variable

### ReAct Agent Loop

The main agent loop in `__main__.py` implements the ReAct pattern:

1. **System Prompt** - Defines agent role as a travel assistant with available tools
2. **Thought-Action Format** - Agent must output structured responses:
   - `Thought:` - Reasoning about next step
   - `Action:` - Tool call in format `function_name(arg_name="arg_value")`
3. **Observation** - Tool execution results are added to conversation history
4. **Iteration** - Loop continues for up to MAX_ITERATIONS (5) until agent calls `finish(answer="...")`
5. **Parsing** - Regex-based extraction of Thought-Action pairs and tool calls from LLM output

The agent maintains `prompt_history` to build context across iterations and uses `available_tools` dict to map function names to implementations.

### OpenAICompatibleClient

The `client.py` module provides a wrapper around the OpenAI SDK:
- Accepts any OpenAI-compatible API endpoint (OpenAI, Azure, local models, etc.)
- Implements `generate(prompt, system_prompt)` method for chat completions
- Includes comprehensive logging at DEBUG level for request/response inspection
- Returns stripped string responses or error messages on failure

### API Integration Pattern

Both tool functions follow a consistent pattern:
- Accept string parameters suitable for LLM function calling
- Make external API calls with proper error handling
- Return natural language strings that can be presented to users
- Handle errors gracefully with descriptive error messages

## Configuration

### Required Environment Variables
- `YOUR_API_KEY` - API key for OpenAI-compatible LLM provider
- `BASE_URL` - Base URL for LLM API endpoint (e.g., https://api.openai.com/v1)
- `MODEL_ID` - Model identifier (e.g., gpt-4, gpt-3.5-turbo)
- `TAVILY_API_KEY` - API key for Tavily Search (required for attraction search)

The agent will raise a ValueError if the first three variables are not set. If TAVILY_API_KEY is missing, a warning is logged but the agent will still run (though get_attraction will fail).

## Code Style

- Follow PEP 8 with 4-space indentation
- Use `snake_case` for functions and variables
- Use `PascalCase` for classes
- Chinese comments and strings are used throughout the codebase
- Keep tool functions simple and focused on single responsibilities
