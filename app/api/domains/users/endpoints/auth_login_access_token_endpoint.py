from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session
from app.api.domains.users.repositories.user_repository import UserRepository
from app.api.domains.users.services.security import Security
from app.api.domains.users.types import AuthToken, UserLoginDetail
from app.core.tables.users import UsersTable


@inject
async def post_auth_login_access_token_endpoint(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    user_repository: Annotated[UserRepository, Depends(Provide[ApiContainer.user_repository])],
    security: Annotated[Security, Depends(Provide[ApiContainer.security])],
) -> AuthToken:
    user: UsersTable | None = await user_repository.authenticate(session, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    elif not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Inactive user")

    access_token: str = security.create_access_token(user.id)
    user_login_detail: UserLoginDetail = UserLoginDetail.model_validate(user)

    response: AuthToken = AuthToken.model_validate(
        {
            "access_token": access_token,
            "token_type": "bearer",
            "identifier": user_login_detail,
        }
    )
    return response
