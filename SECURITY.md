# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `1.6.0-rc.1` (`1.6.x` RC) | Yes |
| `< 1.6.0` | No |

## Reporting a Vulnerability

Do **not** open a public issue with unpatched vulnerabilities, target investigation reports, private keys, or credentials.

1. Report vulnerabilities privately to the SafeStack maintainers with:
   - Affected commit or tag (`git rev-parse HEAD` / version)
   - Reproduction steps
   - Impact assessment and trust boundary affected (SSRF, DNS rebinding, TLS verification, policy bypass, or signing)
   - Minimal remediation proposal (if available)
2. Allow time for verification, fix, and coordinated release before public disclosure.

## Policy & Audit Documentation

See [`docs/POLICY.md`](docs/POLICY.md), [`docs/AUDIT.md`](docs/AUDIT.md), and [`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md) for the full policy, security boundary, and reproducibility model.
