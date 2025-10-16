# QWEN.md - Eva Multi-Agent Sales Assistant

## Project Overview

This is a multi-agent system built with Python and FastAPI for handling customer requests in a sales context. The system consists of a router agent that classifies incoming messages as either "smalltalk" or "budget" requests, and then routes them to the appropriate specialized agent. The agents are designed to work with Russian-speaking users, maintaining the persona of "Ева" (Eva) - a friendly female assistant specializing in repair budget calculations.

The system is configured to work with OpenRouter API, allowing access to various LLM providers through a single interface.

## Architecture

The system follows a multi-agent architecture with the following components:

1. **Router Agent**: Classifies input as "smalltalk" or "budget" using OpenRouter API with JSON output format
2. **SmallTalk Agent**: Handles greetings and casual conversation with the "Ева" persona
3. **Budget Agent**: Extracts repair data from user input (rooms, area, work types, urgency) using XML format and calculates budgets
4. **Budget Calculation Tool**: Local Python function that calculates repair costs based on extracted data
5. **Memory System**: In-memory storage for conversation history with thread-safe locking
6. **FastAPI Endpoint**: Main `/chat` endpoint that orchestrates the agent interactions

The system connects to OpenRouter API using the OpenAI Python library configured with:
- OpenRouter API base URL: https://openrouter.ai/api/v1
- API key from OPENROUTER_API_KEY environment variable
- Model names in OpenRouter format (e.g., openai/gpt-4o-mini)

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
│   ├── router.md        # Router agent prompt (Russian)
│   ├── smalltalk.md     # Smalltalk agent prompt (Russian)
│   └── budget.md        # Budget agent prompt (Russian)
├── tests/
│   └── test_agents.py   # Tests
├── config.py            # Configuration
├── .env                 # Environment variables
├── case.md             # Original requirements
├── DETAILED_PLAN.md    # Detailed task breakdown
├── README.md           # Project documentation
└── requirements.txt    # Dependencies
```

## Building and Running

### Prerequisites
- Python 3.11+
- OpenRouter API key

### Setup
1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables:
```bash
cp .env.example .env  # if you have a .env.example file
# Edit .env and add your OpenRouter API key
```

3. Run the application:
```bash
uvicorn app.main:app --reload
```

The application will be available at `http://localhost:8000`

### Testing
Run tests with:
```bash
pytest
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

When the route is "budget", the `extracted` field contains the parsed repair data:
```json
{
  "rooms": number,
  "area_sqm": number,
  "work_types": ["string"],
  "urgency": "low|medium|high"
}
```

### GET /health
Health check endpoint returning system status and model information.

## Configuration

The application uses environment variables for configuration:

- `OPENROUTER_API_KEY`: Your OpenRouter API key (required)
- `AGENT_MODEL`: Model to use (default: openai/gpt-4o-mini)
- `OPENROUTER_API_BASE`: OpenRouter API base URL (default: https://openrouter.ai/api/v1)
- `ROUTER_TEMPERATURE`: Temperature for router (default: 0.0)
- `BUDGET_TEMPERATURE`: Temperature for budget agent (default: 0.2)
- `SMALLTALK_TEMPERATURE`: Temperature for smalltalk agent (default: 0.7)
- `MAX_HISTORY`: Max conversation history to retain (default: 10)
- `LOG_LEVEL`: Logging level (default: INFO)
- `ENABLE_LANGFUSE`: Enable Langfuse integration (default: False)

## Key Features

1. **Multi-Agent System**: Three specialized agents (router, smalltalk, budget) working together
2. **Russian Language Support**: All prompts and responses are in Russian
3. **Persona Management**: "Ева" persona maintained across all agents
4. **Structured Data Extraction**: XML format for budget data extraction, JSON for routing
5. **Memory Management**: In-memory session storage with thread-safe operations
6. **Budget Calculation**: Local tool for accurate repair cost estimation
7. **Error Handling**: Fallback responses for parsing errors and API failures
8. **Conversation Context**: Maintains recent history for contextual responses

## Implementation Details

### Agent Prompts
All prompts are stored in the `prompts/` directory in Markdown format:
- `router.md`: Classification system prompt with JSON output specification
- `smalltalk.md`: Casual conversation prompt with "Ева" persona
- `budget.md`: Data extraction prompt with XML format specification

### Data Extraction Process
1. Budget agent receives user input and conversation context
2. Agent responds with XML containing extracted data (rooms, area_sqm, work_types, urgency)
3. System parses XML response into structured data
4. Local budget calculation tool processes the data
5. Final response is composed with cost breakdown

### Memory Management
- Each user has a dedicated Session object
- Thread-safe operations using Lock objects
- Message history limited to 50 entries per user
- Stores last route and extracted data for context

### Price Calculation
The tool uses defined base prices per square meter for different work types:
- Электрика: 300 ₽/м²
- Покраска: 150 ₽/м²
- Штукатурка: 200 ₽/м²
- Плитка: 400 ₽/м²
- Сантехника: 350 ₽/м²
- Напольное покрытие: 250 ₽/м²
- Демонтаж: 180 ₽/м²
- Шпаклёвка: 120 ₽/м²
- Грунтовка: 80 ₽/м²
- Поклейка обоев: 200 ₽/м²

Plus urgency modifiers:
- Low: 0.95
- Medium: 1.0
- High: 1.2

### OpenRouter API Integration
The system has been adapted to work with OpenRouter API instead of OpenAI API:
- Uses OpenRouter API base URL: https://openrouter.ai/api/v1
- API key is configured via OPENROUTER_API_KEY environment variable
- Model names follow OpenRouter format (e.g., openai/gpt-4o-mini)
- Same OpenAI Python library is used but configured for OpenRouter endpoints

## Development Conventions

- All code is in Python 3.11+
- Type hints used throughout the codebase
- Async/await for all API calls
- Pydantic for data validation (with pydantic-settings for configuration)
- Thread-safe operations for shared memory
- Russian language for user-facing responses
- Structured prompts for consistent agent behavior

## Notes

- This implementation uses the OpenRouter API with structured prompting, compatible with OpenAI library format.
- For production use, replace in-memory storage with Redis or a database.
- The system expects Russian language input for proper classification and response.
- OpenRouter model names follow the format: provider/model-name (e.g., openai/gpt-4o-mini)
- The prompts are designed specifically for Russian language and cultural context.