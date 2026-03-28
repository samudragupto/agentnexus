from abc import ABC, abstractmethod
from typing import Optional
from dataclasses import dataclass, field

from app.core.token_vault import token_vault, TokenVaultResponse
from app.core.redis_client import redis_client


@dataclass
class AgentResult:
    success: bool
    data: Optional[dict] = None
    message: str = ""
    error: Optional[str] = None
    requires_auth: bool = False
    auth_url: Optional[str] = None
    requires_step_up: bool = False
    risk_level: str = "low"
    agent_type: str = ""
    connection: str = ""
    scopes_used: list = field(default_factory=list)


class BaseAgent(ABC):
    agent_type: str = "base"
    required_connection: str = ""
    required_scopes: list = []
    risk_level: str = "low"

    async def get_service_token(self, user_id: str) -> TokenVaultResponse:
        return await token_vault.get_token(
            user_id=user_id,
            connection=self.required_connection,
            required_scopes=self.required_scopes,
        )

    async def execute(self, user_id: str, task: dict, session_id: str) -> AgentResult:
        token_response = await self.get_service_token(user_id)

        if token_response.status == "authorization_required":
            return AgentResult(
                success=False,
                requires_auth=True,
                auth_url=token_response.authorization_url,
                message=f"Authorization required for {self.required_connection}",
                agent_type=self.agent_type,
                connection=self.required_connection,
            )

        if token_response.status == "error":
            return AgentResult(
                success=False,
                error=token_response.error,
                message=f"Token error: {token_response.error}",
                agent_type=self.agent_type,
                connection=self.required_connection,
            )

        state = {
            "session_id": session_id,
            "agent_type": self.agent_type,
            "task": task,
            "status": "running",
        }
        await redis_client.set_agent_state(session_id, state)

        try:
            result = await self.perform_task(
                token=token_response.access_token,
                task=task,
                user_id=user_id,
            )
            state["status"] = "completed"
            await redis_client.set_agent_state(session_id, state)
            return result
        except Exception as e:
            state["status"] = "failed"
            state["error"] = str(e)
            await redis_client.set_agent_state(session_id, state)
            return AgentResult(
                success=False,
                error=str(e),
                message=f"Agent execution failed: {str(e)}",
                agent_type=self.agent_type,
                connection=self.required_connection,
            )

    @abstractmethod
    async def perform_task(
        self, token: str, task: dict, user_id: str
    ) -> AgentResult:
        pass