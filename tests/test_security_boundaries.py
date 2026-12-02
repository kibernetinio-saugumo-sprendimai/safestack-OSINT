import json
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from core_control.context import Context
from core_control.policy import Policy
from core_control.registry import build_default_registry
from core_control.reporting.signing import Signer
from core_control.result import Result
from core_control.risk import RiskEngine
from modules.tls_info.module import TLSInfoModule
from modules.whois_rdap.module import WhoisRDAPModule
from verify_signature import verify


class FakeResponse:
    def __init__(self, *, status=200, location=None, payload=None):
        self.status = status
        self.status_code = status
        self.headers = {"Location": location} if location else {}
        self._payload = payload or {}
        self.read_amounts = []
        self.is_redirect = status in (301, 302, 303, 307, 308)
        self.is_permanent_redirect = status in (301, 308)

    def read(self, amount=None):
        self.read_amounts.append(amount)
        body = json.dumps(self._payload).encode("utf-8")
        return body if amount is None else body[:amount]

    def getheaders(self):
        return self.headers.items()

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._payload


class SecurityBoundaryTest(unittest.TestCase):
    def test_context_policy_is_required_for_non_public_target(self):
        with self.assertRaises(ValueError):
            Context("127.0.0.1", "passive", Policy())
        context = Context(
            "127.0.0.1",
            "passive",
            Policy(allow_non_public_targets=True),
        )
        self.assertEqual(context.target, "127.0.0.1")

    @patch("modules.tls_info.module.socket.getaddrinfo")
    def test_tls_rejects_domain_resolving_to_private_address(self, getaddrinfo):
        getaddrinfo.return_value = [
            (2, 1, 6, "", ("127.0.0.1", 443)),
        ]
        with self.assertRaisesRegex(ValueError, "non-public"):
            TLSInfoModule()._probe_tls("public.example", 443)

    @patch("modules.whois_rdap.module.socket.getaddrinfo")
    @patch.object(WhoisRDAPModule, "_request_pinned_https")
    def test_rdap_rejects_https_to_http_redirect_before_following(self, request, getaddrinfo):
        getaddrinfo.return_value = [(2, 1, 6, "", ("93.184.216.34", 443))]
        request.return_value = (302, {"location": "http://internal.invalid/rdap"}, b"")
        with self.assertRaisesRegex(ValueError, "Insecure RDAP"):
            WhoisRDAPModule()._fetch("https://rdap.example/domain/example.com")
        self.assertEqual(request.call_count, 1)

    @patch("modules.whois_rdap.module.socket.create_connection")
    @patch("modules.whois_rdap.module.http.client.HTTPSConnection")
    def test_rdap_connects_to_the_already_validated_ip(self, https_connection, connect):
        parsed = urllib.parse.urlsplit(
            "https://rdap.example/domain/example.com"
        )
        connection = https_connection.return_value
        connection.getresponse.return_value = FakeResponse(payload={})
        module = WhoisRDAPModule()
        module._request_pinned_https(
            parsed,
            ("93.184.216.34", 443),
            {"Accept": "application/rdap+json"},
        )
        connection._create_connection(("rdap.example", 443), timeout=5.0)
        connect.assert_called_once_with(
            ("93.184.216.34", 443), timeout=5.0, source_address=None
        )

    def test_rdap_rejects_response_larger_than_limit_before_json_parsing(self):
        module = WhoisRDAPModule()
        response = FakeResponse(payload={"value": "x" * 64})
        with patch.object(module, "MAX_RESPONSE_BYTES", 32):
            with self.assertRaisesRegex(RuntimeError, "exceeds maximum size"):
                module._read_response_body(response)
        self.assertEqual(response.read_amounts, [33])

    def test_rdap_accepts_response_within_limit(self):
        module = WhoisRDAPModule()
        response = FakeResponse(payload={"status": ["active"]})
        with patch.object(module, "MAX_RESPONSE_BYTES", 64):
            body = module._read_response_body(response)
        self.assertEqual(json.loads(body), {"status": ["active"]})
        self.assertEqual(response.read_amounts, [65])

    @patch("modules.whois_rdap.module.socket.getaddrinfo")
    def test_rdap_rejects_endpoint_resolving_to_private_address(self, getaddrinfo):
        getaddrinfo.return_value = [(2, 1, 6, "", ("127.0.0.1", 443))]
        with self.assertRaisesRegex(ValueError, "non-public"):
            WhoisRDAPModule()._fetch("https://rdap.example/domain/example.com")

    def test_failed_rdap_produces_unknown_hint(self):
        result = Result(
            module="whois.rdap",
            target="example.com",
            data={"error": "rdap_failed"},
            confidence=0.0,
        )
        flags = RiskEngine.extract_flags([result])
        hints = RiskEngine.generate_hints(flags)
        self.assertTrue(flags["whois_unknown"])
        self.assertTrue(any("unknown" in hint for hint in hints))
        self.assertFalse(any("present and identifiable" in hint for hint in hints))

    def test_module_mode_cannot_bypass_global_module_allowlist(self):
        registry = build_default_registry()
        context = Context(
            "example.com",
            "passive",
            Policy(
                allowed_modules=["dns.passive"],
                module_modes={"tls.info": ["passive"]},
            ),
        )
        self.assertFalse(registry.is_allowed("tls.info", context))

    def test_allowlisted_module_must_still_satisfy_its_mode_rule(self):
        registry = build_default_registry()
        allowed = Context(
            "example.com",
            "passive",
            Policy(
                allowed_modules=["tls.info"],
                module_modes={"tls.info": ["passive"]},
            ),
        )
        blocked = Context(
            "example.com",
            "deep",
            Policy(
                allowed_modules=["tls.info"],
                module_modes={"tls.info": ["passive"]},
            ),
        )
        self.assertTrue(registry.is_allowed("tls.info", allowed))
        self.assertFalse(registry.is_allowed("tls.info", blocked))

    def test_raw_ed25519_signature_has_a_repository_verifier(self):
        private = Ed25519PrivateKey.generate()
        private_bytes = private.private_bytes(
            serialization.Encoding.Raw,
            serialization.PrivateFormat.Raw,
            serialization.NoEncryption(),
        )
        public_bytes = private.public_key().public_bytes(
            serialization.Encoding.Raw,
            serialization.PublicFormat.Raw,
        )
        import base64
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "report.json"
            public = root / "test.pub"
            artifact.write_text(json.dumps({"ok": True}), encoding="utf8")
            public.write_text(
                "untrusted comment: test public key\n"
                + base64.b64encode(public_bytes).decode()
                + "\n",
                encoding="ascii",
            )
            self.assertTrue(Signer(private_bytes.hex()).sign_report(str(artifact)))
            self.assertTrue(verify(str(artifact), str(public)))
            artifact.write_text("tampered", encoding="utf8")
            with self.assertRaises(Exception):
                verify(str(artifact), str(public))


if __name__ == "__main__":
    unittest.main()
