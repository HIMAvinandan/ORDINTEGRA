"""Production-oriented, fail-closed adapters for WordPress and Foundation.

Secrets are supplied at construction time from a secret manager. This module
never logs bearer tokens, transaction tokens, private keys or client-key bytes.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
import ssl
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import HTTPSHandler, HTTPRedirectHandler, Request, build_opener

from .assignment_release import AssignmentServiceError, canonical_bytes, sha256

WORDPRESS_PAGE_PERMALINKS = {
    662: "https://publinc.wordpress.com/transaction-initiation-token/",
    162: "https://publinc.wordpress.com/the-imperial-unification/oath/",
    331: "https://publinc.wordpress.com/witness/",
    1079: "https://publinc.wordpress.com/memorandum-of-due-point/",
    337: "https://publinc.wordpress.com/deposition/",
    566: "https://publinc.wordpress.com/the-imperial-unification-ordinal-report/",
    569: "https://publinc.wordpress.com/the-imperial-unification-ordinal-report/report-format/",
    567: "https://publinc.wordpress.com/the-imperial-unification-ordinal-report/report-format/delegatory/",
    728: "https://publinc.wordpress.com/the-imperial-unification/the-imperial-unification-standard-initiative-individual-step-ordinal/",
    426: "https://publinc.wordpress.com/the-imperial-unification/the-imperial-unification-ordinal-courtesy/",
    429: "https://publinc.wordpress.com/the-imperial-unification/the-imperial-unification-ordinal-courtesy/initial-courtesy/",
    431: "https://publinc.wordpress.com/the-imperial-unification/the-imperial-unification-ordinal-courtesy/evidential-courtesy/",
    330: "https://publinc.wordpress.com/state-of-due-liability/",
    85: "https://publinc.wordpress.com/pub/",
    767: "https://publinc.wordpress.com/",
}
WORDPRESS_SITE = "https://publinc.wordpress.com"
MANDATORY_DOCUMENT_IDS = frozenset({662, 162, 331, 1079, 337, 566, 569})
CONTEXT_DOCUMENT_IDS = frozenset({728, 426, 429, 431, 330, 85, 767})
DEFAULT_DOCUMENT_BINDING_IDS = MANDATORY_DOCUMENT_IDS | CONTEXT_DOCUMENT_IDS
ALLOCATION_DOMAIN = b"OCF-ASSIGNMENT-BOUND-PAYABLE-ALLOCATION-AUTH/1\n"


class AdapterUnavailable(RuntimeError):
    """A remote authority or evidence source could not be safely verified."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        return None


def _b64url_decode(value: str) -> bytes:
    if not isinstance(value, str):
        raise ValueError("JWT segment must be text")
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _json_segment(value: str) -> dict[str, Any]:
    result = json.loads(_b64url_decode(value).decode("utf-8"))
    if not isinstance(result, dict):
        raise ValueError("JWT segment must decode to an object")
    return result


def _verify_detached(public_key_pem: bytes, data: bytes, signature: bytes, algorithm: str) -> bool:
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, ed25519, padding, rsa
        key = serialization.load_pem_public_key(public_key_pem)
        if algorithm == "ed25519" and isinstance(key, ed25519.Ed25519PublicKey):
            key.verify(signature, data)
        elif algorithm == "rsa-pss-sha256" and isinstance(key, rsa.RSAPublicKey):
            digest = hashes.SHA256()
            key.verify(signature, data, padding.PSS(
                mgf=padding.MGF1(digest), salt_length=digest.digest_size), digest)
        elif (algorithm in {"ecdsa-sha256", "ecdsa-secp256k1-sha256"}
              and isinstance(key, ec.EllipticCurvePublicKey)
              and key.curve.name == ("secp256k1" if algorithm == "ecdsa-secp256k1-sha256" else "secp256r1")):
            key.verify(signature, data, ec.ECDSA(hashes.SHA256()))
        else:
            return False
    except ImportError as exc:
        raise AdapterUnavailable("cryptographic verification dependency is unavailable") from exc
    except (InvalidSignature, ValueError, TypeError):
        return False
    return True


class FoundationAllocationClient:
    """mTLS readback client that independently verifies Foundation's Debugs signature."""

    def __init__(self, base_url: str, *, client_certificate: str,
                 client_private_key: str, trusted_ca_file: str,
                 public_key_resolver: Callable[[str], dict[str, Any]],
                 timeout_seconds: float = 10.0, transport: Callable[[str], dict[str, Any]] | None = None):
        parsed = urlparse(base_url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Foundation URL must be HTTPS and contain no credentials")
        if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
            raise ValueError("Foundation URL must be an origin without path, query or fragment")
        if not 1 <= timeout_seconds <= 30 or not callable(public_key_resolver):
            raise ValueError("timeout and allocation public-key resolver are required")
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.public_key_resolver = public_key_resolver
        self.transport = transport
        if transport is None:
            context = ssl.create_default_context(cafile=trusted_ca_file)
            context.load_cert_chain(certfile=client_certificate, keyfile=client_private_key)
            self.opener = build_opener(HTTPSHandler(context=context), _NoRedirect())

    def __call__(self, allocation_id: str) -> dict[str, Any]:
        if not isinstance(allocation_id, str) or not allocation_id.strip():
            raise ValueError("allocation_id is required")
        if self.transport is not None:
            result = self.transport(allocation_id)
        else:
            url = self.base_url + "/v2/allocations/" + quote(allocation_id, safe="")
            request = Request(url, headers={"Accept": "application/json"}, method="GET")
            try:
                with self.opener.open(request, timeout=self.timeout_seconds) as response:
                    raw = response.read(1_048_577)
                if len(raw) > 1_048_576:
                    raise AdapterUnavailable("Foundation allocation readback exceeded the response limit")
                result = json.loads(raw.decode("utf-8"))
            except HTTPError as exc:
                raise AdapterUnavailable(f"Foundation allocation readback returned HTTP {exc.code}") from None
            except (URLError, TimeoutError, ssl.SSLError):
                raise AdapterUnavailable("Foundation allocation service is unavailable") from None
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise AdapterUnavailable("Foundation returned invalid allocation readback JSON") from None
        if not isinstance(result, dict):
            raise AdapterUnavailable("Foundation allocation readback is malformed")
        if result.get("payment_executed") is not False or result.get("funds_transferred") is not False:
            raise AdapterUnavailable("Foundation readback reports prohibited payment or transfer side effects")
        allocation = result.get("allocation")
        if not isinstance(allocation, dict) or allocation.get("allocation_id") != allocation_id:
            raise AdapterUnavailable("Foundation readback does not match the requested allocation")
        if result.get("allocation_digest_sha256") != sha256(canonical_bytes(allocation)):
            raise AdapterUnavailable("Foundation allocation digest does not verify")
        if allocation.get("authorization_ref") != result.get("authorization_ref"):
            raise AdapterUnavailable("Foundation allocation authorization reference does not match")
        authorization = result.get("authorization")
        if not isinstance(authorization, dict):
            raise AdapterUnavailable("Foundation did not persist the Debugs authorization envelope")
        authorization_json = json.dumps(authorization, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False)
        if sha256(authorization_json.encode("utf-8")) != result.get("authorization_ref"):
            raise AdapterUnavailable("Foundation authorization reference digest does not verify")
        if self.verify_allocation(result) is not True:
            raise AdapterUnavailable("Debugs allocation signature failed independent verification")
        return result

    def verify_allocation(self, result: dict[str, Any]) -> bool:
        try:
            authorization = result["authorization"]
            payload = authorization["payload"]
            envelope = authorization["signature_envelope"]
            metadata = envelope["signing_metadata"]
            if (authorization.get("schema") != "ocf-assignment-bound-payable-allocation-response/1"
                or authorization.get("allocation_authorized") is not True
                or authorization.get("payment_executed") is not False
                or authorization.get("funds_transferred") is not False
                or envelope.get("schema") != "ocf-assignment-bound-payable-allocation-signature/1"
                or envelope.get("signature_verified") is not True
                or metadata.get("domain") != ALLOCATION_DOMAIN.decode("ascii").strip()
                or metadata.get("algorithm") != envelope.get("algorithm")):
                return False
            payload_digest = sha256(canonical_bytes(payload))
            if envelope.get("payload_digest_sha256") != payload_digest or metadata.get("payload_digest_sha256") != payload_digest:
                return False
            key_id = metadata.get("key_id")
            key = self.public_key_resolver(key_id)
            if (not isinstance(key, dict) or key.get("status") != "active"
                or key.get("purpose") != "payable_allocation"
                or key.get("algorithm") != envelope.get("algorithm")):
                return False
            public_pem = key.get("public_key_pem")
            if not isinstance(public_pem, bytes):
                return False
            from cryptography.hazmat.primitives import serialization
            public_key = serialization.load_pem_public_key(public_pem)
            der = public_key.public_bytes(serialization.Encoding.DER,
                serialization.PublicFormat.SubjectPublicKeyInfo)
            if sha256(der) != metadata.get("public_key_fingerprint_sha256"):
                return False
            signature = base64.b64decode(envelope["signature_base64"], validate=True)
            signing_input = ALLOCATION_DOMAIN + canonical_bytes(metadata)
            return _verify_detached(public_pem, signing_input, signature, str(envelope["algorithm"]))
        except (KeyError, TypeError, ValueError, AdapterUnavailable):
            return False


class WordPressPublishedDocumentVerifier:
    """Pins the current published revisions of the authoritative WordPress pages."""

    def __init__(self, *, bearer_token: str, site_url: str = WORDPRESS_SITE,
                 timeout_seconds: float = 10.0,
                 page_fetcher: Callable[[int], dict[str, Any]] | None = None):
        parsed = urlparse(site_url)
        if parsed.scheme != "https" or parsed.netloc != "publinc.wordpress.com" or parsed.path not in ("", "/"):
            raise ValueError("WordPress source must be the canonical HTTPS Ordinal Pub site")
        if not isinstance(bearer_token, str) or not bearer_token.strip():
            raise ValueError("WordPress read-only API bearer token is required")
        if not 1 <= timeout_seconds <= 30:
            raise ValueError("WordPress timeout must be between 1 and 30 seconds")
        self.site_url = site_url.rstrip("/")
        self.bearer_token = bearer_token
        self.timeout_seconds = timeout_seconds
        self.page_fetcher = page_fetcher
        self.opener = build_opener(_NoRedirect())

    def _fetch_page(self, page_id: int) -> dict[str, Any]:
        url = f"{self.site_url}/wp-json/wp/v2/pages/{page_id}?context=edit&_fields=id,status,link,modified,content"
        request = Request(url, headers={"Authorization":f"Bearer {self.bearer_token}",
            "Accept":"application/json"}, method="GET")
        try:
            with self.opener.open(request, timeout=self.timeout_seconds) as response:
                raw = response.read(2_097_153)
            if len(raw) > 2_097_152:
                raise AdapterUnavailable("WordPress page response exceeded the size limit")
            page = json.loads(raw.decode("utf-8"))
        except HTTPError as exc:
            raise AdapterUnavailable(f"WordPress page {page_id} returned HTTP {exc.code}") from None
        except (URLError, TimeoutError, ssl.SSLError):
            raise AdapterUnavailable(f"WordPress page {page_id} is unavailable") from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise AdapterUnavailable(f"WordPress page {page_id} returned invalid JSON") from None
        if not isinstance(page, dict):
            raise AdapterUnavailable(f"WordPress page {page_id} response is malformed")
        return page

    def _revision(self, page_id: int) -> dict[str, Any]:
        page = self.page_fetcher(page_id) if self.page_fetcher else self._fetch_page(page_id)
        if page.get("id") != page_id or page.get("status") != "publish":
            raise AdapterUnavailable(f"WordPress page {page_id} is not currently published")
        permalink = WORDPRESS_PAGE_PERMALINKS.get(page_id)
        if not permalink or page.get("link") != permalink:
            raise AdapterUnavailable(f"WordPress page {page_id} permalink does not match the canonical register")
        modified = page.get("modified")
        if not isinstance(modified, str) or not modified:
            raise AdapterUnavailable(f"WordPress page {page_id} has no revision timestamp")
        content = page.get("content")
        raw = content.get("raw") if isinstance(content, dict) else None
        if not isinstance(raw, str):
            raise AdapterUnavailable(f"WordPress page {page_id} raw revision content is unavailable")
        content_digest = sha256(raw.encode("utf-8"))
        return {"site_url":self.site_url,"page_id":page_id,"status":"publish",
            "permalink":permalink,"modified":modified,"content_digest_sha256":content_digest}

    def capture_current_bindings(self, page_ids: set[int]) -> list[dict[str, Any]]:
        if not page_ids or not page_ids.issubset(set(WORDPRESS_PAGE_PERMALINKS)):
            raise ValueError("requested WordPress page IDs are not in the published source register")
        return [self._revision(page_id) for page_id in sorted(page_ids)]

    def __call__(self, bindings: list[dict[str, Any]], required_page_ids: set[int]) -> dict[str, Any]:
        try:
            if not isinstance(bindings, list) or not required_page_ids:
                return {"valid":False}
            received = {}
            for item in bindings:
                if not isinstance(item, dict) or isinstance(item.get("page_id"), bool):
                    return {"valid":False}
                page_id = item.get("page_id")
                if page_id in received:
                    return {"valid":False}
                received[page_id] = item
            if not required_page_ids.issubset(received) or not set(received).issubset(set(WORDPRESS_PAGE_PERMALINKS)):
                return {"valid":False}
            current = self.capture_current_bindings(set(received))
            for revision in current:
                if received[revision["page_id"]] != revision:
                    return {"valid":False}
            digest = sha256(canonical_bytes({"site_url":self.site_url,"revisions":current}))
            return {"valid":True,"document_set_digest_sha256":digest,"sources":current}
        except (AdapterUnavailable, ValueError, TypeError):
            return {"valid":False}


class WordPressTokenNonceStore:
    """One-time JWT jti store; nonce consumption is atomic and append-only."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        path = Path(self.database)
        path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE IF NOT EXISTS consumed_tokens (jti TEXT PRIMARY KEY, expires_at INTEGER NOT NULL, consumed_at TEXT NOT NULL)")
        try:
            import os
            os.chmod(self.database, 0o600)
        except OSError:
            pass

    def consume(self, jti: str, expires_at: int) -> bool:
        try:
            with sqlite3.connect(self.database, timeout=10, isolation_level=None) as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("DELETE FROM consumed_tokens WHERE expires_at < ?", (int(datetime.now(timezone.utc).timestamp()),))
                db.execute("INSERT INTO consumed_tokens(jti,expires_at,consumed_at) VALUES(?,?,?)",
                    (jti, expires_at, datetime.now(timezone.utc).isoformat()))
                db.commit()
            return True
        except sqlite3.IntegrityError:
            return False


class WordPressTransactionTokenVerifier:
    """Optional one-time JWS verifier for a separately specified issuer.

    The published WordPress page 662 defines the Transaction Initiation Token
    as a monetary TrT deposit/qualification term. It does not expose a JWT
    issuance endpoint. Do not wire this adapter to page 662 unless a separate
    cryptographic issuer is explicitly provisioned and documented.
    """

    def __init__(self, *, issuer: str, audience: str,
                 public_key_resolver: Callable[[str], dict[str, Any]],
                 nonce_store: WordPressTokenNonceStore,
                 max_lifetime_seconds: int = 900,
                 clock: Callable[[], int] | None = None):
        if not issuer or not audience or not callable(public_key_resolver):
            raise ValueError("WordPress token issuer, audience and public-key resolver are required")
        if not 30 <= max_lifetime_seconds <= 3600:
            raise ValueError("token lifetime ceiling must be between 30 and 3600 seconds")
        self.issuer, self.audience = issuer, audience
        self.public_key_resolver, self.nonce_store = public_key_resolver, nonce_store
        self.max_lifetime_seconds = max_lifetime_seconds
        self.clock = clock or (lambda: int(datetime.now(timezone.utc).timestamp()))

    def __call__(self, token: str) -> dict[str, Any]:
        try:
            if not isinstance(token, str) or len(token) > 16_384:
                return {"valid":False}
            parts = token.split(".")
            if len(parts) != 3:
                return {"valid":False}
            header, claims = _json_segment(parts[0]), _json_segment(parts[1])
            algorithm, key_id = header.get("alg"), header.get("kid")
            if algorithm not in {"EdDSA","RS256","ES256"} or not isinstance(key_id,str) or not key_id:
                return {"valid":False}
            key = self.public_key_resolver(key_id)
            if not isinstance(key,dict) or key.get("status")!="active" or key.get("purpose")!="wordpress_transaction_token":
                return {"valid":False}
            if key.get("algorithm") != algorithm or not isinstance(key.get("public_key_pem"),bytes):
                return {"valid":False}
            signed = (parts[0]+"."+parts[1]).encode("ascii")
            signature = _b64url_decode(parts[2])
            public = key["public_key_pem"]
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import ec, ed25519, padding, rsa
            from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
            public_key = serialization.load_pem_public_key(public)
            if algorithm == "EdDSA" and isinstance(public_key,ed25519.Ed25519PublicKey):
                public_key.verify(signature,signed)
            elif algorithm == "RS256" and isinstance(public_key,rsa.RSAPublicKey):
                public_key.verify(signature,signed,padding.PKCS1v15(),hashes.SHA256())
            elif algorithm == "ES256" and isinstance(public_key,ec.EllipticCurvePublicKey):
                if len(signature)!=64:
                    return {"valid":False}
                der=encode_dss_signature(int.from_bytes(signature[:32],"big"),
                    int.from_bytes(signature[32:],"big"))
                public_key.verify(der,signed,ec.ECDSA(hashes.SHA256()))
            else:
                return {"valid":False}
            now=self.clock()
            exp,iat,nbf=claims.get("exp"),claims.get("iat"),claims.get("nbf",claims.get("iat"))
            if (claims.get("iss")!=self.issuer or self.audience not in (
                claims.get("aud") if isinstance(claims.get("aud"),list) else [claims.get("aud")])
                or any(isinstance(v,bool) or not isinstance(v,int) for v in (exp,iat,nbf))
                or exp<=now or nbf>now or iat>now or exp-iat>self.max_lifetime_seconds
                or iat>now+30):
                return {"valid":False}
            if exp<=iat:
                return {"valid":False}
            jti=claims.get("jti")
            required=("transaction_id","assignment_id","assignment_version","assignee_principal",
                "compensation_terms_digest_sha256","document_set_digest_sha256")
            if not isinstance(jti,str) or not jti:
                return {"valid":False}
            if any(not isinstance(claims.get(k),str) or not claims[k].strip() for k in required):
                return {"valid":False}
            for field in ("compensation_terms_digest_sha256","document_set_digest_sha256"):
                value=claims[field]
                if len(value)!=64 or any(ch not in "0123456789abcdef" for ch in value):
                    return {"valid":False}
            if not isinstance(claims.get("delegatory_required"),bool):
                return {"valid":False}
            if not self.nonce_store.consume(jti,exp):
                return {"valid":False}
            return {"valid":True,"claims":claims}
        except Exception:
            return {"valid":False}
