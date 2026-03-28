import json
import uuid

import openai

from config import settings
from app.agents.calendar_agent import CalendarAgent


AGENT_MAP = {
    "calendar": CalendarAgent(),
}

SYSTEM_PROMPT = """You are an AI orchestrator that analyzes user requests and determines which agent should handle them.

Available agents:
- calendar: Manages Google Calendar events (create, list, delete events)

Analyze the user message and respond with a JSON object:
{
    "agent_type": "calendar",
    "action": "create_event" | "list_events" | "delete_event",
    "parameters": {
        "summary": "event title",
        "description": "event description",
        "start_time": "ISO 8601 datetime",
        "end_time": "ISO 8601 datetime",
        "attendees": ["email@example.com"],
        "time_min": "ISO 8601 datetime",
        "time_max": "ISO 8601 datetime",
        "max_results": 10,
        "event_id": "event id for deletion"
    },
    "risk_level": "low" | "medium" | "high",
    "reasoning": "brief explanation"
}

Only include relevant parameters for the action. If the request cannot be handled by any available agent, respond with:
{
    "agent_type": "none",
    "reasoning": "explanation of why no agent can handle this"
}

For calendar events without specific times, use reasonable defaults (next business day at 2:00 PM UTC, 1 hour duration).
Respond ONLY with valid JSON, no other text."""


class Orchestrator:
    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        self.agents = AGENT_MAP

    async def process(
        self, user_id: str, message: str, session_id: str
    ) -> dict:
        try:
            intent = await self._analyze_intent(message)
        except Exception as e:
            return {
                "message": f"Failed to analyze request: {str(e)}",
                "error": str(e),
                "agent_type": "orchestrator",
                "risk_level": "low",
            }

        agent_type = intent.get("agent_type", "none")

        if agent_type == "none":
            return {
                "message": intent.get("reasoning", "Unable to process this request with available agents"),
                "agent_type": "orchestrator",
                "risk_level": "low",
                "data": {"reasoning": intent.get("reasoning")},
            }

        agent = self.agents.get(agent_type)
        if not agent:
            return {
                "message": f"Agent type '{agent_type}' is not available",
                "error": f"Unknown agent: {agent_type}",
                "agent_type": "orchestrator",
                "risk_level": "low",
            }

        task = {
            "action": intent.get("action", ""),
            **intent.get("parameters", {}),
        }

        sub_session_id = f"{session_id}:{agent_type}:{uuid.uuid4().hex[:8]}"
        result = await agent.execute(
            user_id=user_id,
            task=task,
            session_id=sub_session_id,
        )

        return {
            "message": result.message,
            "data": result.data,
            "error": result.error,
            "agent_type": result.agent_type or agent_type,
            "connection": result.connection,
            "risk_level": intent.get("risk_level", result.risk_level),
            "requires_auth": result.requires_auth,
            "auth_url": result.auth_url,
            "requires_step_up": result.requires_step_up,
            "scopes_used": result.scopes_used,
            "reasoning": intent.get("reasoning", ""),
        }

    async def _analyze_intent(self, message: str) -> dict:
        response = await self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message},
            ],
            temperature=0.1,
            max_tokens=500,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content
        return json.loads(content)