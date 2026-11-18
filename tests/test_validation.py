import unittest
from core_control.validation import validate_and_normalize_target


class TargetValidationTest(unittest.TestCase):
    def test_valid_domain(self):
        self.assertEqual(validate_and_normalize_target("example.com"), "example.com")
        self.assertEqual(validate_and_normalize_target("sub.domain.example.org"), "sub.domain.example.org")

    def test_scheme_and_slash_stripping(self):
        self.assertEqual(validate_and_normalize_target("https://example.com/"), "example.com")
        self.assertEqual(validate_and_normalize_target("http://example.com:8080"), "example.com")

    def test_valid_ip_addresses(self):
        self.assertEqual(validate_and_normalize_target("1.1.1.1"), "1.1.1.1")
        self.assertEqual(validate_and_normalize_target("[2606:4700:4700::1111]"), "2606:4700:4700::1111")

    def test_non_public_targets_require_explicit_opt_in(self):
        for target in ["127.0.0.1", "10.0.0.1", "169.254.169.254", "::1", "localhost"]:
            with self.subTest(target=target):
                with self.assertRaises(ValueError):
                    validate_and_normalize_target(target)
        self.assertEqual(
            validate_and_normalize_target("10.0.0.1", allow_non_public=True),
            "10.0.0.1",
        )

    def test_malicious_inputs_rejected(self):
        malicious = [
            "example.com; rm -rf /",
            "example.com\nmalicious.com",
            "example.com\r\nHost: evil.com",
            "../../etc/passwd",
            "example.com|cat /etc/passwd",
            "",
            "   ",
            "not a domain",
            "http://",
            "https://example.com/;evil",
            "https://example.com/admin",
            "https://user@example.com",
            "https://example.com?next=internal",
        ]
        for bad in malicious:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_and_normalize_target(bad)


if __name__ == "__main__":
    unittest.main()
