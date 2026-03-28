from fastapi import APIRouter, Depends

from app.core.auth import get_current_user
from app.core.token_vault import token_vault
from app.core.database import database
from app.models.schemas import (
    ConnectServiceRequest,
    ConnectServiceResponse,
    RevokeConnectionRequest,
    UserConnectionsResponse,
)
from app.services.audit_service import audit_service

router = APIRouter()


@router.get("/connections", response_model=UserConnectionsResponse)
async def list_connections(user: dict = Depends(get_current_user)):
    connections = await token_vault.get_user_connections(user["auth0_id"])
    return UserConnectionsResponse(connections=connections)


@router.post("/connect", response_model=ConnectServiceResponse)
async def connect_service(
    request: ConnectServiceRequest,
    user: dict = Depends(get_current_user),
):
    result = await token_vault.get_token(
        user_id=user["auth0_id"],
        connection=request.connection,
        required_scopes=request.scopes,
    )

    if result.status == "authorized":
        await audit_service.log(
            user_auth0_id=user["auth0_id"],
            action="token_granted",
            connection_name=request.connection,
            scopes_requested=request.scopes or [],
            scopes_granted=result.scopes,
            risk_level="low",
            details={"already_connected": True},
        )
        return ConnectServiceResponse(
            authorization_url="",
            connection=request.connection,
        )

    await audit_service.log(
        user_auth0_id=user["auth0_id"],
        action="token_requested",
        connection_name=request.connection,
        scopes_requested=request.scopes or [],
        risk_level="low",
        details={"authorization_required": True},
    )

    return ConnectServiceResponse(
        authorization_url=result.authorization_url or "",
        connection=request.connection,
    )


@router.post("/revoke")
async def revoke_connection(
    request: RevokeConnectionRequest,
    user: dict = Depends(get_current_user),
):
    success = await token_vault.revoke_connection(
        user_id=user["auth0_id"],
        connection=request.connection,
        provider=request.provider,
    )

    if success:
        await audit_service.log(
            user_auth0_id=user["auth0_id"],
            action="token_revoked",
            connection_name=request.connection,
            risk_level="low",
            details={"provider": request.provider},
        )

    return {"success": success}


@router.get("/status/{connection}")
async def token_status(
    connection: str,
    user: dict = Depends(get_current_user),
):
    result = await token_vault.get_token(
        user_id=user["auth0_id"],
        connection=connection,
    )

    return {
        "connection": connection,
        "status": result.status,
        "has_active_token": result.status == "authorized",
        "expires_in": result.expires_in,
    }