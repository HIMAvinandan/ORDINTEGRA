from fastapi.testclient import TestClient

from ordintegra.api import create_assignment_app


class StubService:
    def register_assignment(self, **kwargs):
        return {"state":"DRAFT","transaction_id":kwargs["transaction_id"]}
    def record_risk_coverage(self, **kwargs):
        return {"state":"RISK_COVERED"}
    def release_assignment(self, **kwargs):
        return {"state":"assignment_released"}
    def accept_assignment(self, **kwargs):
        return {"state":"assignment_accepted","caller_id":kwargs["caller_id"]}
    def assignment_state(self, **kwargs):
        return {"state":"RELEASED","assignment_released":True}


def test_assignment_api_is_degraded_without_authority_adapters():
    app=create_assignment_app(service=None,principal_resolver=lambda request:"ordintegra-admin")
    client=TestClient(app)
    assert client.get("/health/ready").json()["status"]=="degraded"
    assert client.post("/v1/assignments",json={}).status_code==503


def test_assignment_api_uses_workload_roles_and_authenticated_assignee():
    app=create_assignment_app(service=StubService(),
        principal_resolver=lambda request:request.headers.get("x-principal",""))
    client=TestClient(app)
    body={"transaction_id":"txn-1","assignment_id":"a-1","assignment_version":"v1",
        "assignee_principal":"assignee:1","compensation_terms_digest_sha256":"a"*64,
        "expires_at":"2026-12-28T00:00:00Z","authorisation_id":"approval-1"}
    assert client.post("/v1/assignments",json=body,
        headers={"x-principal":"untrusted"}).status_code==403
    assert client.post("/v1/assignments",json=body,
        headers={"x-principal":"ordintegra-admin"}).json()["state"]=="DRAFT"
    accepted=client.post("/v1/assignments/txn-1/a-1/v1/accept",
        json={"acceptance_payload":{},"acceptance_envelope":{}},
        headers={"x-principal":"assignee:1"})
    assert accepted.status_code==200
    assert accepted.json()["caller_id"]=="assignee:1"
