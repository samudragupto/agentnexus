import uuid

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.core.auth import get_current_user
from app.models.schemas import AgentRequest, AgentResponse
from app.agents.orchestrator import Orchestrator
from app.services.audit_service import audit_service

router = APIRouter()

orchestrator = Orchestrator()

active_connections: dict[str, WebSocket] = {}


@router.post("/execute", response_model=AgentResponse)
async def execute_agent(
    request: AgentRequest,
    user: dict = Depends(get_current_user),
):
    session_id = request.session_id or str(uuid.uuid4())

    await audit_service.log(
        user_auth0_id=user["auth0_id"],
        action="agent_started",
        agent_type="orchestrator",
        risk_level="low",
        details={"message": request.message, "session_id": session_id},
    )

    result = await orchestrator.process(
        user_id=user["auth0_id"],
        message=request.message,
        session_id=session_id,
    )

    status = "completed"
    if result.get("requires_auth"):
        status = "paused"
    elif result.get("error"):
        status = "failed"

    await audit_service.log(
        user_auth0_id=user["auth0_id"],
        action="agent_completed" if status == "completed" else "agent_paused",
        agent_type=result.get("agent_type", "orchestrator"),
        connection_name=result.get("connection"),
        risk_level=result.get("risk_level", "low"),
        details=result,
    )

    return AgentResponse(
        session_id=session_id,
        agent_type=result.get("agent_type", "orchestrator"),
        status=status,
        result=result.get("data"),
        requires_auth=result.get("requires_auth", False),
        auth_url=result.get("auth_url"),
        requires_step_up=result.get("requires_step_up", False),
        risk_level=result.get("risk_level", "low"),
        message=result.get("message", ""),
    )


@router.get("/history")
async def get_agent_history(
    user: dict = Depends(get_current_user),
    limit: int = 50,
):
    logs = await audit_service.get_user_logs(user["auth0_id"], limit)
    return {"logs": logs}


@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await websocket.accept()
    active_connections[user_id] = websocket

    try:
        while True:
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        active_connections.pop(user_id, None)