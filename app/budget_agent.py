from openai import OpenAI
from config import settings
from .tools import budget_calc, calculate_timeline
from typing import List, Dict, Any, Tuple
import xml.etree.ElementTree as ET
import re

from pathlib import Path

try:
    from app.langfuse_config import langfuse_client
except Exception as e:
    print(f"Error importing Langfuse: {e}")
    langfuse_client = None


def load_budget_prompt():
    current_dir = Path(__file__).parent
    prompt_path = current_dir.parent / "prompts" / "budget.md"
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()


BUDGET_PROMPT_MD = load_budget_prompt()

client = OpenAI(
    api_key=settings.OPENROUTER_API_KEY, base_url=settings.OPENROUTER_API_BASE
)


async def handle_budget(
    user_id: str, text: str, context: List[Dict[str, Any]]
) -> Tuple[str, Dict[str, Any]]:
    """
    Handle budget-related requests by extracting data and calculating the budget using OpenRouter API.
    """

    langfuse_handler = None

    if settings.ENABLE_LANGFUSE:
        langfuse_handler = langfuse_client.start_span(
            name="budget-agent-extraction",
            input={"user_id": user_id, "text": text, "context": context},
            metadata={
                "model": settings.AGENT_MODEL,
                "temperature": settings.BUDGET_TEMPERATURE,
            },
        )

    messages = [
        {"role": "system", "content": BUDGET_PROMPT_MD},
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
            temperature=settings.BUDGET_TEMPERATURE,
        )

        xml_out = response.choices[0].message.content.strip()

        xml_match = re.search(r"<extracted>.*?</extracted>", xml_out, re.DOTALL)
        if xml_match:
            xml_content = xml_match.group(0)
        else:
            xml_content = xml_out

        try:
            root = ET.fromstring(xml_content)

            # Extract individual fields
            rooms = int(root.findtext("rooms") or 0)
            area_sqm = float(root.findtext("area_sqm") or 0.0)

            work_types_elem = root.find("work_types")
            if work_types_elem is not None:
                work_types = [t.text for t in work_types_elem.findall("type") if t.text]
            else:
                work_types = []

            urgency = root.findtext("urgency") or "medium"

            parsed = {
                "rooms": rooms,
                "area_sqm": area_sqm,
                "work_types": work_types,
                "urgency": urgency,
            }
        except ET.ParseError:
            reply = (
                "Я не могу разобрать детали запроса. Пожалуйста, уточните количество комнат, "
                "площадь в квадратных метрах, виды работ (например, электрика, покраска) "
                "и срочность (низкая, средняя, высокая)."
            )

            if settings.ENABLE_LANGFUSE and langfuse_handler:
                langfuse_handler.update(output={"reply": reply, "parsed": {}})
                langfuse_handler.end()

            if settings.ENABLE_LANGFUSE and langfuse_client:
                langfuse_client.flush()

            return reply, {}

        calc_result = budget_calc(parsed)
        timeline_result = calculate_timeline(parsed)

        if calc_result["total"] > 0:
            items_desc = ", ".join(
                [
                    f"{it['type']}: {round(it['est'], 2)} ₽"
                    for it in calc_result["items"]
                ]
            )

            # Format timeline information
            total_days = timeline_result["total_days"]

            if len(timeline_result["breakdown"]) > 1:
                # Multiple work types - show detailed breakdown
                timeline_desc = ", ".join(
                    [
                        f"{work_type}: ~{days} дней"
                        for work_type, days in timeline_result["breakdown"].items()
                    ]
                )
                reply = (
                    f"Благодарю за информацию! По предварительной оценке, "
                    f"общая стоимость ремонта составит ~{calc_result['total']} ₽. "
                    f"Прайс-лист: {items_desc}. "
                    f"Сроки выполнения работ: примерно {total_days} дней на все работы. "
                    f"Разбивка по работам: {timeline_desc}."
                )
            else:
                # Single work type - don't show detailed breakdown
                work_type, days = next(iter(timeline_result["breakdown"].items()))
                reply = (
                    f"Благодарю за информацию! По предварительной оценке, "
                    f"общая стоимость ремонта составит ~{calc_result['total']} ₽. "
                    f"Прайс-лист: {items_desc}. "
                    f"Сроки выполнения работ: примерно {total_days} дней на все работы."
                )
        else:
            reply = (
                "Спасибо за информацию. Для более точной оценки бюджета и сроков, пожалуйста, "
                "уточните параметры ремонта: площадь помещения и перечень необходимых работ."
            )

        # Add timeline information to the parsed result
        parsed_with_timeline = parsed.copy()
        parsed_with_timeline["timeline"] = timeline_result

        if settings.ENABLE_LANGFUSE and langfuse_handler:
            langfuse_handler.update(
                output={"reply": reply, "parsed": parsed_with_timeline}
            )
            langfuse_handler.end()

        if settings.ENABLE_LANGFUSE and langfuse_client:
            langfuse_client.flush()

        return reply, parsed_with_timeline

    except Exception:
        reply = (
            "Извините, произошла ошибка при расчёте бюджета. "
            "Могу ли я получить больше информации о ремонте, который вы планируете?"
        )

        if settings.ENABLE_LANGFUSE and langfuse_handler:
            langfuse_handler.update(output={"reply": reply, "parsed": {}})
            langfuse_handler.end()

        if settings.ENABLE_LANGFUSE and langfuse_client:
            langfuse_client.flush()

        return reply, {}
