from datetime import UTC, datetime

from app.api.domains.modules.types import ModuleStatusCode, ModuleStatusCodeInternal
from tests.fixtures.internal.services.collector import Collector
from tests.fixtures.internal.spec.area_spec import AreaSpec
from tests.fixtures.internal.spec.modules import (
    ModuleGebiedengroepSpec,
    ModuleGebiedsaanwijzingSpec,
    ModuleGebiedSpec,
    ModuleMaatregelSpec,
    ModuleSpec,
)
from tests.fixtures.internal.spec.modules.module_status_history_spec import ModuleStatusHistorySpec
from tests.fixtures.internal.spec.user_spec import UserSpec


def load(col: Collector) -> None:
    with col.with_defaults(
        created_date=datetime(2025, 6, 6, tzinfo=UTC),
        modified_date=datetime(2025, 6, 6, tzinfo=UTC),
        created_by_id=col.ref(UserSpec, "beheerder"),
        modified_by_id=col.ref(UserSpec, "beheerder"),
        module_manager_1_id=col.ref(UserSpec, "beheerder"),
    ):
        col.add(
            ModuleSpec(
                key="module_6",
                module_id=6,
                title="Title of Module 6",
                description="Description of Module 6",
            )
        )

        with col.in_module(6):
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
            col.adds(
                [
                    # Created Gebiedengroepen and Gebieden
                    # Which should not be usable by other modules yet
                    ModuleGebiedengroepSpec(
                        key="mod_6_gebiedengroep_610", object_id=610, title="Gebiedengroep 610 in Module 6"
                    ),
                    ModuleGebiedSpec(key="mod_6_gebied_610", object_id=610, title="Gebied 610 in Module 6"),
                    ModuleGebiedsaanwijzingSpec(
                        key="mod_6_gebiedsaanwijzing_610", object_id=610, title="Gebiedsaanwijzing 610 in Module 6"
                    ),
                    # These 2 objects are added to test resolve of gebiedsaanwijzing.
                    ModuleMaatregelSpec(
                        key="maatregel_6_mod_6",
                        object_id=6,
                    ),
                    ModuleGebiedSpec(
                        key="nature_west_v1_mod_6",
                        object_id=1,
                        area_id=col.ref(AreaSpec, "sea_v1"),
                    ),
                ]
            )
