# Repository Guidelines

## Project Structure
- Python modules in `src/` (e.g., `core.py`, `weather.py`, `attraction.py`)
- `pyproject.toml` defines dependencies and Python >=3.12
- `uv.lock` pins exact dependency versions
- No automated tests defined yet

## Commands
- `python -m hello-agent` - run main module
- `uv sync` - install dependencies
- `python -m pip install -e .` - install in editable mode

## Code Style
- PEP 8 with 4-space indentation
- `snake_case` for functions/variables, `PascalCase` for classes
- Type hints required on all functions
- f-strings for string formatting
- Docstrings in English or Chinese (consistent per file)
- One tool or client per file

## Imports
- Order: standard library, third-party, local modules
- Blank line between groups
- Absolute imports for local modules (e.g., `from hello_agent.core import hello`)
- No wildcard imports

## Error Handling
- Wrap external API calls in try/except
- Catch specific exceptions (e.g., `requests.exceptions.RequestException`)
- Return user-friendly error messages in Chinese or English

## Environment Variables
- Required: `API_KEY`, `BASE_URL`, `MODEL_ID`, `TAVILY_API_KEY`
- Read with `os.environ.get("VARIABLE_NAME")`
- Never hardcode API keys

## Network Requests
- Use `requests` library
- Always call `response.raise_for_status()`
- Handle network and JSON parsing errors separately
- Set appropriate timeouts

## Commit Messages
- Imperative mood (e.g., `Add weather tool`, `Fix API error handling`)
- Test with `python -m hello-agent` before committing
