"""FastAPI REST Service for Aster & Row AI Support Agent."""

from typing import Optional, Dict, Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.agent.orchestrator import AgentOrchestrator
from src.tools.order_lookup import OrderLookupTool
from src.models import AgentResponse

app = FastAPI(
    title="Aster & Row AI Support Agent API",
    description="Production-grade RAG and Order Status Support Agent API",
    version="1.0.0",
)

orchestrator = AgentOrchestrator()
order_tool = OrderLookupTool()

class ChatRequest(BaseModel):
    message: str = Field(..., description="Customer message or query")
    session_id: Optional[str] = Field("api_default", description="Conversation session identifier")
    debug: bool = Field(False, description="Enable structured trace in response")

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "aster-and-row-support-agent"}

@app.post("/chat", response_model=AgentResponse)
def chat_endpoint(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    response = orchestrator.process_message(
        user_message=request.message,
        session_id=request.session_id,
        debug=request.debug,
    )
    return response

@app.get("/orders/{order_id}")
def lookup_order_endpoint(order_id: str):
    res = order_tool.lookup(order_id)
    if not res.get("found"):
        raise HTTPException(status_code=404, detail=res.get("error", "Order not found."))
    return res

@app.delete("/sessions/{session_id}")
def reset_session(session_id: str):
    orchestrator.session_manager.clear(session_id)
    return {"status": "cleared", "session_id": session_id}
