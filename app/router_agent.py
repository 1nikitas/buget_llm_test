from openai import OpenAI
from config import settings
from pydantic import BaseModel, ValidationError
import json
from typing import List, Dict, Any

from pathlib import Path
from app.langfuse_config import langfuse_client



def load_router_prompt():
    current_dir = Path(__file__).parent
    prompt_path = current_dir.parent / "prompts" / "router.md"
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()


ROUTER_PROMPT_MD = load_router_prompt()

client = OpenAI(
    api_key=settings.OPENROUTER_API_KEY, base_url=settings.OPENROUTER_API_BASE
)


class RouterOutput(BaseModel):
    route: str
    confidence: float
    why: str


async def classify(text: str, context: List[Dict[str, Any]]) -> RouterOutput:
    """
    Classify the user input as either 'smalltalk' or 'budget' route using OpenRouter API.
    """
    langfuse_handler = None
    if settings.ENABLE_LANGFUSE and langfuse_client:
        langfuse_handler = langfuse_client.start_span(
            name="router-agent-classification",
            input={"text": text, "context": context},
            metadata={
                "model": settings.AGENT_MODEL,
                "temperature": settings.ROUTER_TEMPERATURE,
            },
        )

    formatted_prompt = ROUTER_PROMPT_MD.replace("{{text}}", text)

    messages = [
        {"role": "system", "content": formatted_prompt},
    ]

    for msg in context:
        messages.append(
            {
                "role": "user" if msg["role"] == "user" else "assistant",
                "content": msg["text"],
            }
        )

    messages.append({"role": "user", "content": text})

    try:
        response = client.chat.completions.create(
            model=settings.AGENT_MODEL,
            messages=messages,
            temperature=settings.ROUTER_TEMPERATURE,
            response_format={"type": "json_object"},
        )

        response_text = response.choices[0].message.content

        try:
            parsed_response = json.loads(response_text)
            output = RouterOutput(**parsed_response)

            if output.route not in ["smalltalk", "budget"]:
                raise ValueError(f"Invalid route: {output.route}")

            if langfuse_handler:
                langfuse_handler.update(output=output.model_dump())
                langfuse_handler.end()

            return output
        except (json.JSONDecodeError, ValidationError, ValueError):
            output = RouterOutput(route="smalltalk", confidence=0.0, why="parse_error")

            if langfuse_handler:
                langfuse_handler.update(output=output.model_dump())
                langfuse_handler.end()

            return output

    except Exception as e:
        output = RouterOutput(
            route="smalltalk", confidence=0.0, why=f"api_error: {str(e)}"
        )

        if langfuse_handler:
            langfuse_handler.update(output=output.model_dump())
            langfuse_handler.end()

        if settings.ENABLE_LANGFUSE and langfuse_client:
            langfuse_client.flush()

        return output
