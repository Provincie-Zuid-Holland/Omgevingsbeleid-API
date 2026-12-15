import pytest

from app.api.domains.modules.services.validate_module import (
    ValidateModuleError,
    ValidateModuleObject,
    ValidateModuleResult,
    ValidateModuleSeverity,
)


@pytest.mark.parametrize(
    "severities, expected_has_errors, expected_status",
    [
        pytest.param([], False, "OK", id="no_messages"),
        pytest.param([ValidateModuleSeverity.warning], False, "OK", id="only_warning"),
        pytest.param([ValidateModuleSeverity.info, ValidateModuleSeverity.warning], False, "OK", id="info_and_warning"),
        pytest.param([ValidateModuleSeverity.error], True, "Failed", id="only_error"),
        pytest.param([ValidateModuleSeverity.warning, ValidateModuleSeverity.error], True, "Failed", id="mixed"),
    ],
)
async def test_only_errors_fail_the_result(
    severities: list[ValidateModuleSeverity], expected_has_errors: bool, expected_status: str
):
    module_object = ValidateModuleObject(code="beleidsdoel-1", object_id=1, object_type="beleidsdoel", title="")
    result = ValidateModuleResult(
        errors=[
            ValidateModuleError(rule="rule", object=module_object, messages=["message"], severity=severity)
            for severity in severities
        ]
    )

    assert result.has_errors() is expected_has_errors
    assert result.status == expected_status
    assert result.model_dump()["status"] == expected_status
