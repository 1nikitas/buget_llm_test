import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from pydantic import BaseModel


# Define RouterOutput here for testing purposes
class RouterOutput(BaseModel):
    route: str
    confidence: float
    why: str


@pytest.fixture
def mock_router_agent():
    """Fixture to mock the router agent."""
    with patch("app.router_agent.classify") as mock_classify:
        yield mock_classify


@pytest.fixture
def mock_smalltalk_agent():
    """Fixture to mock the smalltalk agent."""
    with patch("app.smalltalk_agent.reply_smalltalk") as mock_reply:
        yield mock_reply


@pytest.fixture
def mock_budget_agent():
    """Fixture to mock the budget agent."""
    with patch("app.budget_agent.handle_budget") as mock_handle:
        yield mock_handle


@pytest.fixture
def test_client_setup():
    """Create a test client with all necessary mocks."""
    from app.main import create_app
    from unittest.mock import patch

    with (
        patch("app.routes.classify") as mock_router,
        patch("app.routes.reply_smalltalk") as mock_smalltalk,
        patch("app.routes.handle_budget") as mock_budget,
    ):
        app = create_app()
        client = TestClient(app)

        yield client, mock_router, mock_smalltalk, mock_budget
