import base64
from pathlib import Path
from core_control.safeio import atomic_write, read_regular

try:
    from cryptography.hazmat.primitives.asymmetric import ed25519
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False


class Signer:
    """
    Handles reports using the project's documented raw Ed25519 signature format.

    This is intentionally not called minisign-compatible. Use
    verify_signature.py for .sig files; the CLI's external minisign fallback
    creates a standard .minisig when no internal key is available.
    """

    def __init__(self, private_key_hex: str = None):
        self.private_key_hex = private_key_hex

    def sign_report(self, report_path: str):
        """
        Sign the report at the given path.
        Returns True if successful.
        """
        if not self.private_key_hex:
            return False

        if not HAS_CRYPTO:
            return False

        try:
            # Convert hex key to bytes
            private_bytes = bytes.fromhex(self.private_key_hex)
            privkey = ed25519.Ed25519PrivateKey.from_private_bytes(
                private_bytes)

            # Read report data
            data = read_regular(report_path)

            # Sign
            signature = privkey.sign(data)

            # Store a small, explicit raw-Ed25519 envelope. This is not the
            # minisign wire format.
            sig_path = Path(str(report_path) + ".sig")

            payload = ("untrusted comment: safestack raw ed25519 signature v1\n" +
                       base64.b64encode(signature).decode() + "\n").encode()
            atomic_write(sig_path, payload, 0o600)

            return True
        except Exception:
            return False
