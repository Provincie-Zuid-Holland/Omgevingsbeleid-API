import json
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session
from app.api.domains.objects.types import WriteRelation
from app.api.domains.users.dependencies import depends_current_user
from app.api.endpoint import BaseEndpointContext
from app.api.permissions import Permissions
from app.api.services.permission_service import PermissionService
from app.api.types import ResponseOK
from app.core.tables.others import ChangeLogTable, RelationsTable
from app.core.tables.users import UsersTable


class EndpointHandler:
    def __init__(
        self,
        session: Session,
        user: UsersTable,
        allowed_object_types_relations: list[str],
        object_type: str,
        object_id: int,
        overwrite_list: list[WriteRelation],
    ):
        self._session: Session = session
        self._user: UsersTable = user
        self._object_type: str = object_type
        self._object_id: int = object_id
        self._object_code: str = f"{object_type}-{object_id}"
        self._overwrite_list: list[WriteRelation] = overwrite_list
        self._allowed_object_types_relations: list[str] = allowed_object_types_relations

    def handle(self) -> ResponseOK:
        self._guard_invalid_relations()
        try:
            self._log_action()

            self._remove_current_relations()
            self._create_relations()
            self._session.commit()

            return ResponseOK(message="OK")
        except Exception:
            self._session.rollback()
            raise

    def _guard_invalid_relations(self):
        for relation in self._overwrite_list:
            if relation.Object_Type not in self._allowed_object_types_relations:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST, f"Invalid object_type for relation with '{self._object_code}'"
                )

    def _log_action(self):
        action_data: str = json.dumps([write_relation.model_dump() for write_relation in self._overwrite_list])
        current_relations: list[dict] = self._fetch_current_relations()
        before_data: str = json.dumps(current_relations)

        after: list[dict] = [
            RelationsTable.create(
                data.Description,
                self._object_code,
                data.Code,
            ).to_dict()
            for data in self._overwrite_list
        ]
        after_data: str = json.dumps(after)

        change_log = ChangeLogTable(
            Object_Type=self._object_type,
            Object_ID=self._object_id,
            Created_Date=datetime.now(UTC),
            Created_By_UUID=self._user.UUID,
            Action_Type="overwrite_relations",
            Action_Data=action_data,
            Before=before_data,
            After=after_data,
        )
        self._session.add(change_log)

    def _fetch_current_relations(self):
        stmt = select(RelationsTable).filter(
            or_(
                RelationsTable.From_Code == self._object_code,
                RelationsTable.To_Code == self._object_code,
            )
        )
        rows: Sequence[RelationsTable] = self._session.scalars(stmt).all()
        dict_rows: list[dict] = [r.to_dict() for r in rows]
        return dict_rows

    def _remove_current_relations(self):
        stmt = delete(RelationsTable).filter(
            or_(
                RelationsTable.From_Code == self._object_code,
                RelationsTable.To_Code == self._object_code,
            )
        )
        self._session.execute(stmt)

    def _create_relations(self):
        if not self._overwrite_list:
            return

        for data in self._overwrite_list:
            relation: RelationsTable = RelationsTable.create(
                data.Description,
                self._object_code,
                data.Code,
            )
            self._session.add(relation)


class RelationsOverwriteEndpointContext(BaseEndpointContext):
    object_type: str
    allowed_object_types_relations: list[str]


@inject
def post_relations_overwrite_endpoint(
    lineage_id: int,
    overwrite_list: list[WriteRelation],
    user: Annotated[UsersTable, Depends(depends_current_user)],
    session: Annotated[Session, Depends(depends_db_session)],
    permission_service: Annotated[PermissionService, Depends(Provide[ApiContainer.permission_service])],
    context: Annotated[RelationsOverwriteEndpointContext, Depends()],
) -> ResponseOK:
    permission_service.guard_valid_user(Permissions.relations_can_overwrite_relations, user)

    handler: EndpointHandler = EndpointHandler(
        session,
        user,
        context.allowed_object_types_relations,
        context.object_type,
        lineage_id,
        overwrite_list,
    )
    return handler.handle()
