from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session
from app.api.domains.users.repositories.user_repository import UserRepository
from app.api.domains.users.services.security import Security
from app.api.domains.users.types import TokenPayload
from app.api.services.permission_service import PermissionService
from app.core.tables.users import UsersTable

reusable_oauth2 = OAuth2PasswordBearer(tokenUrl="/login/access-token", auto_error=False)


@inject
async def depends_current_user(
    token: Annotated[str | None, Depends(reusable_oauth2)],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    user_repository: Annotated[UserRepository, Depends(Provide[ApiContainer.user_repository])],
    security: Annotated[Security, Depends(Provide[ApiContainer.security])],
) -> UsersTable:
    return await _do_depends_current_user(session, token, user_repository, security)


async def _do_depends_current_user(
    session: AsyncSession,
    token: str | None,
    user_repository: UserRepository,
    security: Security,
) -> UsersTable:
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")

    token_data: TokenPayload = security.decode_token(token)

    user: UsersTable | None = await user_repository.get_by_uuid(session, UUID(token_data.sub))
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Token valid, but no matching user found.")
    if not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Inactive user")

    return user


@inject
async def depends_optional_current_user(
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    token: Annotated[str | None, Depends(reusable_oauth2)],
    user_repository: Annotated[UserRepository, Depends(Provide[ApiContainer.user_repository])],
    security: Annotated[Security, Depends(Provide[ApiContainer.security])],
) -> UsersTable | None:
    try:
        return await _do_depends_current_user(session, token, user_repository, security)
    except HTTPException:
        return None


def depends_current_user_with_permission_curried(
    required_permission: str,
) -> Callable:
    @inject
    async def depends_active_user_with_permission(
        current_user: Annotated[UsersTable, Depends(depends_current_user)],
        permission: Annotated[PermissionService, Depends(Provide[ApiContainer.permission_service])],
    ):
        if not permission.has_permission(required_permission, current_user):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid user role")
        return current_user

    return depends_active_user_with_permission
