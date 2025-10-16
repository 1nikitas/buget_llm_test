from fastapi import HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any

from app.memory import append_message, get_session, get_recent
from app.router_agent import classify
from app.smalltalk_agent import reply_smalltalk
from app.budget_agent import handle_budget
from config import settings


class ChatRequest(BaseModel):
    user_id: str
    text: str


class ChatResponse(BaseModel):
    route: str
    reply: str
    extracted: Optional[Dict[str, Any]] = None


async def chat_endpoint(req: ChatRequest):
    """
    Main chat endpoint that routes user requests to appropriate agents.
    """
    try:
        session = get_session(req.user_id)

        append_message(req.user_id, "user", req.text)

        recent = get_recent(req.user_id, n=settings.MAX_HISTORY)

        routing = await classify(req.text, recent)

        if routing.route == "smalltalk":
            reply = await reply_smalltalk(req.user_id, req.text, recent)
            append_message(req.user_id, "assistant", reply)

            return ChatResponse(route="smalltalk", reply=reply)

        elif routing.route == "budget":
            reply, extracted = await handle_budget(req.user_id, req.text, recent)
            append_message(req.user_id, "assistant", reply)

            session.last_extracted = extracted

            return ChatResponse(route="budget", reply=reply, extracted=extracted)

        else:
            raise HTTPException(
                status_code=500, detail="Unknown route determined by classifier"
            )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred processing your request: {str(e)}",
        )


async def health_check():
    """
    Health check endpoint.
    """
    return {"status": "healthy", "model": settings.AGENT_MODEL}
