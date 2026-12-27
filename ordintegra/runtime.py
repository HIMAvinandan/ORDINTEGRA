"""Composition root for production ORDINTEGRA adapters.

KMS/HSM, workload identity, risk-approval and assignee-acceptance verifiers are
injected by the deployment environment; no development fallback keys exist.
"""
from pathlib import Path
from typing import Any, Callable

from .assignment_release import AssignmentReleaseService, AssignmentReleaseStore
from .adapters import FoundationAllocationClient, WordPressPublishedDocumentVerifier, WordPressTransactionTokenVerifier


def build_assignment_service(
    *,
    database: str | Path,
    foundation: FoundationAllocationClient,
    wordpress_documents: WordPressPublishedDocumentVerifier,
    wordpress_tokens: WordPressTransactionTokenVerifier,
    signer: Any,
    key_resolver: Callable[[str], dict[str, Any]],
    authorizer: Callable[..., bool],
    risk_approval_verifier: Callable[..., bool],
    signature_verifier: Callable[[bytes, bytes, bytes, str], bool],
    acceptance_verifier: Callable[..., bool],
) -> AssignmentReleaseService:
    if not callable(getattr(foundation, "verify_allocation", None)):
        raise ValueError("Foundation mTLS readback and independent allocation verifier are required")
    return AssignmentReleaseService(
        store=AssignmentReleaseStore(database),
        token_verifier=wordpress_tokens,
        document_verifier=wordpress_documents,
        allocation_reader=foundation,
        allocation_verifier=foundation.verify_allocation,
        risk_approval_verifier=risk_approval_verifier,
        signer=signer,
        key_resolver=key_resolver,
        authorizer=authorizer,
        signature_verifier=signature_verifier,
        acceptance_verifier=acceptance_verifier,
    )
