import base64
import hashlib
import json
import time
from datetime import datetime, timezone

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ordintegra.adapters import (
    ALLOCATION_DOMAIN, FoundationAllocationClient, WordPressPublishedDocumentVerifier,
    WordPressTokenNonceStore, WordPressTransactionTokenVerifier,
)
from ordintegra.assignment_release import canonical_bytes, sha256


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def test_wordpress_document_verifier_pins_published_page_revisions():
    pages={}
    for page_id,link in {
        662:"https://publinc.wordpress.com/transaction-initiation-token/",
        162:"https://publinc.wordpress.com/the-imperial-unification/oath/",
        331:"https://publinc.wordpress.com/witness/",
        1079:"https://publinc.wordpress.com/memorandum-of-due-point/",
        337:"https://publinc.wordpress.com/deposition/",
        566:"https://publinc.wordpress.com/the-imperial-unification-ordinal-report/",
        569:"https://publinc.wordpress.com/the-imperial-unification-ordinal-report/report-format/",
    }.items():
        pages[page_id]={"id":page_id,"status":"publish","link":link,
            "modified":"2026-12-27T10:00:00","content":{"raw":f"published page {page_id}"}}
    verifier=WordPressPublishedDocumentVerifier(bearer_token="read-only-token",
        page_fetcher=lambda page_id:pages[page_id])
    bindings=verifier.capture_current_bindings(set(pages))
    result=verifier(bindings,set(pages))
    assert result["valid"] is True
    assert len(result["document_set_digest_sha256"])==64
    pages[569]["modified"]="2026-12-28T10:00:00"
    assert verifier(bindings,set(pages))["valid"] is False


def test_foundation_readback_independently_verifies_debugs_signature():
    private=Ed25519PrivateKey.generate()
    public_pem=private.public_key().public_bytes(serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo)
    payload={"schema":"ocf-assignment-bound-payable-allocation-authorization/1",
        "allocation_id":"a1","assignment_id":"x1"}
    payload_digest=sha256(canonical_bytes(payload))
    from cryptography.hazmat.primitives import serialization as ser
    public=ser.load_pem_public_key(public_pem)
    der=public.public_bytes(ser.Encoding.DER,ser.PublicFormat.SubjectPublicKeyInfo)
    metadata={"domain":"OCF-ASSIGNMENT-BOUND-PAYABLE-ALLOCATION-AUTH/1",
        "key_id":"debugs-allocation-key","algorithm":"ed25519",
        "public_key_fingerprint_sha256":sha256(der),"payload_digest_sha256":payload_digest}
    signature=private.sign(ALLOCATION_DOMAIN+canonical_bytes(metadata))
    authorization={"schema":"ocf-assignment-bound-payable-allocation-response/1",
        "allocation_authorized":True,"payment_executed":False,"funds_transferred":False,
        "payload":payload,"signature_envelope":{
            "schema":"ocf-assignment-bound-payable-allocation-signature/1",
            "algorithm":"ed25519","signature_verified":True,"payload_digest_sha256":payload_digest,
            "signing_metadata":metadata,"signature_base64":base64.b64encode(signature).decode()}}
    allocation={"allocation_id":"a1","authorization_ref":sha256(
        json.dumps(authorization,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode())}
    response={"allocation":allocation,"allocation_digest_sha256":sha256(canonical_bytes(allocation)),
        "authorization":authorization,"authorization_ref":allocation["authorization_ref"],
        "payment_executed":False,"funds_transferred":False}
    client=FoundationAllocationClient("https://foundation.example",client_certificate="cert",
        client_private_key="key",trusted_ca_file="ca",
        public_key_resolver=lambda kid:{"status":"active","purpose":"payable_allocation",
            "algorithm":"ed25519","public_key_pem":public_pem},
        transport=lambda allocation_id:response)
    assert client("a1")["allocation"]["allocation_id"]=="a1"
    authorization["payload"]["assignment_id"]="tampered"
    assert client.verify_allocation(response) is False


def test_wordpress_transaction_token_is_signed_time_bounded_and_one_time(tmp_path):
    private=Ed25519PrivateKey.generate()
    public_pem=private.public_key().public_bytes(serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo)
    now=int(time.time())
    header=b64url(json.dumps({"alg":"EdDSA","kid":"wp-token-key"},separators=(",",":")).encode())
    claims={"iss":"https://publinc.wordpress.com","aud":"ordintegra-assignment-release",
        "iat":now,"nbf":now-1,"exp":now+300,"jti":"token-nonce-1",
        "transaction_id":"txn-1","assignment_id":"assignment-1","assignment_version":"v1",
        "assignee_principal":"assignee:1","compensation_terms_digest_sha256":"a"*64,
        "document_set_digest_sha256":"b"*64,"delegatory_required":False}
    payload=b64url(json.dumps(claims,separators=(",",":")).encode())
    signing_input=(header+"."+payload).encode()
    token=header+"."+payload+"."+b64url(private.sign(signing_input))
    verifier=WordPressTransactionTokenVerifier(issuer="https://publinc.wordpress.com",
        audience="ordintegra-assignment-release",
        public_key_resolver=lambda kid:{"status":"active","purpose":"wordpress_transaction_token",
            "algorithm":"EdDSA","public_key_pem":public_pem},
        nonce_store=WordPressTokenNonceStore(tmp_path/"nonces.sqlite"),
        clock=lambda:now)
    assert verifier(token)["valid"] is True
    assert verifier(token)["valid"] is False
