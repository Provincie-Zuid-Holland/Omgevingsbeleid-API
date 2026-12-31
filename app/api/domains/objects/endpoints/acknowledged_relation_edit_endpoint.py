from datetime import UTC, datetime
from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from pydantic import Field, model_validator
from sqlalchemy.orm import Session

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session
from app.api.domains.objects.repositories.acknowledged_relations_repository import AcknowledgedRelationsRepository
from app.api.domains.users.dependencies import depends_current_user
from app.api.endpoint import BaseEndpointContext
from app.api.permissions import Permissions
from app.api.services.permission_service import PermissionService
from app.api.types import ResponseOK
from app.core.tables.acknowledged_relations import AcknowledgedRelationsTable
from app.core.tables.users import UsersTable
from app.core.types import AcknowledgedRelationBase, AcknowledgedRelationSide


class EditAcknowledgedRelation(AcknowledgedRelationBase):
    Acknowledged: bool | None = Field(None)
    Denied: bool | None = Field(None)
    Deleted: bool | None = Field(None)

    @model_validator(mode="after")
    def validate_denied_acknowledged_deleted(self):
        if sum(bool(val) for val in [self.Acknowledged, self.Denied, self.Deleted]) > 1:
            raise ValueError("Only one of Denied, Acknowledged, and Deleted can be set to True")
        return self


class AcknowledgedRelationEditEndpointContext(BaseEndpointContext):
    object_type: str


@inject
def post_acknowledged_relation_edit_endpoint(
    lineage_id: int,
    object_in: EditAcknowledgedRelation,
    user: Annotated[UsersTable, Depends(depends_current_user)],
    repository: Annotated[
        AcknowledgedRelationsRepository, Depends(Provide[ApiContainer.acknowledged_relations_repository])
    ],
    session: Annotated[Session, Depends(depends_db_session)],
    permission_service: Annotated[PermissionService, Depends(Provide[ApiContainer.permission_service])],
    context: Annotated[AcknowledgedRelationEditEndpointContext, Depends()],
) -> ResponseOK:
    permission_service.guard_valid_user(Permissions.acknowledged_relations_can_edit_relation, user)

    object_code: str = f"{context.object_type}-{lineage_id}"
    timepoint: datetime = datetime.now(UTC)

    relation: AcknowledgedRelationsTable | None = repository.get_by_codes(
        session,
        object_code,
        object_in.Code,
    )
    if not relation:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Acknowledged relation not found")

    # We just edit a side and then push it back in to the table
    side: AcknowledgedRelationSide = relation.get_side(object_code)

    if object_in.Explanation is not None:
        side.Explanation = object_in.Explanation
    if object_in.Acknowledged == False:
        side.disapprove()
    if object_in.Acknowledged == True:
        side.approve(user.UUID)

    relation.apply_side(side)
    relation.Modified_Date = timepoint
    relation.Modified_By_UUID = user.UUID

    if object_in.Denied == True:
        relation.deny()
    if object_in.Deleted == True:
        relation.delete()

    session.add(relation)
    session.flush()
    session.commit()

    return ResponseOK(message="OK")
