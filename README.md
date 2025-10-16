# Eva - Multi-Agent Sales Assistant

A multi-agent system with a router and two specialized agents for handling smalltalk and budget calculation requests.

## Architecture

- **Router Agent**: Classifies input as "smalltalk" or "budget"
- **SmallTalk Agent**: Handles greetings and casual conversation
- **Budget Agent**: Extracts repair data and calculates budgets
- **Memory System**: In-memory storage for conversation history

## Features

- FastAPI endpoint: `POST /chat`
- Uses OpenAI API (not raw chat/completions) via Agents SDK concepts
- "Eva" persona: Female, friendly tone
- In-memory state management
- Prompts stored in Markdown/XML
- Configuration via environment variables

## Setup

1. Install uv package manager:
```bash
pip install uv
```

2. Install dependencies using uv:
```bash
uv sync
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env and add your OpenRouter API key
```

4. Run the application:
```bash
uv run uvicorn app.main:app --reload
```

## API Contract

### POST /chat
Input:
```json
{
  "user_id": "string",
  "text": "string"
}
```

Output:
```json
{
  "route": "smalltalk" | "budget",
  "reply": "string",
  "extracted": { ... }?
}
```

## Project Structure

```
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI endpoint
│   ├── router_agent.py  # Router agent implementation
│   ├── smalltalk_agent.py # Smalltalk agent
│   ├── budget_agent.py  # Budget agent
│   ├── tools.py         # Budget calculation tools
│   └── memory.py        # In-memory session storage
├── prompts/
│   ├── router.md        # Router agent prompt
│   ├── smalltalk.md     # Smalltalk agent prompt
│   └── budget.md        # Budget agent prompt
├── tests/
│   └── test_agents.py   # Tests
├── config.py            # Configuration
├── .env                 # Environment variables
├── pyproject.toml       # Project dependencies and configuration
├── .env.example         # Example environment variables
├── Dockerfile           # Docker configuration
├── docker-compose.yml   # Docker Compose configuration
└── case.md             # Original requirements
```

## Configuration

- `OPENROUTER_API_KEY`: Your OpenRouter API key
- `AGENT_MODEL`: Model to use (default: openai/gpt-4o-mini)
- `OPENROUTER_API_BASE`: OpenRouter API base URL (default: https://openrouter.ai/api/v1)
- `ROUTER_TEMPERATURE`: Temperature for router (default: 0.0)
- `BUDGET_TEMPERATURE`: Temperature for budget agent (default: 0.2)
- `SMALLTALK_TEMPERATURE`: Temperature for smalltalk agent (default: 0.7)
- `MAX_HISTORY`: Max conversation history to retain (default: 10)
- `ENABLE_LANGFUSE`: Enable Langfuse observability (default: False)
- `LANGFUSE_HOST`: Langfuse API URL (e.g., https://cloud.langfuse.com)
- `LANGFUSE_PUBLIC_KEY`: Langfuse public API key
- `LANGFUSE_SECRET_KEY`: Langfuse secret API key

## Testing

Run tests with:
```bash
uv run pytest
```

## Running with Docker

To run the application using Docker:

1. Build and run with docker-compose:
```bash
docker-compose up -d
```

2. Or build the image manually and run:
```bash
# Build the image
docker build -t sales-agent .

# Run the container (make sure to set your environment variables)
docker run -p 8001:8001 -e OPENROUTER_API_KEY="your-api-key-here" sales-agent
```

Make sure to set the required environment variables, especially `OPENROUTER_API_KEY`. You can use a `.env` file or set them directly in the environment.

## Notes

- This implementation uses the OpenRouter API with structured prompting, compatible with OpenAI library format.
- For production use, replace in-memory storage with Redis or a database.
- The system expects Russian language input for proper classification and response.
- OpenRouter model names follow the format: provider/model-name (e.g., openai/gpt-4o-mini)
- Langfuse integration is available for observability and debugging. Set ENABLE_LANGFUSE=true and provide Langfuse credentials to enable tracing of LLM calls.# buget_llm_test
