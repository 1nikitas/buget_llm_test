from openai import OpenAI
from config import settings
from typing import List, Dict, Any

from pathlib import Path

try:
    from app.langfuse_config import langfuse_client
except Exception as e:
    print(f"Error importing Langfuse: {e}")
    langfuse_client = None


def load_smalltalk_prompt():
    current_dir = Path(__file__).parent
    prompt_path = current_dir.parent / "prompts" / "smalltalk.md"
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()


SMALLTALK_PROMPT_MD = load_smalltalk_prompt()

client = OpenAI(
    api_key=settings.OPENROUTER_API_KEY, base_url=settings.OPENROUTER_API_BASE
)


async def reply_smalltalk(
    user_id: str, text: str, context: List[Dict[str, Any]]
) -> str:
    """
    Generate a smalltalk response using the OpenRouter API.
    """
    langfuse_handler = None

    if settings.ENABLE_LANGFUSE and langfuse_client:
        langfuse_handler = langfuse_client.start_span(
            name="smalltalk-agent-response",
            input={"user_id": user_id, "text": text, "context": context},
            metadata={
                "model": settings.AGENT_MODEL,
                "temperature": settings.SMALLTALK_TEMPERATURE,
            },
        )

    messages = [
        {"role": "system", "content": SMALLTALK_PROMPT_MD},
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
            temperature=settings.SMALLTALK_TEMPERATURE,
        )

        reply = response.choices[0].message.content.strip()

        if langfuse_handler:
            langfuse_handler.update(output=reply)
            langfuse_handler.end()

        if settings.ENABLE_LANGFUSE and langfuse_client:
            langfuse_client.flush()

        return reply

    except Exception:
        reply = "Извините, произошла ошибка. Могу ли я чем-то вам помочь?"

        if langfuse_handler:
            langfuse_handler.update(output=reply)
            langfuse_handler.end()

        if settings.ENABLE_LANGFUSE and langfuse_client:
            langfuse_client.flush()

        return reply
