"""Authenticated FastAPI boundary for the ORDINTEGRA assignment authority."""
from __future__ import annotations

from typing import Callable
from fastapi import FastAPI, HTTPException, Request

from .assignment_release import (
    AssignmentDenied, AssignmentReleaseService, AssignmentServiceError,
)


def create_assignment_app(
    *,
    service: AssignmentReleaseService | None,
    principal_resolver: Callable[[Request], str],
    admin_principal: str = "ordintegra-admin",
    risk_principal: str = "ordintegra-risk-reviewer",
    release_principal: str = "ordintegra-release-authority",
    state_read_principals: tuple[str, ...] = (
        "ordintegra-service", "debugs-service", "omi-service",
    ),
) -> FastAPI:
    if not callable(principal_resolver) or not all(
        isinstance(value, str) and value.strip()
        for value in (admin_principal, risk_principal, release_principal, *state_read_principals)
    ):
        raise ValueError("trusted workload principal configuration is required")
    app = FastAPI(title="ORDINTEGRA assignment authority", version="0.1.0",
                  docs_url=None, redoc_url=None)

    def require(request: Request, allowed: set[str]) -> str:
        try:
            principal = principal_resolver(request)
        except Exception as exc:
            raise HTTPException(status_code=401, detail="authenticated workload identity required") from exc
        if principal not in allowed:
            raise HTTPException(status_code=403, detail="workload principal is not authorised for this assignment operation")
        return principal

    @app.get("/health/ready")
    async def ready():
        return {
            "status": "ready" if service is not None else "degraded",
            "component": "ordintegra-assignment-authority",
            "assignment_release_enabled": service is not None,
            "payment_execution_enabled": False,
            "settlement_enabled": False,
        }

    @app.post("/v1/assignments")
    async def register_assignment(request: Request):
        if service is None:
            raise HTTPException(status_code=503, detail="ORDINTEGRA assignment authority is not configured")
        principal = require(request, {admin_principal})
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail="invalid JSON body") from exc
        required = {"transaction_id","assignment_id","assignment_version","assignee_principal",
                    "compensation_terms_digest_sha256","expires_at","authorisation_id"}
        if not isinstance(body, dict) or set(body) != required:
            raise HTTPException(status_code=422, detail="assignment registration fields are missing or unsupported")
        try:
            return service.register_assignment(caller_id=principal, **body)
        except AssignmentDenied as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (AssignmentServiceError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/v1/assignments/{transaction_id}/{assignment_id}/{assignment_version}/risk-coverage")
    async def record_risk_coverage(transaction_id: str, assignment_id: str,
                                   assignment_version: str, request: Request):
        if service is None:
            raise HTTPException(status_code=503, detail="ORDINTEGRA assignment authority is not configured")
        principal = require(request, {risk_principal, admin_principal})
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail="invalid JSON body") from exc
        if not isinstance(body, dict) or set(body) != {"risk_plan","authorisation_id"}:
            raise HTTPException(status_code=422, detail="risk plan and authorisation fields are required")
        try:
            return service.record_risk_coverage(caller_id=principal,
                transaction_id=transaction_id, assignment_id=assignment_id,
                assignment_version=assignment_version, **body)
        except AssignmentDenied as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (AssignmentServiceError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/v1/assignments/{transaction_id}/{assignment_id}/{assignment_version}/release")
    async def release_assignment(transaction_id: str, assignment_id: str,
                                 assignment_version: str, request: Request):
        if service is None:
            raise HTTPException(status_code=503, detail="ORDINTEGRA assignment authority is not configured")
        principal = require(request, {release_principal})
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail="invalid JSON body") from exc
        required = {"transaction_token","document_bindings","allocation_id","key_id",
                    "authorisation_id","idempotency_key","created_at"}
        if not isinstance(body, dict) or set(body) != required or not isinstance(body.get("document_bindings"), list):
            raise HTTPException(status_code=422, detail="release request fields are missing or unsupported")
        try:
            return service.release_assignment(caller_id=principal,
                transaction_id=transaction_id, assignment_id=assignment_id,
                assignment_version=assignment_version, **body)
        except AssignmentDenied as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (AssignmentServiceError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except RuntimeError:
            raise HTTPException(status_code=503, detail="ORDINTEGRA release signing or verification is unavailable") from None

    @app.post("/v1/assignments/{transaction_id}/{assignment_id}/{assignment_version}/accept")
    async def accept_assignment(transaction_id: str, assignment_id: str,
                                assignment_version: str, request: Request):
        if service is None:
            raise HTTPException(status_code=503, detail="ORDINTEGRA assignment authority is not configured")
        try:
            principal = principal_resolver(request)
        except Exception as exc:
            raise HTTPException(status_code=401, detail="authenticated assignee workload identity required") from exc
        if not isinstance(principal, str) or not principal.strip():
            raise HTTPException(status_code=401, detail="authenticated assignee workload identity required")
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail="invalid JSON body") from exc
        if not isinstance(body, dict) or set(body) != {"acceptance_payload","acceptance_envelope"}:
            raise HTTPException(status_code=422, detail="signed acceptance payload and envelope are required")
        if not isinstance(body["acceptance_payload"], dict) or not isinstance(body["acceptance_envelope"], dict):
            raise HTTPException(status_code=422, detail="acceptance payload and envelope must be objects")
        try:
            return service.accept_assignment(caller_id=principal,
                transaction_id=transaction_id, assignment_id=assignment_id,
                assignment_version=assignment_version, **body)
        except AssignmentDenied as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (AssignmentServiceError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.get("/v1/assignments/{transaction_id}/{assignment_id}/{assignment_version}/state")
    async def assignment_state(transaction_id: str, assignment_id: str,
                               assignment_version: str, request: Request):
        if service is None:
            raise HTTPException(status_code=503, detail="ORDINTEGRA assignment authority is not configured")
        require(request, set(state_read_principals))
        try:
            return service.assignment_state(transaction_id=transaction_id,
                assignment_id=assignment_id, assignment_version=assignment_version)
        except AssignmentServiceError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return app
