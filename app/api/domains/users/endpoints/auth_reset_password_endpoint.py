from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session
from app.api.domains.users.dependencies import depends_current_user
from app.api.domains.users.repositories.user_repository import UserRepository
from app.api.domains.users.services.security import Security
from app.api.types import ResponseOK
from app.core.tables.users import UsersTable


class PasswordUpdate(BaseModel):
    password: str
    new_password: str


@inject
async def post_auth_reset_password_endpoint(
    password_in: Annotated[PasswordUpdate, Depends()],
    user: Annotated[UsersTable, Depends(depends_current_user)],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    user_repository: Annotated[UserRepository, Depends(Provide[ApiContainer.user_repository])],
    security: Annotated[Security, Depends(Provide[ApiContainer.security])],
) -> ResponseOK:
    valid: bool = await security.verify_password(password_in.password, user.password_hashed)
    if not valid:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect password")

    new_password = security.validate_password(password_in.new_password)
    await user_repository.change_password(session, user, new_password)

    return ResponseOK(message="OK")
