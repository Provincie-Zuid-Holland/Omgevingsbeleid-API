from datetime import UTC, datetime

from app.api.domains.modules.types import ModuleStatusCode, ModuleStatusCodeInternal
from tests.fixtures.internal.services.collector import Collector
from tests.fixtures.internal.spec.modules.module_spec import ModuleSpec
from tests.fixtures.internal.spec.modules.module_status_history_spec import ModuleStatusHistorySpec
from tests.fixtures.internal.spec.user_spec import UserSpec


def load(col: Collector) -> None:
    with col.with_defaults(
        created_date=datetime(2025, 6, 4, tzinfo=UTC),
        modified_date=datetime(2025, 6, 4, tzinfo=UTC),
        created_by_id=col.ref(UserSpec, "beheerder"),
        modified_by_id=col.ref(UserSpec, "beheerder"),
        # Managed by manager_of_module_4 (behandelend ambtenaar), whose role lacks module_can_close_module:
        # the close permission must come from the manager whitelist, not the role.
        module_manager_1_id=col.ref(UserSpec, "manager_of_module_4"),
    ):
        col.add(
            ModuleSpec(
                key="module_4",
                module_id=4,
                title="Title of Module 4",
                description="Description of Module 4",
            )
        )
        with col.in_module(4):
            col.add(
                ModuleStatusHistorySpec(
                    status=ModuleStatusCodeInternal.Niet_Actief,
                )
            )
            col.move_at(hours=1)
            col.add(
                ModuleStatusHistorySpec(
                    key="module_4_status_ontwerp_gs_concept",
                    status=ModuleStatusCode.Ontwerp_GS_Concept,
                )
            )
