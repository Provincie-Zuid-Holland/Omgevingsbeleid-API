from datetime import UTC, datetime

from app.api.domains.modules.types import ModuleStatusCode, ModuleStatusCodeInternal
from tests.fixtures.internal.services.collector import Collector
from tests.fixtures.internal.spec.modules import ModuleBeleidsdoelSpec
from tests.fixtures.internal.spec.modules.module_spec import ModuleSpec
from tests.fixtures.internal.spec.modules.module_status_history_spec import ModuleStatusHistorySpec
from tests.fixtures.internal.spec.user_spec import UserSpec


def load(col: Collector) -> None:
    with col.with_defaults(
        created_date=datetime(2025, 6, 3, tzinfo=UTC),
        modified_date=datetime(2025, 6, 3, tzinfo=UTC),
        created_by_id=col.ref(UserSpec, "beheerder"),
        modified_by_id=col.ref(UserSpec, "beheerder"),
        module_manager_1_id=col.ref(UserSpec, "beheerder"),
    ):
        col.add(
            ModuleSpec(
                key="module_3",
                module_id=3,
                title="Title of Module 3",
                description="Description of Module 3",
                closed=True,
            )
        )
        with col.in_module(3):
            col.add(
                ModuleStatusHistorySpec(
                    status=ModuleStatusCodeInternal.Niet_Actief,
                )
            )
            col.move_at(hours=1)
            col.add(
                ModuleStatusHistorySpec(
                    status=ModuleStatusCode.Ontwerp_GS_Concept,
                )
            )
            col.move_at(hours=1)
            col.add(
                ModuleBeleidsdoelSpec(
                    key="mod_3_beleidsdoel_5",
                    object_id=5,
                    title="Beleidsdoel 5 in closed module",
                ),
            )
            col.move_at(hours=1)
            col.add(
                ModuleStatusHistorySpec(
                    status=ModuleStatusCodeInternal.Gesloten,
                )
            )
