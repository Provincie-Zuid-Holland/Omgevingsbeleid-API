import pytest
from fastapi.testclient import TestClient
from pytest import FixtureRequest


@pytest.mark.parametrize(
    "client_fixture, expected_status",
    [
        pytest.param("client", 401, id="unauthenticated"),
        pytest.param("viewer", 401, id="portefeuillehouder"),
        pytest.param("ambtenaar", 401, id="behandelend-ambtenaar"),
        pytest.param("beheerder", 200, id="technisch-beheerder"),
        pytest.param("admin", 200, id="superuser"),
    ],
)
def test_request_permission_matrix(request: FixtureRequest, client_fixture: str, expected_status: int):
    test_client: TestClient = request.getfixturevalue(client_fixture)

    response = test_client.post(
        "/beleidskeuze/acknowledged-relations/1",
        json={"Object_ID": 2, "Object_Type": "beleidskeuze"},
    )

    assert response.status_code == expected_status, response.text
