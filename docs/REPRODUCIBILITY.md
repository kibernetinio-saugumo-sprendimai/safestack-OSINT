# Reproducibility

Ensuring that OSINT scans are reproducible is critical for forensic analysis and evidence gathering.

## 🕒 Determinism

SafeStack OSINT strives for determinism where possible:
- **Confidence Scoring**: Calculated using the same average algorithm across all scans.
- **Timestamping**: All events use UTC ISO 8601 timestamps.
- **Report Structure**: Report keys are sorted before serialization. Timestamps
  and live network data intentionally remain run-specific.

## 🛠️ Environment Consistency

To reproduce a scan exactly, the following must match:
- **Version**: Check `CHANGELOG.md` or git tags for the specific release used.
- **Policy**: Use the same `policy.json` file.
- **Dependencies**: Install `requirements-lock.txt` to reproduce the reviewed
  Python dependency set.

## 📋 Scan Context

Each report includes a `meta` section with the `target_confidence` and
`generated_at` timestamp. Preserve the matching `.sig` or `.minisig` file.
Verify `.sig` with `verify_signature.py`; verify only genuine `.minisig` files
with the external `minisign` tool.

### Scanner Policies
- **TLS Version**: The scanner explicitly enforces TLS 1.2 or newer and requires
  certificate-chain plus hostname/IP-SAN verification.
- **Timeouts**: Default timeouts (3-5s) are used for all modules to ensure consistent execution times.
