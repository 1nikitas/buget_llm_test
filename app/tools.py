from typing import Dict, Any, List


def budget_calc(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculate repair budget based on parsed parameters.
    """
    base_price_per_sqm = {
        "электрика": 300,
        "покраска": 150,
        "штукатурка": 200,
        "плитка": 400,
        "сантехника": 350,
        "напольное покрытие": 250,
        "демонтаж": 180,
        "шпаклёвка": 120,
        "грунтовка": 80,
        "поклейка обоев": 200,
    }

    items: List[Dict[str, Any]] = []
    total = 0.0

    for work_type in parsed.get("work_types", []):
        unit_price = base_price_per_sqm.get(work_type, 100)
        area = parsed.get("area_sqm", 0)
        estimated_cost = unit_price * area
        items.append(
            {"type": work_type, "unit_price": unit_price, "est": estimated_cost}
        )
        total += estimated_cost

    urgency = parsed.get("urgency", "medium")
    modifier = {"low": 0.95, "medium": 1.0, "high": 1.2}.get(urgency, 1.0)
    total *= modifier

    return {
        "items": items,
        "total": round(total, 2),
        "breakdown": {
            "area_sqm": parsed.get("area_sqm", 0),
            "rooms": parsed.get("rooms", 0),
            "work_types": parsed.get("work_types", []),
            "urgency": urgency,
        },
    }


def calculate_timeline(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculate estimated timeline for repair work based on parsed parameters.
    """
    base_productivity_per_day = {
        "электрика": 15,  # 15 кв.м в день
        "покраска": 20,
        "штукатурка": 10,
        "плитка": 8,
        "сантехника": 8,
        "напольное покрытие": 15,
        "демонтаж": 25,
        "шпаклёвка": 12,
        "грунтовка": 30,
        "поклейка обоев": 15,
    }

    timeline_breakdown = {}
    max_days = 0

    area = parsed.get("area_sqm", 0)
    for work_type in parsed.get("work_types", []):
        productivity = base_productivity_per_day.get(work_type, 10)
        days_for_work_type = area / productivity
        days_for_work_type = int(days_for_work_type) + (
            1 if days_for_work_type % 1 > 0 else 0
        )
        timeline_breakdown[work_type] = days_for_work_type

        # bottleneck
        if days_for_work_type > max_days:
            max_days = days_for_work_type

    # применяем модифаер срочности от юзера
    urgency = parsed.get("urgency", "medium")
    urgency_modifier = {"low": 1.0, "medium": 0.9, "high": 0.7}.get(urgency, 0.9)

    # если юзер указал высокую срочность мы можем под него чуть подстроиться
    if urgency == "high":
        #
        # но минимумом все равно будет задача с наибольшем сроком
        adjusted_days = max(
            int(max_days * urgency_modifier)
            + (1 if max_days * urgency_modifier % 1 > 0 else 0),
            int(max_days * 0.6) + (1 if max_days * 0.6 % 1 > 0 else 0),
        )
    else:
        adjusted_days = int(max_days * urgency_modifier) + (
            1 if max_days * urgency_modifier % 1 > 0 else 0
        )

    # минимум 1 день
    total_estimated_days = max(adjusted_days, 1) if area > 0 else 0

    return {
        "total_days": total_estimated_days,
        "breakdown": timeline_breakdown,
        "details": {
            "area_sqm": area,
            "rooms": parsed.get("rooms", 0),
            "work_types": parsed.get("work_types", []),
            "urgency": urgency,
        },
    }
