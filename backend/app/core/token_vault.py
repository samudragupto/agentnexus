import time
from typing import Optional
from dataclasses import dataclass, field

import httpx

from config import settings
from app.core.redis_client import redis_client


@dataclass
class TokenVaultResponse:
    status: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    expires_in: Optional[int] = None
    scopes: list = field(default_factory=list)
    connection: str = ""
    provider: str = ""
    authorization_url: Optional[str] = None
    error: Optional[str] = None


class TokenVaultClient:
    def __init__(self):
        self.domain = settings.auth0_domain
        self.client_id = settings.auth0_mgmt_client_id
        self.client_secret = settings.auth0_mgmt_client_secret
        self._mgmt_token = None
        self._mgmt_token_expires_at = 0

    async def _get_management_token(self) -> str:
        if self._mgmt_token and time.time() < self._mgmt_token_expires_at - 60:
            return self._mgmt_token

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"https://{self.domain}/oauth/token",
                json={
                    "grant_type": "client_credentials",
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "audience": f"https://{self.domain}/api/v2/",
                },
            )
            response.raise_for_status()
            data = response.json()

            self._mgmt_token = data["access_token"]
            self._mgmt_token_expires_at = time.time() + data.get("expires_in", 86400)
            return self._mgmt_token

    async def get_token(
        self,
        user_id: str,
        connection: str,
        required_scopes: Optional[list] = None,
    ) -> TokenVaultResponse:
        cached = await redis_client.get_cached_token(user_id, connection)
        if cached and cached.get("expires_at", 0) > time.time():
            return TokenVaultResponse(
                status="authorized",
                access_token=cached["access_token"],
                refresh_token=cached.get("refresh_token"),
                expires_in=int(cached["expires_at"] - time.time()),
                scopes=cached.get("scopes", []),
                connection=connection,
                provider=cached.get("provider", connection),
            )

        try:
            mgmt_token = await self._get_management_token()

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"https://{self.domain}/api/v2/users/{user_id}",
                    headers={"Authorization": f"Bearer {mgmt_token}"},
                    params={"fields": "identities", "include_fields": "true"},
                )
                response.raise_for_status()
                user_data = response.json()

            identities = user_data.get("identities", [])
            target_identity = None

            for identity in identities:
                if identity.get("connection") == connection:
                    target_identity = identity
                    break

            if not target_identity:
                auth_url = self._build_authorization_url(connection, required_scopes)
                return TokenVaultResponse(
                    status="authorization_required",
                    connection=connection,
                    authorization_url=auth_url,
                )

            access_token = target_identity.get("access_token")
            refresh_token = target_identity.get("refresh_token")

            if not access_token:
                if refresh_token:
                    return await self._refresh_token(
                        user_id, connection, refresh_token, target_identity
                    )
                auth_url = self._build_authorization_url(connection, required_scopes)
                return TokenVaultResponse(
                    status="authorization_required",
                    connection=connection,
                    authorization_url=auth_url,
                )

            expires_in = target_identity.get("expires_in", 3600)
            token_data = {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "expires_at": time.time() + expires_in,
                "scopes": required_scopes or [],
                "provider": target_identity.get("provider", connection),
            }
            await redis_client.cache_token(user_id, connection, token_data, expires_in - 120)

            return TokenVaultResponse(
                status="authorized",
                access_token=access_token,
                refresh_token=refresh_token,
                expires_in=expires_in,
                scopes=required_scopes or [],
                connection=connection,
                provider=target_identity.get("provider", connection),
            )

        except httpx.HTTPStatusError as e:
            return TokenVaultResponse(
                status="error",
                connection=connection,
                error=f"HTTP {e.response.status_code}: {e.response.text}",
            )
        except Exception as e:
            return TokenVaultResponse(
                status="error",
                connection=connection,
                error=str(e),
            )

    async def _refresh_token(
        self,
        user_id: str,
        connection: str,
        refresh_token: str,
        identity: dict,
    ) -> TokenVaultResponse:
        provider = identity.get("provider", connection)
        provider_user_id = identity.get("user_id", "")

        try:
            mgmt_token = await self._get_management_token()

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"https://{self.domain}/api/v2/users/{user_id}/identities",
                    headers={"Authorization": f"Bearer {mgmt_token}"},
                    json={
                        "provider": provider,
                        "connection_id": connection,
                    },
                )

            await redis_client.invalidate_token(user_id, connection)
            return await self.get_token(user_id, connection)

        except Exception:
            return TokenVaultResponse(
                status="authorization_required",
                connection=connection,
                authorization_url=self._build_authorization_url(connection),
            )

    def _build_authorization_url(
        self,
        connection: str,
        scopes: Optional[list] = None,
    ) -> str:
        connection_scope_map = {
            "google-oauth2": "https://www.googleapis.com/auth/calendar https://www.googleapis.com/auth/calendar.events",
            "github": "repo read:user",
            "slack": "chat:write channels:read",
        }

        params = {
            "response_type": "code",
            "client_id": settings.auth0_client_id,
            "redirect_uri": f"{settings.frontend_url}/api/auth/callback",
            "connection": connection,
            "scope": "openid profile email",
            "state": f"connect_{connection}",
            "prompt": "consent",
        }

        if scopes:
            params["connection_scope"] = " ".join(scopes)
        elif connection in connection_scope_map:
            params["connection_scope"] = connection_scope_map[connection]

        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"https://{self.domain}/authorize?{query}"

    async def get_user_connections(self, user_id: str) -> list:
        try:
            mgmt_token = await self._get_management_token()

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"https://{self.domain}/api/v2/users/{user_id}",
                    headers={"Authorization": f"Bearer {mgmt_token}"},
                    params={"fields": "identities", "include_fields": "true"},
                )
                response.raise_for_status()
                user_data = response.json()

            connections = []
            for identity in user_data.get("identities", []):
                has_token = bool(identity.get("access_token"))
                connections.append({
                    "connection": identity.get("connection", ""),
                    "provider": identity.get("provider", ""),
                    "is_social": identity.get("isSocial", False),
                    "has_active_token": has_token,
                    "user_id": identity.get("user_id", ""),
                })

            return connections
        except Exception:
            return []

    async def revoke_connection(
        self,
        user_id: str,
        connection: str,
        provider: str,
    ) -> bool:
        try:
            mgmt_token = await self._get_management_token()

            async with httpx.AsyncClient() as client:
                response = await client.delete(
                    f"https://{self.domain}/api/v2/users/{user_id}/identities/{provider}/{connection}",
                    headers={"Authorization": f"Bearer {mgmt_token}"},
                )
                response.raise_for_status()

            await redis_client.invalidate_token(user_id, connection)
            return True
        except Exception:
            return False


token_vault = TokenVaultClient()