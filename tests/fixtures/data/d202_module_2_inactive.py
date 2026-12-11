from datetime import UTC, datetime

from app.api.domains.modules.types import ModuleStatusCodeInternal
from tests.fixtures.internal.services.collector import Collector
from tests.fixtures.internal.spec.modules.module_spec import ModuleSpec
from tests.fixtures.internal.spec.modules.module_status_history_spec import ModuleStatusHistorySpec
from tests.fixtures.internal.spec.user_spec import UserSpec


def load(col: Collector) -> None:
    with col.with_defaults(
        created_date=datetime(2025, 6, 2, tzinfo=UTC),
        modified_date=datetime(2025, 6, 2, tzinfo=UTC),
        created_by_id=col.ref(UserSpec, "beheerder"),
        modified_by_id=col.ref(UserSpec, "beheerder"),
        module_manager_1_id=col.ref(UserSpec, "beheerder"),
    ):
        col.add(
            ModuleSpec(
                key="module_2",
                module_id=2,
                title="Title of Module 2",
                description="Description of Module 2",
                activated=False,
            )
        )
        with col.in_module(2):
            col.add(
                ModuleStatusHistorySpec(
                    status=ModuleStatusCodeInternal.Niet_Actief,
                )
            )
