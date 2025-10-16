import asyncio

from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from pydantic import BaseModel

from app.main import app
from app.router_agent import classify
from app.smalltalk_agent import reply_smalltalk
from app.budget_agent import handle_budget
from app.tools import budget_calc
from app.memory import get_session, append_message, get_recent


class RouterOutput(BaseModel):
    route: str
    confidence: float
    why: str


def test_router_agent_smalltalk_classification():
    """Test the router agent with smalltalk inputs."""
    with patch("app.router_agent.client") as mock_client:
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[
            0
        ].message.content = (
            '{"route": "smalltalk", "confidence": 0.9, "why": "greeting"}'
        )

        mock_client.chat.completions.create.return_value = mock_response

        context = []
        result = asyncio.run(classify("Привет", context))

        assert result.route == "smalltalk"
        assert result.confidence == 0.9
        assert result.why == "greeting"


def test_router_agent_budget_classification():
    """Test the router agent with budget-related inputs."""
    with patch("app.router_agent.client") as mock_client:
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[
            0
        ].message.content = '{"route": "budget", "confidence": 0.85, "why": "repair calculation request"}'

        mock_client.chat.completions.create.return_value = mock_response

        context = []
        result = asyncio.run(classify("Нужен ремонт в 2-комнатной квартире", context))

        assert result.route == "budget"
        assert result.confidence == 0.85
        assert result.why == "repair calculation request"


def test_router_agent_invalid_json_fallback():
    """Test the router agent handles invalid JSON from API."""
    with patch("app.router_agent.client") as mock_client:
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "This is not JSON"

        mock_client.chat.completions.create.return_value = mock_response

        context = []
        result = asyncio.run(classify("Some input", context))

        assert result.route == "smalltalk"
        assert result.confidence == 0.0
        assert "parse_error" in result.why


def test_router_agent_api_error_fallback():
    """Test the router agent handles API errors gracefully."""
    with patch("app.router_agent.client") as mock_client:
        mock_client.chat.completions.create.side_effect = Exception("API Error")

        context = []
        result = asyncio.run(classify("Some input", context))

        assert result.route == "smalltalk"
        assert result.confidence == 0.0
        assert "api_error" in result.why


def test_smalltalk_agent_response():
    """Test the smalltalk agent generates appropriate responses."""
    with patch("app.smalltalk_agent.client") as mock_client:
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Привет! Как я могу вам помочь?"

        mock_client.chat.completions.create.return_value = mock_response

        context = []
        result = asyncio.run(reply_smalltalk("user1", "Привет", context))

        assert result == "Привет! Как я могу вам помочь?"


def test_smalltalk_agent_api_error_fallback():
    """Test the smalltalk agent handles API errors gracefully."""
    with patch("app.smalltalk_agent.client") as mock_client:
        mock_client.chat.completions.create.side_effect = Exception("API Error")

        context = []
        result = asyncio.run(reply_smalltalk("user1", "Привет", context))

        assert result == "Извините, произошла ошибка. Могу ли я чем-то вам помочь?"


def test_budget_agent_valid_input():
    """Test the budget agent with valid input."""
    with patch("app.budget_agent.client") as mock_client:
        mock_response = Mock()
        mock_response.choices = [Mock()]
        xml_content = """<extracted>
          <rooms>2</rooms>
          <area_sqm>50.0</area_sqm>
          <work_types>
            <type>покраска</type>
            <type>электрика</type>
          </work_types>
          <urgency>medium</urgency>
        </extracted>"""
        mock_response.choices[0].message.content = xml_content

        mock_client.chat.completions.create.return_value = mock_response

        context = []
        reply, extracted = asyncio.run(
            handle_budget(
                "user1",
                "Нужен ремонт в 2-комнатной квартире 50 кв.м, покраска и электрика",
                context,
            )
        )

        assert extracted["rooms"] == 2
        assert extracted["area_sqm"] == 50.0
        assert "покраска" in extracted["work_types"]
        assert "электрика" in extracted["work_types"]
        assert extracted["urgency"] == "medium"
        # Update the expected value based on the actual calculation
        # покраска: 50 sqm * 150 ₽/sqm = 7500 ₽
        # электрика: 50 sqm * 300 ₽/sqm = 15000 ₽
        expected_total = 22500.0  # 7500 + 15000
        assert str(expected_total) in reply  # Check for the correct total


def test_budget_agent_invalid_xml():
    """Test the budget agent handles invalid XML gracefully."""
    with patch("app.budget_agent.client") as mock_client:
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "This is not XML"

        mock_client.chat.completions.create.return_value = mock_response

        context = []
        reply, extracted = asyncio.run(handle_budget("user1", "Нужен ремонт", context))

        assert "не могу разобрать" in reply
        assert extracted == {}


def test_budget_agent_api_error():
    """Test the budget agent handles API errors gracefully."""
    with patch("app.budget_agent.client") as mock_client:
        mock_client.chat.completions.create.side_effect = Exception("API Error")

        context = []
        reply, extracted = asyncio.run(handle_budget("user1", "Нужен ремонт", context))

        assert "ошибка при расчёте бюджета" in reply
        assert extracted == {}


def test_budget_calculation_function():
    """Test the budget calculation function directly."""
    # Test with some work types
    parsed_data = {
        "rooms": 2,
        "area_sqm": 50.0,
        "work_types": ["покраска", "электрика"],
        "urgency": "medium",
    }

    result = budget_calc(parsed_data)

    #
    # покраска: 50 кв.м * 150 ₽/кв.м = 7500 ₽
    # электрика: 50 кв.м * 300 ₽/кв.м = 15000 ₽
    # Total before modifier: 22500 ₽
    # Medium urgency modifier: 1.0, so total remains 22500 ₽
    expected_total = 7500 + 15000  # 22500

    assert result["total"] == expected_total
    assert result["breakdown"]["area_sqm"] == 50.0
    assert result["breakdown"]["rooms"] == 2
    assert len(result["items"]) == 2
    assert result["breakdown"]["urgency"] == "medium"


def test_budget_calculation_with_urgency():
    """Test the budget calculation with different urgency levels."""
    parsed_data = {
        "rooms": 1,
        "area_sqm": 30.0,
        "work_types": ["штукатурка"],
        "urgency": "high",  # Should apply 1.2 modifier
    }

    result = budget_calc(parsed_data)

    expected_total = 30 * 200 * 1.2  # 7200

    assert result["total"] == expected_total
    assert result["breakdown"]["urgency"] == "high"


def test_memory_system():
    """Test the memory system functionality."""
    user_id = "test_user"

    session = get_session(user_id)
    session.history.clear()

    append_message(user_id, "user", "Hello")
    append_message(user_id, "assistant", "Hi there!")
    append_message(user_id, "user", "How are you?")

    recent = get_recent(user_id, n=3)

    assert len(recent) == 3
    assert recent[0]["text"] == "Hello"
    assert recent[1]["text"] == "Hi there!"
    assert recent[2]["text"] == "How are you?"
    assert recent[2]["role"] == "user"


def test_memory_history_limit():
    """Test that memory system respects the history limit."""
    user_id = "test_user2"

    session = get_session(user_id)
    session.history.clear()

    for i in range(55):
        append_message(user_id, "user", f"Message {i}")

    recent = get_recent(user_id)

    assert len(recent) == 6
    assert recent[0]["text"] == "Message 49"
    assert recent[-1]["text"] == "Message 54"


def test_end_to_end_smalltalk_flow(test_client_setup):
    """Test the complete chat flow with smalltalk."""
    client, mock_router, mock_smalltalk, mock_budget = test_client_setup

    mock = Mock()
    mock.route = "smalltalk"
    mock.confidence = 0.9
    mock.why = "greeting"
    mock_router.return_value = mock

    mock_smalltalk.return_value = "Привет! Я Ева."

    response = client.post(
        "/chat", json={"user_id": "test_user_smalltalk", "text": "Привет"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["route"] == "smalltalk"
    assert data["reply"] == "Привет! Я Ева."


def test_end_to_end_budget_flow(test_client_setup):
    """Test the complete chat flow with budget calculation."""
    client, mock_router, mock_smalltalk, mock_budget = test_client_setup

    mock = Mock()
    mock.route = "budget"
    mock.confidence = 0.85
    mock.why = "repair_calc"
    mock_router.return_value = mock

    mock_budget.return_value = (
        "Благодарю за информацию! По предварительной оценке, общая стоимость ремонта составит ~15000 ₽. Детали: покраска: 7500.0 ₽, электрика: 7500.0 ₽",
        {
            "rooms": 1,
            "area_sqm": 50.0,
            "work_types": ["покраска", "электрика"],
            "urgency": "medium",
        },
    )

    response = client.post(
        "/chat",
        json={
            "user_id": "test_user_budget",
            "text": "Нужен ремонт в однокомнатной квартире 50 кв.м, покраска и электрика",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["route"] == "budget"
    assert "15000" in data["reply"]
    assert data["extracted"]["rooms"] == 1
    assert data["extracted"]["area_sqm"] == 50.0
    assert "покраска" in data["extracted"]["work_types"]


def test_health_check_endpoint():
    """Test the health check endpoint."""

    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "model" in data


def test_budget_calculation_edge_cases():
    """Test edge cases for the budget calculation function."""
    parsed_data = {"rooms": 2, "area_sqm": 50.0, "work_types": [], "urgency": "medium"}

    result = budget_calc(parsed_data)

    assert result["total"] == 0
    assert len(result["items"]) == 0

    parsed_data = {
        "rooms": 1,
        "area_sqm": 20.0,
        "work_types": ["unknown_work_type"],
        "urgency": "low",
    }

    result = budget_calc(parsed_data)

    assert result["total"] == 1900

    parsed_data = {
        "rooms": 1,
        "area_sqm": 0.0,
        "work_types": ["покраска"],
        "urgency": "high",
    }

    result = budget_calc(parsed_data)

    assert result["total"] == 0


def test_router_agent_edge_cases():
    """Test edge cases for router agent."""
    with patch("app.router_agent.client") as mock_client:
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[
            0
        ].message.content = (
            '{"route": "smalltalk", "confidence": 0.5, "why": "empty_input"}'
        )

        mock_client.chat.completions.create.return_value = mock_response

        context = []
        result = asyncio.run(classify("", context))

        assert result.route == "smalltalk"


def test_smalltalk_agent_edge_cases():
    """Test edge cases for smalltalk agent."""
    with patch("app.smalltalk_agent.client") as mock_client:
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Спасибо за сообщение!"

        mock_client.chat.completions.create.return_value = mock_response

        context = []
        result = asyncio.run(reply_smalltalk("user1", "Привет! Как дела? :)", context))

        assert "Спасибо" in result


def test_budget_agent_edge_cases():
    """Test edge cases for budget agent."""
    with patch("app.budget_agent.client") as mock_client:
        mock_response = Mock()
        mock_response.choices = [Mock()]
        xml_content = """<extracted>
          <rooms></rooms>
          <area_sqm>0.0</area_sqm>
          <work_types></work_types>
          <urgency></urgency>
        </extracted>"""
        mock_response.choices[0].message.content = xml_content

        mock_client.chat.completions.create.return_value = mock_response

        context = []
        reply, extracted = asyncio.run(
            handle_budget("user1", "Хочу сделать ремонт", context)
        )

        assert extracted["rooms"] == 0
        assert extracted["area_sqm"] == 0.0
        assert extracted["work_types"] == []
        assert extracted["urgency"] == "medium"

        xml_content_with_text = """Некоторый текст перед
        <extracted>
          <rooms>1</rooms>
          <area_sqm>30.0</area_sqm>
          <work_types>
            <type>штукатурка</type>
          </work_types>
          <urgency>low</urgency>
        </extracted>
        Некоторый текст после"""

        mock_response.choices[0].message.content = xml_content_with_text
        mock_client.chat.completions.create.return_value = mock_response

        reply, extracted = asyncio.run(
            handle_budget("user2", "Еще один ремонт", context)
        )

        assert extracted["rooms"] == 1
        assert extracted["area_sqm"] == 30.0
        assert "штукатурка" in extracted["work_types"]
        assert extracted["urgency"] == "low"
