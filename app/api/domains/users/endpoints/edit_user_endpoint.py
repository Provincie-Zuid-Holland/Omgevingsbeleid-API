import json
import uuid
from datetime import UTC, datetime
from typing import Annotated

import validators
from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session
from app.api.domains.users.dependencies import depends_current_user
from app.api.domains.users.user_repository import UserRepository
from app.api.endpoint import BaseEndpointContext
from app.api.permissions import Permissions
from app.api.services.permission_service import PermissionService
from app.api.types import ResponseOK
from app.core.tables.others import ChangeLogTable
from app.core.tables.users import IS_ACTIVE, UsersTable


class EditUser(BaseModel):
    Gebruikersnaam: str | None = Field(None)
    Email: str | None = Field(None)
    Roles: list[str] | None = Field(None)
    IsActive: bool | None = Field(None)


class EditUserEndpointContext(BaseEndpointContext):
    allowed_roles: dict[str, list[str]] = Field(default_factory=dict)


@inject
def post_edit_user_endpoint(
    user_uuid: uuid.UUID,
    object_in: EditUser,
    logged_in_user: Annotated[UsersTable, Depends(depends_current_user)],
    session: Annotated[Session, Depends(depends_db_session)],
    repository: Annotated[UserRepository, Depends(Provide[ApiContainer.user_repository])],
    permission_service: Annotated[PermissionService, Depends(Provide[ApiContainer.permission_service])],
    context: Annotated[EditUserEndpointContext, Depends()],
) -> ResponseOK:
    permission_service.guard_valid_user(Permissions.user_can_edit_user, logged_in_user)

    allowed_roles: set[str] = {
        role for user_role in logged_in_user.Roles for role in context.allowed_roles.get(user_role, [])
    }

    changes: dict = object_in.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nothing to update")

    user: UsersTable | None = repository.get_by_uuid(session, user_uuid)
    if not user:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "User does not exist")

    roles_before: set[str] = set(user.Roles)

    if object_in.Email:
        same_email_user: UsersTable | None = repository.get_by_email(session, object_in.Email)
        if same_email_user and same_email_user.UUID != user.UUID:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email already in use")

    user_before_dict: dict = user.to_dict_safe()
    log_before: str = json.dumps(user_before_dict)

    # We handle IsActive separately as that is not really a column
    handle_is_active: bool | None = changes.pop("IsActive", user.IsActive)
    if handle_is_active:
        user.Status = IS_ACTIVE
    else:
        user.Status = ""

    for key, value in changes.items():
        setattr(user, key, value)

    if not user.Roles:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "At least one role is required")

    if not validators.email(user.Email):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid email")
    if not (roles_before | set(user.Roles)) <= allowed_roles:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid Roles")

    user_after_dict: dict = user.to_dict_safe()

    change_log: ChangeLogTable = ChangeLogTable(
        Created_Date=datetime.now(UTC),
        Created_By_UUID=logged_in_user.UUID,
        Action_Type="edit_user",
        Action_Data=object_in.model_dump_json(),
        Before=log_before,
        After=json.dumps(user_after_dict),
    )

    session.add(change_log)
    session.add(user)
    session.flush()
    session.commit()

    return ResponseOK(message="OK")
