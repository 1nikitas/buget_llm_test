from fastapi import FastAPI
from loguru import logger
import uvicorn

from config import settings
from app.routes import chat_endpoint, health_check, ChatResponse

try:
    from app.langfuse_config import langfuse_client

    if langfuse_client:
        import langfuse.openai

        langfuse.openai.register_tracing()
except ImportError:
    logger.warning("Langfuse is enabled but not installed. Please install langfuse.")
except Exception as e:
    logger.error(f"Error initializing Langfuse: {e}")

logger.remove()
logger.add(lambda msg: print(msg, end=""), level=settings.LOG_LEVEL.upper())


def create_app():
    app = FastAPI(title="Eva - Multi-Agent Sales Assistant", version="1.0.0")

    app.add_api_route(
        "/chat", chat_endpoint, methods=["POST"], response_model=ChatResponse
    )
    app.add_api_route("/health", health_check, methods=["GET"])

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
