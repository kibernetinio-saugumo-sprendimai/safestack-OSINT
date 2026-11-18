#!/usr/bin/env python3
"""Verify SafeStack raw Ed25519 .sig artifacts."""
import argparse
import base64

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from core_control.safeio import read_regular


def _payload(path: str, expected_size: int) -> bytes:
    lines = read_regular(path).decode("ascii").splitlines()
    if len(lines) != 2 or not lines[0].startswith("untrusted comment:"):
        raise ValueError(f"invalid SafeStack signature envelope: {path}")
    value = base64.b64decode(lines[1], validate=True)
    if len(value) != expected_size:
        raise ValueError(f"invalid payload size in {path}")
    return value


def verify(artifact: str, public_key: str, signature: str = None) -> bool:
    signature = signature or artifact + ".sig"
    key = Ed25519PublicKey.from_public_bytes(_payload(public_key, 32))
    key.verify(_payload(signature, 64), read_regular(artifact))
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact")
    parser.add_argument("--public-key", default="safestack.pub")
    parser.add_argument("--signature")
    args = parser.parse_args()
    try:
        verify(args.artifact, args.public_key, args.signature)
    except (OSError, ValueError, UnicodeError, InvalidSignature) as exc:
        print(f"INVALID: {exc}")
        return 1
    print("VALID")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
