from unittest.mock import Mock
from fastapi.testclient import TestClient


def test_smalltalk_route(test_client_setup):
    """Test that smalltalk route works correctly."""
    client, mock_router, mock_smalltalk, mock_budget = test_client_setup

    # Mock the classify function to return smalltalk
    mock = Mock()
    mock.route = "smalltalk"
    mock.confidence = 0.9
    mock.why = "greeting"
    mock_router.return_value = mock

    # Mock the smalltalk agent
    mock_smalltalk.return_value = "Привет! Я Ева."

    response = client.post("/chat", json={"user_id": "u1", "text": "Привет"})

    assert response.status_code == 200
    data = response.json()
    assert data["route"] == "smalltalk"
    assert data["reply"] == "Привет! Я Ева."


def test_budget_route(test_client_setup):
    """Test that budget route works correctly."""
    client, mock_router, mock_smalltalk, mock_budget = test_client_setup

    # Mock the classify function to return budget
    mock = Mock()
    mock.route = "budget"
    mock.confidence = 0.8
    mock.why = "repair calculation request"
    mock_router.return_value = mock

    # Mock the budget agent (now includes timeline information)
    # For a single work type, the reply should not include detailed breakdown
    mock_budget.return_value = (
        "Спасибо за информацию! Оценка: 100000 ₽. Примерно 5.5 дней на все работы.",
        {
            "rooms": 2,
            "area_sqm": 50.0,
            "work_types": ["покраска"],
            "urgency": "medium",
            "timeline": {
                "total_days": 5.5,
                "breakdown": {"покраска": 1.7},
                "details": {
                    "area_sqm": 50.0,
                    "rooms": 2,
                    "work_types": ["покраска"],
                    "urgency": "medium",
                },
            },
        },
    )

    response = client.post(
        "/chat",
        json={
            "user_id": "u2",
            "text": "Нужен ремонт в 2-комнатной квартире 50 кв.м, покраска стен",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["route"] == "budget"
    assert "100000" in data["reply"]
    assert "дней" in data["reply"]  # Check that timeline is mentioned in reply
    # For single work type, ensure there's no detailed breakdown in the reply
    assert "Разбивка по работам:" not in data["reply"]
    assert data["extracted"]["rooms"] == 2
    assert data["extracted"]["area_sqm"] == 50.0
    assert "timeline" in data["extracted"]  # Verify timeline information is present
    assert "total_days" in data["extracted"]["timeline"]


def test_health_check():
    """Test the health check endpoint."""
    from app.main import create_app

    app = create_app()
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
