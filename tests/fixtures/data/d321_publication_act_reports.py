from datetime import UTC, datetime

from tests.fixtures.internal.services.collector import Collector
from tests.fixtures.internal.spec.publications import (
    PublicationActPackageReportSpec,
    PublicationActPackageSpec,
)


def load(col: Collector) -> None:
    col.adds(
        [
            PublicationActPackageReportSpec(
                key="act_report_visie_validation_ok",
                act_package_id=col.ref(PublicationActPackageSpec, "act_package_visie_validation"),
                file_path="validation-ok.xml",
                created_date=datetime(2025, 7, 5, tzinfo=UTC),
            ),
            PublicationActPackageReportSpec(
                key="act_report_visie_publication_ok",
                act_package_id=col.ref(PublicationActPackageSpec, "act_package_visie_publication"),
                file_path="publication-ok.xml",
                created_date=datetime(2025, 7, 6, tzinfo=UTC),
            ),
            PublicationActPackageReportSpec(
                key="act_report_visie_publication_failed",
                act_package_id=col.ref(PublicationActPackageSpec, "act_package_visie_publication"),
                file_path="publication-failed.xml",
                created_date=datetime(2025, 7, 7, tzinfo=UTC),
            ),
        ]
    )
