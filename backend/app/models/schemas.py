from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class AgentRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class AgentResponse(BaseModel):
    session_id: str
    agent_type: str
    status: str
    result: Optional[dict] = None
    requires_auth: bool = False
    auth_url: Optional[str] = None
    requires_step_up: bool = False
    risk_level: str = "low"
    message: str = ""


class TokenStatusResponse(BaseModel):
    connection: str
    provider: str
    status: str
    has_active_token: bool
    scopes: list = []


class ConnectServiceRequest(BaseModel):
    connection: str
    scopes: Optional[list] = None


class ConnectServiceResponse(BaseModel):
    authorization_url: str
    connection: str


class AuditLogEntry(BaseModel):
    id: str
    action: str
    agent_type: Optional[str]
    connection_name: Optional[str]
    risk_level: Optional[str]
    details: dict
    created_at: datetime


class UserConnectionsResponse(BaseModel):
    connections: list


class RevokeConnectionRequest(BaseModel):
    connection: str
    provider: str