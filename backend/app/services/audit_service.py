from typing import Optional

from app.core.database import database


class AuditService:
    async def _ensure_user(self, auth0_id: str) -> Optional[str]:
        row = await database.fetch_one(
            "SELECT id FROM users WHERE auth0_id = $1", auth0_id
        )
        if row:
            return str(row["id"])

        row = await database.execute_returning(
            """INSERT INTO users (auth0_id, email, name)
               VALUES ($1, $2, $3)
               ON CONFLICT (auth0_id) DO UPDATE SET updated_at = NOW()
               RETURNING id""",
            auth0_id,
            "",
            "",
        )
        return str(row["id"]) if row else None

    async def log(
        self,
        user_auth0_id: str,
        action: str,
        agent_type: Optional[str] = None,
        connection_name: Optional[str] = None,
        scopes_requested: Optional[list] = None,
        scopes_granted: Optional[list] = None,
        risk_level: str = "low",
        details: Optional[dict] = None,
        session_id: Optional[str] = None,
        ip_address: Optional[str] = None,
    ):
        user_id = await self._ensure_user(user_auth0_id)
        if not user_id:
            return

        import json

        await database.execute(
            """INSERT INTO audit_logs
               (user_id, action, agent_type, connection_name,
                scopes_requested, scopes_granted, risk_level, details, ip_address)
               VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)""",
            user_id,
            action,
            agent_type,
            connection_name,
            scopes_requested or [],
            scopes_granted or [],
            risk_level,
            json.dumps(details or {}),
            ip_address,
        )

    async def get_user_logs(
        self, auth0_id: str, limit: int = 50
    ) -> list:
        user_id_row = await database.fetch_one(
            "SELECT id FROM users WHERE auth0_id = $1", auth0_id
        )
        if not user_id_row:
            return []

        rows = await database.fetch_all(
            """SELECT id, action, agent_type, connection_name,
                      risk_level, details, created_at
               FROM audit_logs
               WHERE user_id = $1
               ORDER BY created_at DESC
               LIMIT $2""",
            user_id_row["id"],
            limit,
        )

        return [
            {
                "id": str(row["id"]),
                "action": row["action"],
                "agent_type": row["agent_type"],
                "connection_name": row["connection_name"],
                "risk_level": row["risk_level"],
                "details": row["details"],
                "created_at": row["created_at"].isoformat(),
            }
            for row in rows
        ]


audit_service = AuditService()