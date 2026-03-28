from datetime import datetime, timedelta
from typing import Optional

import httpx

from app.agents.base_agent import BaseAgent, AgentResult


class CalendarAgent(BaseAgent):
    agent_type = "calendar"
    required_connection = "google-oauth2"
    required_scopes = [
        "https://www.googleapis.com/auth/calendar",
        "https://www.googleapis.com/auth/calendar.events",
    ]
    risk_level = "low"

    CALENDAR_API_BASE = "https://www.googleapis.com/calendar/v3"

    async def perform_task(
        self, token: str, task: dict, user_id: str
    ) -> AgentResult:
        action = task.get("action", "")

        if action == "create_event":
            return await self._create_event(token, task)
        elif action == "list_events":
            return await self._list_events(token, task)
        elif action == "delete_event":
            return await self._delete_event(token, task)
        else:
            return AgentResult(
                success=False,
                error=f"Unknown action: {action}",
                agent_type=self.agent_type,
                connection=self.required_connection,
            )

    async def _create_event(self, token: str, task: dict) -> AgentResult:
        summary = task.get("summary", "Untitled Event")
        description = task.get("description", "")
        start_time = task.get("start_time")
        end_time = task.get("end_time")
        attendees = task.get("attendees", [])

        if not start_time:
            tomorrow = datetime.now() + timedelta(days=1)
            start_time = tomorrow.replace(hour=14, minute=0, second=0).isoformat()

        if not end_time:
            start_dt = datetime.fromisoformat(start_time.replace("Z", ""))
            end_time = (start_dt + timedelta(hours=1)).isoformat()

        if not start_time.endswith("Z") and "+" not in start_time:
            start_time = start_time + "Z"
        if not end_time.endswith("Z") and "+" not in end_time:
            end_time = end_time + "Z"

        event_body = {
            "summary": summary,
            "description": description,
            "start": {"dateTime": start_time, "timeZone": "UTC"},
            "end": {"dateTime": end_time, "timeZone": "UTC"},
        }

        if attendees:
            event_body["attendees"] = [{"email": a} for a in attendees]

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.CALENDAR_API_BASE}/calendars/primary/events",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                json=event_body,
            )

            if response.status_code in (200, 201):
                event_data = response.json()
                return AgentResult(
                    success=True,
                    data={
                        "event_id": event_data.get("id"),
                        "summary": event_data.get("summary"),
                        "start": event_data.get("start", {}).get("dateTime"),
                        "end": event_data.get("end", {}).get("dateTime"),
                        "link": event_data.get("htmlLink"),
                    },
                    message=f"Event '{summary}' created successfully",
                    agent_type=self.agent_type,
                    connection=self.required_connection,
                    scopes_used=["calendar.events.write"],
                )
            else:
                return AgentResult(
                    success=False,
                    error=f"Google Calendar API error: {response.status_code} - {response.text}",
                    agent_type=self.agent_type,
                    connection=self.required_connection,
                )

    async def _list_events(self, token: str, task: dict) -> AgentResult:
        time_min = task.get("time_min", datetime.utcnow().isoformat() + "Z")
        time_max = task.get(
            "time_max",
            (datetime.utcnow() + timedelta(days=7)).isoformat() + "Z",
        )
        max_results = task.get("max_results", 10)

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.CALENDAR_API_BASE}/calendars/primary/events",
                headers={"Authorization": f"Bearer {token}"},
                params={
                    "timeMin": time_min,
                    "timeMax": time_max,
                    "maxResults": max_results,
                    "singleEvents": "true",
                    "orderBy": "startTime",
                },
            )

            if response.status_code == 200:
                data = response.json()
                events = []
                for item in data.get("items", []):
                    events.append({
                        "id": item.get("id"),
                        "summary": item.get("summary", "No Title"),
                        "start": item.get("start", {}).get("dateTime", item.get("start", {}).get("date")),
                        "end": item.get("end", {}).get("dateTime", item.get("end", {}).get("date")),
                        "link": item.get("htmlLink"),
                    })

                return AgentResult(
                    success=True,
                    data={"events": events, "count": len(events)},
                    message=f"Found {len(events)} events",
                    agent_type=self.agent_type,
                    connection=self.required_connection,
                    scopes_used=["calendar.events.read"],
                )
            else:
                return AgentResult(
                    success=False,
                    error=f"Google Calendar API error: {response.status_code}",
                    agent_type=self.agent_type,
                    connection=self.required_connection,
                )

    async def _delete_event(self, token: str, task: dict) -> AgentResult:
        event_id = task.get("event_id")
        if not event_id:
            return AgentResult(
                success=False,
                error="event_id is required for delete action",
                agent_type=self.agent_type,
                connection=self.required_connection,
            )

        async with httpx.AsyncClient() as client:
            response = await client.delete(
                f"{self.CALENDAR_API_BASE}/calendars/primary/events/{event_id}",
                headers={"Authorization": f"Bearer {token}"},
            )

            if response.status_code == 204:
                return AgentResult(
                    success=True,
                    data={"event_id": event_id},
                    message=f"Event {event_id} deleted",
                    agent_type=self.agent_type,
                    connection=self.required_connection,
                    scopes_used=["calendar.events.write"],
                )
            else:
                return AgentResult(
                    success=False,
                    error=f"Delete failed: {response.status_code}",
                    agent_type=self.agent_type,
                    connection=self.required_connection,
                )