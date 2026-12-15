from datetime import UTC, datetime

from tests.fixtures.internal.services.collector import Collector
from tests.fixtures.internal.spec.modules.module_spec import ModuleSpec
from tests.fixtures.internal.spec.modules.module_status_history_spec import ModuleStatusHistorySpec
from tests.fixtures.internal.spec.publications import (
    PublicationActPackageSpec,
    PublicationActSpec,
    PublicationEnvironmentSpec,
    PublicationEnvironmentStateSpec,
    PublicationPackageZipSpec,
    PublicationSpec,
    PublicationTemplateSpec,
    PublicationVersionSpec,
)


def load(col: Collector) -> None:
    """
    A stateful environment with a pending publication package, as it is right after the package was created:
    the environment is locked and the package created a new, not yet activated, state.
    """
    col.adds(
        [
            PublicationEnvironmentSpec(
                key="publication_environment_stateful",
                title="Stateful",
                code="STATE",
                description="Omgeving met state",
                has_state=True,
                is_locked=True,
            ),
            PublicationEnvironmentStateSpec(
                key="environment_state_stateful_new",
                environment_id=col.ref(PublicationEnvironmentSpec, "publication_environment_stateful"),
                adjust_on_id=None,
            ),
            PublicationActSpec(
                key="publication_act_stateful",
                environment_id=col.ref(PublicationEnvironmentSpec, "publication_environment_stateful"),
                document_type="omgevingsvisie",
                title="Omgevingsvisie Zuid-Holland",
                work_other="omgevingsvisie-3",
                # Sort after the other acts
                modified_date=datetime(2024, 1, 1, tzinfo=UTC),
            ),
            PublicationSpec(
                key="publication_module_1_visie_stateful",
                module_id=col.ref(ModuleSpec, "module_1"),
                document_type="omgevingsvisie",
                procedure_type="final",
                template_id=col.ref(PublicationTemplateSpec, "publication_template_visie_2"),
                environment_id=col.ref(PublicationEnvironmentSpec, "publication_environment_stateful"),
                act_id=col.ref(PublicationActSpec, "publication_act_stateful"),
            ),
            PublicationVersionSpec(
                key="publication_version_module_1_visie_stateful",
                publication_id=col.ref(PublicationSpec, "publication_module_1_visie_stateful"),
                module_status_id=col.ref(ModuleStatusHistorySpec, "module_1_status_ter_inzage"),
                status="publication",
            ),
            PublicationActPackageSpec(
                key="act_package_stateful_publication",
                publication_version_id=col.ref(PublicationVersionSpec, "publication_version_module_1_visie_stateful"),
                module_id=col.ref(ModuleSpec, "module_1"),
                module_status_id=col.ref(ModuleStatusHistorySpec, "module_1_status_ter_inzage"),
                zip_id=col.ref(PublicationPackageZipSpec, "publication_package_zip_1"),
                package_type="publication",
                report_status="pending",
                created_environment_state_id=col.ref(PublicationEnvironmentStateSpec, "environment_state_stateful_new"),
                created_date=datetime(2025, 7, 8, tzinfo=UTC),
                modified_date=datetime(2025, 7, 8, tzinfo=UTC),
            ),
        ]
    )
