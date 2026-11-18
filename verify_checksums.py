#!/usr/bin/env python3
"""Verify SHA256SUMS and require coverage of every tracked repository file."""
import hashlib
import subprocess
from pathlib import Path


MANIFEST = Path("SHA256SUMS")


def main() -> int:
    expected = {}
    for number, line in enumerate(MANIFEST.read_text(encoding="utf8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            digest, name = line.split("  ", 1)
        except ValueError:
            raise SystemExit(f"SHA256SUMS:{number}: invalid entry")
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise SystemExit(f"SHA256SUMS:{number}: invalid digest")
        if name in expected:
            raise SystemExit(f"SHA256SUMS:{number}: duplicate path: {name}")
        expected[name] = digest

    tracked = set(
        name
        for name in subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            text=True,
        ).splitlines()
        if Path(name).is_file()
    ) - {str(MANIFEST)}
    if set(expected) != tracked:
        missing = sorted(tracked - set(expected))
        extra = sorted(set(expected) - tracked)
        raise SystemExit(f"manifest coverage mismatch; missing={missing}; extra={extra}")

    failed = []
    for name, digest in expected.items():
        actual = hashlib.sha256(Path(name).read_bytes()).hexdigest()
        if actual != digest:
            failed.append(name)
    if failed:
        raise SystemExit("checksum mismatch: " + ", ".join(sorted(failed)))
    print(f"Verified {len(expected)} tracked files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
