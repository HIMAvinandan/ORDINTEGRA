"""ORDINTEGRA's append-only, fail-closed assignment release authority.

Foundation remains the deposit allocation ledger. Debugs remains the independent
signing/verification boundary. This module only releases an assignment after
verifying the exact WordPress transaction, published documents, Foundation
allocation, and complete risk coverage.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Protocol

DOMAIN = b"OCF-ORDINTEGRA-ASSIGNMENT-RELEASE/1\n"
GENESIS = "0" * 64
REQUIRED_DOCUMENT_IDS = frozenset({662, 162, 331, 1079, 337, 566, 569})
DELEGATORY_DOCUMENT_ID = 567
RISK_LEVELS = frozenset({"LOW", "MEDIUM", "HIGH", "CRITICAL"})
ALGORITHMS = frozenset({"ed25519", "ecdsa-sha256", "rsa-pss-sha256"})


class AssignmentDenied(PermissionError):
    """An assignment transition failed an authority or evidence gate."""


class AssignmentServiceError(ValueError):
    """An assignment request is malformed or conflicts with immutable state."""


class AssignmentSigner(Protocol):
    def sign(self, key_reference: str, payload: bytes, algorithm: str) -> bytes: ...


def canonical_bytes(value: dict[str, Any]) -> bytes:
    if not isinstance(value, dict):
        raise ValueError("canonical payload must be an object")
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _utc(value: str, field: str) -> datetime:
    if not isinstance(value, str):
        raise AssignmentServiceError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AssignmentServiceError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise AssignmentServiceError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _digest_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise AssignmentServiceError(f"{field} must be a lowercase SHA-256 digest")
    return value


def _verify_risk_plan(plan: dict[str, Any], assignment_id: str, version: str,
                      approval_verifier: Callable[..., bool]) -> str:
    if not isinstance(plan, dict) or plan.get("schema") != "ordintegra-risk-coverage/1":
        raise AssignmentServiceError("risk plan schema must be ordintegra-risk-coverage/1")
    if plan.get("assignment_id") != assignment_id or plan.get("assignment_version") != version:
        raise AssignmentServiceError("risk plan is not bound to the exact assignment version")
    steps = plan.get("steps")
    if not isinstance(steps, list) or not steps:
        raise AssignmentServiceError("risk plan must contain at least one assignment step")
    seen: set[str] = set()
    required = {
        "step_id", "prerequisites", "hazards", "likelihood", "impact", "controls",
        "mitigation_status", "responsible_party", "competence", "completion_evidence",
        "monitoring", "stop_condition", "residual_risk", "approval",
    }
    for step in steps:
        if not isinstance(step, dict) or set(step) != required:
            raise AssignmentServiceError("every risk step must contain the complete prescribed field set")
        step_id = step["step_id"]
        if not isinstance(step_id, str) or not step_id.strip() or step_id in seen:
            raise AssignmentServiceError("risk step IDs must be unique and non-empty")
        seen.add(step_id)
        for field in ("prerequisites", "hazards", "controls", "completion_evidence"):
            if not isinstance(step[field], list) or not step[field] or any(
                not isinstance(item, str) or not item.strip() for item in step[field]
            ):
                raise AssignmentServiceError(f"risk step {step_id} requires non-empty {field}")
        for field in ("likelihood", "impact"):
            if isinstance(step[field], bool) or not isinstance(step[field], int) or not 1 <= step[field] <= 5:
                raise AssignmentServiceError(f"risk step {step_id} {field} must be an integer from 1 to 5")
        for field in ("responsible_party", "competence", "monitoring", "stop_condition"):
            if not isinstance(step[field], str) or not step[field].strip():
                raise AssignmentServiceError(f"risk step {step_id} requires {field}")
        if step["mitigation_status"] != "implemented":
            raise AssignmentDenied(f"risk step {step_id} has an unimplemented mitigation")
        if step["residual_risk"] not in RISK_LEVELS:
            raise AssignmentServiceError(f"risk step {step_id} has an unsupported residual-risk level")
        if step["residual_risk"] in {"HIGH", "CRITICAL"}:
            raise AssignmentDenied(f"risk step {step_id} retains unresolved high or critical residual risk")
        approval = step["approval"]
        if not isinstance(approval, dict) or not all(
            isinstance(approval.get(k), str) and approval[k].strip()
            for k in ("reviewer_principal", "approval_id", "signature_ref")
        ):
            raise AssignmentServiceError(f"risk step {step_id} requires signed reviewer approval metadata")
        if approval_verifier(step=step, assignment_id=assignment_id,
                             assignment_version=version) is not True:
            raise AssignmentDenied(f"risk step {step_id} reviewer approval did not independently verify")
    return sha256(canonical_bytes(plan))


class AssignmentReleaseStore:
    """SQLite assignment state and hash-chained, append-only authority journal."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        if self.database != ":memory:":
            path = Path(self.database)
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists() and path.is_symlink():
                raise ValueError("assignment database must not be a symlink")
        with self.connect() as db:
            if self.database != ":memory:":
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("PRAGMA synchronous=FULL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS assignments (
                    transaction_id TEXT NOT NULL,
                    assignment_id TEXT NOT NULL,
                    assignment_version TEXT NOT NULL,
                    assignee_principal TEXT NOT NULL,
                    compensation_terms_digest_sha256 TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    state TEXT NOT NULL CHECK(state IN ('DRAFT','RISK_COVERED','RELEASED','ACCEPTED')),
                    risk_plan_json TEXT,
                    risk_plan_digest_sha256 TEXT,
                    document_set_digest_sha256 TEXT,
                    document_bindings_json TEXT,
                    allocation_id TEXT,
                    allocation_digest_sha256 TEXT,
                    release_event_json TEXT,
                    release_event_digest_sha256 TEXT,
                    release_idempotency_key TEXT,
                    acceptance_event_json TEXT,
                    accepted_at TEXT,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY(transaction_id,assignment_id,assignment_version)
                );
                CREATE TABLE IF NOT EXISTS assignment_audit (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL UNIQUE,
                    recorded_at TEXT NOT NULL
                );
            """)
        if self.database != ":memory:":
            try:
                import os
                os.chmod(self.database, 0o600)
            except OSError:
                pass

    def connect(self):
        db = sqlite3.connect(self.database, timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=15000")
        return db

    @contextmanager
    def transaction(self):
        db = self.connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def append_event(self, db: sqlite3.Connection, event: dict[str, Any]) -> str:
        prior = db.execute(
            "SELECT event_hash FROM assignment_audit ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        previous = prior["event_hash"] if prior else GENESIS
        body = {"previous_hash": previous, **event}
        digest = sha256(canonical_bytes(body))
        db.execute(
            "INSERT INTO assignment_audit(event_json,previous_hash,event_hash,recorded_at) VALUES(?,?,?,?)",
            (json.dumps(body, sort_keys=True, separators=(",", ":")), previous, digest,
             datetime.now(timezone.utc).isoformat()),
        )
        return digest

    def get(self, transaction_id: str, assignment_id: str, version: str) -> dict[str, Any] | None:
        with self.connect() as db:
            row = db.execute(
                "SELECT * FROM assignments WHERE transaction_id=? AND assignment_id=? AND assignment_version=?",
                (transaction_id, assignment_id, version),
            ).fetchone()
        return dict(row) if row else None


class AssignmentReleaseService:
    """ORDINTEGRA-only assignment release, acceptance and state-verification service."""

    def __init__(self, *, store: AssignmentReleaseStore,
                 token_verifier: Callable[[str], dict[str, Any]],
                 document_verifier: Callable[[list[dict[str, Any]], set[int]], dict[str, Any]],
                 allocation_reader: Callable[[str], dict[str, Any]],
                 allocation_verifier: Callable[[dict[str, Any]], bool],
                 risk_approval_verifier: Callable[..., bool],
                 signer: AssignmentSigner,
                 key_resolver: Callable[[str], dict[str, Any]],
                 authorizer: Callable[..., bool],
                 signature_verifier: Callable[[bytes, bytes, bytes, str], bool],
                 acceptance_verifier: Callable[..., bool]):
        dependencies = (token_verifier, document_verifier, allocation_reader, allocation_verifier,
                        risk_approval_verifier, key_resolver, authorizer, signature_verifier,
                        acceptance_verifier)
        if not callable(getattr(signer, "sign", None)) or not all(callable(x) for x in dependencies):
            raise ValueError("all fail-closed authority, evidence, signer and verifier adapters are required")
        self.store, self.token_verifier, self.document_verifier = store, token_verifier, document_verifier
        self.allocation_reader, self.allocation_verifier = allocation_reader, allocation_verifier
        self.risk_approval_verifier, self.signer = risk_approval_verifier, signer
        self.key_resolver, self.authorizer = key_resolver, authorizer
        self.signature_verifier, self.acceptance_verifier = signature_verifier, acceptance_verifier

    def register_assignment(self, *, caller_id: str, transaction_id: str, assignment_id: str,
                            assignment_version: str, assignee_principal: str,
                            compensation_terms_digest_sha256: str, expires_at: str,
                            authorisation_id: str) -> dict[str, Any]:
        values = (caller_id, transaction_id, assignment_id, assignment_version,
                  assignee_principal, authorisation_id)
        if any(not isinstance(v, str) or not v.strip() for v in values):
            raise AssignmentServiceError("assignment registration identifiers are incomplete")
        _digest_text(compensation_terms_digest_sha256, "compensation_terms_digest_sha256")
        expiry = _utc(expires_at, "expires_at")
        if expiry <= datetime.now(timezone.utc):
            raise AssignmentServiceError("assignment expiry must be in the future")
        resource = f"{transaction_id}:{assignment_id}:{assignment_version}"
        if self.authorizer(caller_id=caller_id, action="ordinext.assignment.create",
                           resource=resource, authorisation_id=authorisation_id) is not True:
            raise AssignmentDenied("assignment creation authority denied")
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        with self.store.transaction() as db:
            try:
                db.execute(
                    "INSERT INTO assignments(transaction_id,assignment_id,assignment_version,assignee_principal,"
                    "compensation_terms_digest_sha256,expires_at,state,created_at) VALUES(?,?,?,?,?,?,'DRAFT',?)",
                    (transaction_id, assignment_id, assignment_version, assignee_principal,
                     compensation_terms_digest_sha256, expiry.isoformat().replace("+00:00", "Z"), now),
                )
            except sqlite3.IntegrityError as exc:
                raise AssignmentServiceError("assignment version already exists; create a new immutable version") from exc
            self.store.append_event(db, {"event":"assignment_registered","caller_id":caller_id,
                "transaction_id":transaction_id,"assignment_id":assignment_id,
                "assignment_version":assignment_version,
                "compensation_terms_digest_sha256":compensation_terms_digest_sha256})
        return self.store.get(transaction_id, assignment_id, assignment_version) or {}

    def record_risk_coverage(self, *, caller_id: str, transaction_id: str,
                             assignment_id: str, assignment_version: str,
                             risk_plan: dict[str, Any], authorisation_id: str) -> dict[str, Any]:
        assignment = self.store.get(transaction_id, assignment_id, assignment_version)
        if assignment is None:
            raise AssignmentServiceError("assignment version not found")
        if assignment["state"] != "DRAFT":
            raise AssignmentDenied("risk coverage is immutable after first acceptance; create a new assignment version")
        resource = f"{transaction_id}:{assignment_id}:{assignment_version}"
        if self.authorizer(caller_id=caller_id, action="ordinext.assignment.risk.cover",
                           resource=resource, authorisation_id=authorisation_id) is not True:
            raise AssignmentDenied("risk coverage authority denied")
        risk_digest = _verify_risk_plan(risk_plan, assignment_id, assignment_version,
                                        self.risk_approval_verifier)
        encoded = json.dumps(risk_plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        with self.store.transaction() as db:
            current = db.execute(
                "SELECT state,risk_plan_digest_sha256 FROM assignments WHERE transaction_id=? AND assignment_id=? AND assignment_version=?",
                (transaction_id, assignment_id, assignment_version),
            ).fetchone()
            if current is None or current["state"] != "DRAFT":
                raise AssignmentDenied("assignment changed while risk coverage was being recorded")
            if current["risk_plan_digest_sha256"]:
                if current["risk_plan_digest_sha256"] != risk_digest:
                    raise AssignmentDenied("risk plan is already recorded; create a new assignment version")
                return self.store.get(transaction_id, assignment_id, assignment_version) or {}
            db.execute(
                "UPDATE assignments SET risk_plan_json=?,risk_plan_digest_sha256=?,state='RISK_COVERED' "
                "WHERE transaction_id=? AND assignment_id=? AND assignment_version=?",
                (encoded, risk_digest, transaction_id, assignment_id, assignment_version),
            )
            self.store.append_event(db, {"event":"assignment_risk_coverage_completed",
                "caller_id":caller_id,"transaction_id":transaction_id,"assignment_id":assignment_id,
                "assignment_version":assignment_version,"risk_plan_digest_sha256":risk_digest})
        return self.store.get(transaction_id, assignment_id, assignment_version) or {}

    def _validate_allocation(self, result: dict[str, Any], *, assignment: dict[str, Any],
                             allocation_id: str, token_digest: str,
                             document_digest: str) -> tuple[dict[str, Any], str]:
        if not isinstance(result, dict) or result.get("payment_executed") is not False or result.get("funds_transferred") is not False:
            raise AssignmentDenied("Foundation allocation readback is unavailable or reports prohibited side effects")
        allocation = result.get("allocation")
        if not isinstance(allocation, dict) or allocation.get("allocation_id") != allocation_id:
            raise AssignmentDenied("Foundation allocation readback does not identify the requested allocation")
        expected = {
            "transaction_id": assignment["transaction_id"],
            "assignment_id": assignment["assignment_id"],
            "assignment_version": assignment["assignment_version"],
            "transaction_token_digest_sha256": token_digest,
            "risk_plan_digest_sha256": assignment["risk_plan_digest_sha256"],
            "document_set_digest_sha256": document_digest,
            "state": "RESERVED",
        }
        if any(allocation.get(k) != v for k, v in expected.items()):
            raise AssignmentDenied("Foundation allocation is not bound to this exact transaction, assignment and evidence")
        if allocation.get("designation") != "ORDINEXT":
            raise AssignmentDenied("only an ORDINEXT-designated payable allocation can support ORDINEXT assignment release")
        if result.get("allocation_digest_sha256") != sha256(canonical_bytes(allocation)):
            raise AssignmentDenied("Foundation allocation readback digest is invalid")
        if self.allocation_verifier(result) is not True:
            raise AssignmentDenied("Foundation allocation authorization did not independently verify")
        return allocation, result["allocation_digest_sha256"]

    def release_assignment(self, *, caller_id: str, transaction_id: str,
                           assignment_id: str, assignment_version: str,
                           transaction_token: str, document_bindings: list[dict[str, Any]],
                           allocation_id: str, key_id: str, authorisation_id: str,
                           idempotency_key: str, created_at: str) -> dict[str, Any]:
        assignment = self.store.get(transaction_id, assignment_id, assignment_version)
        if assignment is None:
            raise AssignmentServiceError("assignment version not found")
        if assignment["state"] == "RELEASED" or assignment["state"] == "ACCEPTED":
            if assignment["release_idempotency_key"] == idempotency_key:
                return json.loads(assignment["release_event_json"])
            raise AssignmentDenied("assignment version has already been released")
        if assignment["state"] != "RISK_COVERED" or not assignment["risk_plan_digest_sha256"]:
            raise AssignmentDenied("complete approved risk coverage is required before assignment release")
        now = _utc(created_at, "created_at")
        current = datetime.now(timezone.utc)
        if abs((current - now).total_seconds()) > 300:
            raise AssignmentServiceError("release timestamp is outside the five-minute signing window")
        expiry = _utc(assignment["expires_at"], "assignment expiry")
        if expiry <= current:
            raise AssignmentDenied("assignment has expired")
        if not isinstance(transaction_token, str) or not transaction_token:
            raise AssignmentServiceError("WordPress transaction token is required")
        token_digest = sha256(transaction_token.encode("utf-8"))
        token_result = self.token_verifier(transaction_token)
        if not isinstance(token_result, dict) or token_result.get("valid") is not True:
            raise AssignmentDenied("WordPress transaction token failed signature, audience, expiry or replay verification")
        claims = token_result.get("claims")
        if not isinstance(claims, dict):
            raise AssignmentDenied("WordPress token claims are missing")
        token_scope = {
            "transaction_id": transaction_id, "assignment_id": assignment_id,
            "assignment_version": assignment_version,
            "assignee_principal": assignment["assignee_principal"],
            "compensation_terms_digest_sha256": assignment["compensation_terms_digest_sha256"],
        }
        if any(claims.get(k) != v for k, v in token_scope.items()):
            raise AssignmentDenied("WordPress token does not bind the exact assignment and compensation terms")
        transfer_required = claims.get("delegatory_required") is True
        required_document_ids = set(REQUIRED_DOCUMENT_IDS)
        if transfer_required:
            required_document_ids.add(DELEGATORY_DOCUMENT_ID)
        docs = self.document_verifier(document_bindings, required_document_ids)
        if not isinstance(docs, dict) or docs.get("valid") is not True:
            raise AssignmentDenied("published WordPress document revisions failed live verification")
        document_digest = _digest_text(docs.get("document_set_digest_sha256"), "document_set_digest_sha256")
        if claims.get("document_set_digest_sha256") != document_digest:
            raise AssignmentDenied("WordPress token and live published-document set digest differ")
        page_ids = {item.get("page_id") for item in document_bindings if isinstance(item, dict)}
        if transfer_required and DELEGATORY_DOCUMENT_ID not in page_ids:
            raise AssignmentDenied("published Delegatory document 567 is required for this transfer/collection/delivery step")
        allocation_result = self.allocation_reader(allocation_id)
        allocation, allocation_digest = self._validate_allocation(
            allocation_result, assignment=assignment, allocation_id=allocation_id,
            token_digest=token_digest, document_digest=document_digest)
        resource = f"{transaction_id}:{assignment_id}:{assignment_version}"
        if self.authorizer(caller_id=caller_id, action="ordinext.assignment.release",
            resource=resource, authorisation_id=authorisation_id,
            token_digest_sha256=token_digest, document_set_digest_sha256=document_digest,
            allocation_digest_sha256=allocation_digest,
            risk_plan_digest_sha256=assignment["risk_plan_digest_sha256"]) is not True:
            raise AssignmentDenied("ORDINTEGRA assignment-release authority denied")
        key = self.key_resolver(key_id)
        if not isinstance(key, dict) or key.get("status") != "active" or key.get("purpose") != "ordinext_assignment_release":
            raise AssignmentDenied("assignment-release key is inactive or not purpose-scoped")
        algorithm, public_pem, key_reference = key.get("algorithm"), key.get("public_key_pem"), key.get("key_reference")
        if algorithm not in ALGORITHMS or not isinstance(public_pem, bytes) or not isinstance(key_reference, str) or not key_reference:
            raise AssignmentDenied("assignment-release key metadata is invalid")
        from cryptography.hazmat.primitives import serialization
        public_key = serialization.load_pem_public_key(public_pem)
        der = public_key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        fingerprint = sha256(der)
        event_payload = {
            "schema":"ocf-ordintegra-assignment-release/1",
            "release_event_id":idempotency_key,
            "transaction_id":transaction_id,"assignment_id":assignment_id,
            "assignment_version":assignment_version,
            "assignee_principal":assignment["assignee_principal"],
            "compensation_terms_digest_sha256":assignment["compensation_terms_digest_sha256"],
            "transaction_token_digest_sha256":token_digest,
            "document_set_digest_sha256":document_digest,
            "allocation_id":allocation_id,"allocation_digest_sha256":allocation_digest,
            "risk_plan_digest_sha256":assignment["risk_plan_digest_sha256"],
            "released_at":now.isoformat().replace("+00:00","Z"),
            "expires_at":expiry.isoformat().replace("+00:00","Z"),
            "delegatory_required":transfer_required,
        }
        metadata = {
            "domain":DOMAIN.decode("ascii").strip(),"event":"assignment_released",
            "caller_id":caller_id,"resource":resource,"authorisation_id":authorisation_id,
            "key_id":key_id,"algorithm":algorithm,"public_key_fingerprint_sha256":fingerprint,
            "payload_digest_sha256":sha256(canonical_bytes(event_payload)),
            "idempotency_key":idempotency_key,
            "created_at":now.isoformat().replace("+00:00","Z"),
        }
        signing_input = DOMAIN + canonical_bytes(metadata)
        signature = self.signer.sign(key_reference, signing_input, algorithm)
        if not isinstance(signature, bytes) or not signature or self.signature_verifier(public_pem, signing_input, signature, algorithm) is not True:
            raise RuntimeError("ORDINTEGRA assignment-release signature failed independent verification")
        envelope = {
            "schema":"ocf-ordintegra-assignment-release-signature/1",
            "algorithm":algorithm,"payload_digest_sha256":metadata["payload_digest_sha256"],
            "signing_metadata":metadata,"signature_base64":base64.b64encode(signature).decode("ascii"),
            "signature_verified":True,
        }
        response = {"schema":"ocf-ordintegra-assignment-release-event/1",
            "state":"assignment_released","payload":event_payload,
            "signature_envelope":envelope,"assignment_accepted":False,
            "contract_active":False,"private_permission_active":False,"settled":False}
        response_json = json.dumps(response,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
        response_digest = sha256(response_json.encode("utf-8"))
        with self.store.transaction() as db:
            current_row = db.execute(
                "SELECT state FROM assignments WHERE transaction_id=? AND assignment_id=? AND assignment_version=?",
                (transaction_id,assignment_id,assignment_version)).fetchone()
            if current_row is None or current_row["state"] != "RISK_COVERED":
                raise AssignmentDenied("assignment changed during release; no release event was recorded")
            db.execute(
                "UPDATE assignments SET state='RELEASED',document_set_digest_sha256=?,document_bindings_json=?,allocation_id=?,"
                "allocation_digest_sha256=?,release_event_json=?,release_event_digest_sha256=?,release_idempotency_key=? "
                "WHERE transaction_id=? AND assignment_id=? AND assignment_version=?",
                (document_digest,json.dumps(document_bindings,sort_keys=True,separators=(",",":"),
                 ensure_ascii=False,allow_nan=False),allocation_id,allocation_digest,response_json,response_digest,
                 idempotency_key,transaction_id,assignment_id,assignment_version))
            self.store.append_event(db, {"event":"assignment_released","caller_id":caller_id,
                "transaction_id":transaction_id,"assignment_id":assignment_id,
                "assignment_version":assignment_version,"release_event_digest_sha256":response_digest,
                "allocation_digest_sha256":allocation_digest,"risk_plan_digest_sha256":assignment["risk_plan_digest_sha256"]})
        return response

    def accept_assignment(self, *, caller_id: str, transaction_id: str,
                          assignment_id: str, assignment_version: str,
                          acceptance_payload: dict[str, Any], acceptance_envelope: dict[str, Any]) -> dict[str, Any]:
        assignment = self.store.get(transaction_id, assignment_id, assignment_version)
        if assignment is None or assignment["state"] not in {"RELEASED","ACCEPTED"}:
            raise AssignmentDenied("only a currently released assignment version can be accepted")
        if assignment["state"] == "ACCEPTED" and assignment["acceptance_event_json"]:
            existing = json.loads(assignment["acceptance_event_json"])
            if (existing.get("payload") == acceptance_payload
                and existing.get("signature_envelope") == acceptance_envelope):
                return existing
            raise AssignmentDenied("assignment version already has a different acceptance event")
        if caller_id != assignment["assignee_principal"]:
            raise AssignmentDenied("only the exact intended assignee may accept this assignment")
        release_event = json.loads(assignment["release_event_json"])
        expected = {
            "transaction_id":transaction_id,"assignment_id":assignment_id,
            "assignment_version":assignment_version,
            "release_event_digest_sha256":assignment["release_event_digest_sha256"],
            "compensation_terms_digest_sha256":assignment["compensation_terms_digest_sha256"],
            "allocation_digest_sha256":assignment["allocation_digest_sha256"],
            "risk_plan_digest_sha256":assignment["risk_plan_digest_sha256"],
        }
        if not isinstance(acceptance_payload,dict) or any(acceptance_payload.get(k)!=v for k,v in expected.items()):
            raise AssignmentDenied("assignee acceptance does not bind the exact released assignment and terms")
        if self.acceptance_verifier(principal=caller_id,payload=acceptance_payload,
                                    envelope=acceptance_envelope) is not True:
            raise AssignmentDenied("assignee acceptance signature did not independently verify")
        accepted_at = _utc(acceptance_payload.get("accepted_at"),"accepted_at")
        if accepted_at > datetime.now(timezone.utc) or accepted_at >= _utc(assignment["expires_at"],"assignment expiry"):
            raise AssignmentDenied("acceptance time is invalid or assignment has expired")
        event = {"schema":"ocf-ordintegra-assignment-acceptance/1","state":"assignment_accepted",
            "payload":acceptance_payload,"signature_envelope":acceptance_envelope,
            "contract_active":False,"private_permission_active":False,"settled":False}
        encoded = json.dumps(event,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
        with self.store.transaction() as db:
            db.execute(
                "UPDATE assignments SET state='ACCEPTED',acceptance_event_json=?,accepted_at=? "
                "WHERE transaction_id=? AND assignment_id=? AND assignment_version=? AND state='RELEASED'",
                (encoded,accepted_at.isoformat().replace("+00:00","Z"),transaction_id,assignment_id,assignment_version))
            self.store.append_event(db, {"event":"assignment_accepted","caller_id":caller_id,
                "transaction_id":transaction_id,"assignment_id":assignment_id,
                "assignment_version":assignment_version})
        return event

    def _verify_release_event(self, event: dict[str, Any], row: dict[str, Any]) -> bool:
        try:
            if event.get("schema") != "ocf-ordintegra-assignment-release-event/1" or event.get("state") != "assignment_released":
                return False
            payload = event.get("payload")
            envelope = event.get("signature_envelope")
            metadata = envelope.get("signing_metadata") if isinstance(envelope, dict) else None
            if not isinstance(payload, dict) or not isinstance(envelope, dict) or not isinstance(metadata, dict):
                return False
            if envelope.get("schema") != "ocf-ordintegra-assignment-release-signature/1" or envelope.get("signature_verified") is not True:
                return False
            if metadata.get("domain") != DOMAIN.decode("ascii").strip():
                return False
            if envelope.get("payload_digest_sha256") != sha256(canonical_bytes(payload)):
                return False
            if metadata.get("payload_digest_sha256") != sha256(canonical_bytes(payload)):
                return False
            expected = {
                "transaction_id": row["transaction_id"],
                "assignment_id": row["assignment_id"],
                "assignment_version": row["assignment_version"],
                "assignee_principal": row["assignee_principal"],
                "compensation_terms_digest_sha256": row["compensation_terms_digest_sha256"],
                "allocation_id": row["allocation_id"],
                "allocation_digest_sha256": row["allocation_digest_sha256"],
                "risk_plan_digest_sha256": row["risk_plan_digest_sha256"],
                "document_set_digest_sha256": row["document_set_digest_sha256"],
            }
            if any(payload.get(k) != v for k, v in expected.items()):
                return False
            key_id = metadata.get("key_id")
            key = self.key_resolver(key_id)
            if not isinstance(key, dict) or key.get("status") != "active" or key.get("purpose") != "ordinext_assignment_release":
                return False
            public_pem = key.get("public_key_pem")
            algorithm = envelope.get("algorithm")
            if not isinstance(public_pem, bytes) or algorithm != metadata.get("algorithm"):
                return False
            from cryptography.hazmat.primitives import serialization
            public_key = serialization.load_pem_public_key(public_pem)
            der = public_key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
            if sha256(der) != metadata.get("public_key_fingerprint_sha256"):
                return False
            signature = base64.b64decode(envelope["signature_base64"], validate=True)
            signing_input = DOMAIN + canonical_bytes(metadata)
            return self.signature_verifier(public_pem, signing_input, signature, algorithm) is True
        except Exception:
            return False

    def assignment_state(self, *, transaction_id: str, assignment_id: str,
                         assignment_version: str) -> dict[str, Any]:
        row = self.store.get(transaction_id, assignment_id, assignment_version)
        if row is None:
            raise AssignmentServiceError("assignment version not found")
        released_in_ledger = row["state"] in {"RELEASED","ACCEPTED"}
        risk_valid = False
        documents_current = False
        allocation_current = False
        release_signature_valid = False
        acceptance_valid = False
        audit_chain_valid = self.verify_audit()[0]
        now = datetime.now(timezone.utc)
        assignment_expired = _utc(row["expires_at"], "assignment expiry") <= now
        if row["risk_plan_json"] and row["risk_plan_digest_sha256"]:
            try:
                plan = json.loads(row["risk_plan_json"])
                risk_valid = (_verify_risk_plan(plan, assignment_id, assignment_version,
                    self.risk_approval_verifier) == row["risk_plan_digest_sha256"])
            except Exception:
                risk_valid = False
        release_payload = {}
        release_event = None
        allocation_record = {}
        if released_in_ledger:
            try:
                bindings = json.loads(row["document_bindings_json"] or "[]")
                release_event = json.loads(row["release_event_json"])
                release_payload = release_event["payload"]
                required_ids = set(REQUIRED_DOCUMENT_IDS)
                if release_payload.get("delegatory_required") is True:
                    required_ids.add(DELEGATORY_DOCUMENT_ID)
                current_docs = self.document_verifier(bindings, required_ids)
                documents_current = (isinstance(current_docs, dict)
                    and current_docs.get("valid") is True
                    and current_docs.get("document_set_digest_sha256") == row["document_set_digest_sha256"])
                release_signature_valid = (
                    sha256(json.dumps(release_event,sort_keys=True,separators=(",",":"),
                        ensure_ascii=False,allow_nan=False).encode("utf-8")) == row["release_event_digest_sha256"]
                    and self._verify_release_event(release_event, row)
                )
            except Exception:
                documents_current = False
                release_signature_valid = False
            try:
                token_digest = release_payload["transaction_token_digest_sha256"]
                allocation_result = self.allocation_reader(row["allocation_id"])
                allocation_record, current_allocation_digest = self._validate_allocation(
                    allocation_result, assignment=row, allocation_id=row["allocation_id"],
                    token_digest=token_digest, document_digest=row["document_set_digest_sha256"])
                allocation_current = current_allocation_digest == row["allocation_digest_sha256"]
            except Exception:
                allocation_current = False
            if row["state"] == "ACCEPTED" and row["acceptance_event_json"]:
                try:
                    acceptance_event = json.loads(row["acceptance_event_json"])
                    acceptance_valid = (
                        acceptance_event.get("state") == "assignment_accepted"
                        and self.acceptance_verifier(
                            principal=row["assignee_principal"],
                            payload=acceptance_event.get("payload"),
                            envelope=acceptance_event.get("signature_envelope"),
                        ) is True
                    )
                except Exception:
                    acceptance_valid = False
        release_valid = (released_in_ledger and not assignment_expired and risk_valid
            and documents_current and allocation_current and release_signature_valid and audit_chain_valid)
        effective_state = ("EXPIRED" if assignment_expired else
            (row["state"] if release_valid or not released_in_ledger else "SUSPENDED"))
        return {
            "transaction_id":transaction_id,"assignment_id":assignment_id,
            "assignment_version":assignment_version,"state":effective_state,
            "deposition_allocated":allocation_current,
            "risk_coverage_complete":risk_valid,
            "document_set_current":documents_current,
            "release_signature_valid":release_signature_valid,
            "audit_chain_valid":audit_chain_valid,
            "assignment_released":release_valid,
            "assignment_accepted":row["state"]=="ACCEPTED" and release_valid and acceptance_valid,
            "acceptance_signature_valid":acceptance_valid,
            "contract_active":False,"private_permission_active":False,"settled":False,
            "contract_expires_at":None,
            "transaction_token_digest_sha256":release_payload.get("transaction_token_digest_sha256"),
            "allocation_id":row["allocation_id"],
            "allocation_digest_sha256":row["allocation_digest_sha256"],
            "risk_plan_digest_sha256":row["risk_plan_digest_sha256"],
            "document_set_digest_sha256":row["document_set_digest_sha256"],
            "designation":allocation_record.get("designation"),
            "asset_id":allocation_record.get("asset_code"),
            "recipient_reference":allocation_record.get("recipient_ref"),
            "compensation_terms_digest_sha256":row["compensation_terms_digest_sha256"],
            "assignee_principal":row["assignee_principal"],
            "expires_at":row["expires_at"],
            "release_event_digest_sha256":row["release_event_digest_sha256"],
            "release_event":release_event,
            "acceptance_event":json.loads(row["acceptance_event_json"]) if row["acceptance_event_json"] else None,
        }

    def verify_audit(self) -> tuple[bool, int]:
        with self.store.connect() as db:
            rows = db.execute("SELECT event_json,previous_hash,event_hash FROM assignment_audit ORDER BY sequence").fetchall()
        previous = GENESIS
        for index,row in enumerate(rows,1):
            try:
                event=json.loads(row["event_json"])
                expected=sha256(canonical_bytes(event))
            except (ValueError,TypeError):
                return False,index
            if row["previous_hash"]!=previous or event.get("previous_hash")!=previous or expected!=row["event_hash"]:
                return False,index
            previous=row["event_hash"]
        return True,len(rows)
