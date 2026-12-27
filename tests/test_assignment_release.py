from datetime import datetime, timedelta, timezone
import hashlib

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ordintegra.assignment_release import (
    AssignmentDenied, AssignmentReleaseService, AssignmentReleaseStore,
    canonical_bytes, sha256,
)


def risk_plan(residual="MEDIUM"):
    return {
        "schema": "ordintegra-risk-coverage/1",
        "assignment_id": "assignment-1",
        "assignment_version": "v1",
        "steps": [{
            "step_id": "step-1",
            "prerequisites": ["identity-confirmed"],
            "hazards": ["delivery-loss"],
            "likelihood": 2,
            "impact": 3,
            "controls": ["tracked-delivery"],
            "mitigation_status": "implemented",
            "responsible_party": "assignee:1",
            "competence": "verified-competence-record",
            "completion_evidence": ["evidence:completion-1"],
            "monitoring": "daily-status-review",
            "stop_condition": "missing-recipient-confirmation",
            "residual_risk": residual,
            "approval": {"reviewer_principal":"reviewer:1",
                "approval_id":"risk-approval-1","signature_ref":"signature:risk-1"},
        }],
    }


def build_service(tmp_path, *, delegatory=False, risk_residual='MEDIUM', record_risk=True):
    store = AssignmentReleaseStore(tmp_path / "ordintegra.sqlite")
    private = Ed25519PrivateKey.generate()
    public_pem = private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    now = datetime.now(timezone.utc)
    expiry = now + timedelta(hours=2)
    bindings = [{"page_id": page, "status":"publish",
        "permalink":f"https://publinc.wordpress.com/page-{page}/",
        "modified_gmt":"2026-12-27T10:00:00"} for page in
        [162,331,337,566,569,662,1079] + ([567] if delegatory else [])]
    document_digest = sha256(canonical_bytes({"bindings": bindings}))
    token = "signed-wordpress-transaction-token"
    token_digest = sha256(token.encode())
    plan = risk_plan(risk_residual)
    risk_digest = sha256(canonical_bytes(plan))
    assignment = {"transaction_id":"transaction-1","assignment_id":"assignment-1",
        "assignment_version":"v1","assignee_principal":"assignee:1",
        "compensation_terms_digest_sha256":"e"*64,"expires_at":expiry.isoformat()}
    allocation = {"allocation_id":"allocation-1","deposit_id":"deposit-1",
        "payable_id":"payable-1","designation":"ORDINEXT","amount_units":250,
        "state":"RESERVED","transaction_id":assignment["transaction_id"],
        "assignment_id":assignment["assignment_id"],"assignment_version":"v1",
        "transaction_token_digest_sha256":token_digest,
        "risk_plan_digest_sha256":risk_digest,
        "document_set_digest_sha256":document_digest,"authorization_ref":"f"*64}
    allocation_digest = sha256(canonical_bytes(allocation))
    allocation_result = {"allocation":allocation,"allocation_digest_sha256":allocation_digest,
        "authorization_ref":"f"*64,"authorization":{"signature_envelope":{
            "signature_verified":True,"signing_metadata":{
                "domain":"OCF-ASSIGNMENT-BOUND-PAYABLE-ALLOCATION-AUTH/1"}}},
        "payment_executed":False,"funds_transferred":False}
    current_document_digest = [document_digest]

    def token_verifier(candidate):
        return {"valid":candidate==token,"claims":{
            **{k:assignment[k] for k in ("transaction_id","assignment_id","assignment_version",
                "assignee_principal","compensation_terms_digest_sha256")},
            "document_set_digest_sha256":document_digest,
            "delegatory_required":delegatory,
        }}

    def document_verifier(received, required):
        ids={item.get("page_id") for item in received}
        return {"valid":required.issubset(ids) and len(ids)==len(received),
            "document_set_digest_sha256":current_document_digest[0]}

    def allocation_reader(allocation_id):
        return allocation_result if allocation_id=="allocation-1" else {}

    def signature_verifier(public, data, signature, algorithm):
        try:
            serialization.load_pem_public_key(public).verify(signature,data)
            return algorithm=="ed25519"
        except Exception:
            return False

    service=AssignmentReleaseService(store=store,token_verifier=token_verifier,
        document_verifier=document_verifier,allocation_reader=allocation_reader,
        allocation_verifier=lambda result: result.get("authorization",{}).get("signature_envelope",{}).get("signature_verified") is True,
        risk_approval_verifier=lambda **kwargs: True,
        signer=type("Signer",(),{"sign":lambda self,key_ref,payload,algorithm:private.sign(payload)})(),
        key_resolver=lambda key_id:{"status":"active","purpose":"ordinext_assignment_release",
            "algorithm":"ed25519","public_key_pem":public_pem,"key_reference":"kms:ordintegra-release"},
        authorizer=lambda **kwargs:True,signature_verifier=signature_verifier,
        acceptance_verifier=lambda **kwargs:True)
    service.register_assignment(caller_id="ordintegra-admin",**assignment,authorisation_id="create-approval")
    if record_risk:
        service.record_risk_coverage(caller_id="ordintegra-risk-reviewer",
            transaction_id="transaction-1",assignment_id="assignment-1",
            assignment_version="v1",risk_plan=plan,authorisation_id="risk-approval")
    return service,assignment,token,bindings,allocation,current_document_digest


def test_assignment_release_requires_allocation_risk_documents_and_wordpress_token(tmp_path):
    service,assignment,token,bindings,allocation,_=build_service(tmp_path)
    now=datetime.now(timezone.utc)
    result=service.release_assignment(caller_id="ordintegra-release-authority",
        transaction_id=assignment["transaction_id"],assignment_id=assignment["assignment_id"],
        assignment_version="v1",transaction_token=token,document_bindings=bindings,
        allocation_id="allocation-1",key_id="release-key",authorisation_id="release-approval",
        idempotency_key="release-event-1",created_at=now.isoformat())
    assert result["state"]=="assignment_released"
    assert result["signature_envelope"]["signature_verified"] is True
    assert result["contract_active"] is False and result["settled"] is False
    state=service.assignment_state(transaction_id="transaction-1",
        assignment_id="assignment-1",assignment_version="v1")
    assert state["assignment_released"] is True
    assert state["deposition_allocated"] is True
    assert state["risk_coverage_complete"] is True


def test_high_residual_risk_blocks_coverage(tmp_path):
    service,assignment,token,bindings,allocation,_=build_service(
        tmp_path, risk_residual="HIGH", record_risk=False)
    bad=risk_plan("HIGH")
    with pytest.raises(AssignmentDenied,match="high or critical"):
        service.record_risk_coverage(caller_id="ordintegra-risk-reviewer",
            transaction_id="transaction-1",assignment_id="assignment-1",
            assignment_version="v1",risk_plan=bad,authorisation_id="risk-approval")


def test_wrong_assignment_allocation_blocks_release(tmp_path):
    service,assignment,token,bindings,allocation,_=build_service(tmp_path)
    allocation["assignment_version"]="v2"
    with pytest.raises(AssignmentDenied,match="not bound"):
        service.release_assignment(caller_id="ordintegra-release-authority",
            transaction_id="transaction-1",assignment_id="assignment-1",
            assignment_version="v1",transaction_token=token,document_bindings=bindings,
            allocation_id="allocation-1",key_id="release-key",authorisation_id="release-approval",
            idempotency_key="release-event-1",created_at=datetime.now(timezone.utc).isoformat())


def test_delegatory_is_required_for_transfer_scope(tmp_path):
    service,assignment,token,bindings,allocation,_=build_service(tmp_path,delegatory=True)
    bindings[:]=[item for item in bindings if item["page_id"]!=567]
    with pytest.raises(AssignmentDenied,match="published WordPress document"):
        service.release_assignment(caller_id="ordintegra-release-authority",
            transaction_id="transaction-1",assignment_id="assignment-1",
            assignment_version="v1",transaction_token=token,document_bindings=bindings,
            allocation_id="allocation-1",key_id="release-key",authorisation_id="release-approval",
            idempotency_key="release-event-1",created_at=datetime.now(timezone.utc).isoformat())


def test_document_revision_change_suspends_effective_release_state(tmp_path):
    service,assignment,token,bindings,allocation,current_digest=build_service(tmp_path)
    service.release_assignment(caller_id="ordintegra-release-authority",
        transaction_id="transaction-1",assignment_id="assignment-1",assignment_version="v1",
        transaction_token=token,document_bindings=bindings,allocation_id="allocation-1",
        key_id="release-key",authorisation_id="release-approval",idempotency_key="release-event-1",
        created_at=datetime.now(timezone.utc).isoformat())
    current_digest[0]="0"*64
    state=service.assignment_state(transaction_id="transaction-1",
        assignment_id="assignment-1",assignment_version="v1")
    assert state["state"]=="SUSPENDED"
    assert state["assignment_released"] is False
    assert state["document_set_current"] is False


def test_assignee_acceptance_is_separate_and_exact_version_bound(tmp_path):
    service,assignment,token,bindings,allocation,_=build_service(tmp_path)
    release=service.release_assignment(caller_id="ordintegra-release-authority",
        transaction_id="transaction-1",assignment_id="assignment-1",assignment_version="v1",
        transaction_token=token,document_bindings=bindings,allocation_id="allocation-1",
        key_id="release-key",authorisation_id="release-approval",idempotency_key="release-event-1",
        created_at=datetime.now(timezone.utc).isoformat())
    payload={"transaction_id":"transaction-1","assignment_id":"assignment-1",
        "assignment_version":"v1","release_event_digest_sha256":sha256(
            __import__("json").dumps(release,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()),
        "compensation_terms_digest_sha256":assignment["compensation_terms_digest_sha256"],
        "allocation_digest_sha256":sha256(canonical_bytes(allocation)),
        "risk_plan_digest_sha256":sha256(canonical_bytes(risk_plan())),
        "accepted_at":datetime.now(timezone.utc).isoformat()}
    accepted=service.accept_assignment(caller_id="assignee:1",transaction_id="transaction-1",
        assignment_id="assignment-1",assignment_version="v1",
        acceptance_payload=payload,acceptance_envelope={"signature_verified":True})
    assert accepted["state"]=="assignment_accepted"
    state=service.assignment_state(transaction_id="transaction-1",
        assignment_id="assignment-1",assignment_version="v1")
    assert state["assignment_accepted"] is True
    assert state["contract_active"] is False
    assert service.verify_audit()[0] is True
