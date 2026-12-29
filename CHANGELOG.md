# Changelog

All notable changes to SafeStack OSINT are documented in this file.

The format is based on Keep a Changelog principles.

---

## [1.6.0-rc.1] — 2026-12-29

### Security
- Block non-public targets by default and require an explicit policy opt-in for
  authorized internal-network assessments.
- Prevent DNS names resolving to non-public addresses from reaching the TLS
  socket boundary without that opt-in.
- Require verified TLS 1.2+ certificate chains and hostname/IP-SAN matching.
- Reject RDAP redirect chains that attempt to leave HTTPS.
- Raise dependency minimums above the audited vulnerable versions and refresh
  `requirements-lock.txt` (`filelock >= 4.3.0`).

### Fixed
- Distinguish failed WHOIS/RDAP lookups from private registrar data.
- Document and verify the SafeStack raw Ed25519 `.sig` format without claiming
  minisign wire-format compatibility.
- Add regression coverage, reproducible dependency locking, checksum checks and
  CI security gates.

### Added
- Add root `SECURITY.md`, `RELEASE_CANDIDATE` status in `README.md`, and
  `.github/workflows/release.yml` for tagged `sdist`/`wheel`/SBOM releases.

## [1.5.1] — 2026-10-13

### Fixed
- Fixed DNS resolver fallback by querying system nameservers before public fallbacks, adding IPv6 AAAA record discovery.
- Fixed RiskEngine flag detection for unverified or failing TLS connections.
- Replaced deprecated `datetime.utcnow()` with timezone-aware `datetime.now(timezone.utc)` across all reporting and core modules.

### Security
- Implemented strict target validation and normalization (`core_control/validation.py`) to prevent SSRF, command injection, and path traversal.
- Enforced HTTPS-only endpoints and URL escaping for WHOIS/RDAP queries.
- Hardened TLS probing to support direct IP targets without SNI hostname verification failure.

---

## [1.5.0] — 2026-05-05

### Added
- Added signed report export (minisign) using internal Ed25519 signer
- Introduced risk flags and human-readable hints
- Implemented `run all` execution flow
- Added policy enforcement and profiles
- Removed `legacy_core` directory
- Automated code formatting and fixed style issues

---

## [0.2.0] — 2026-01-17

### Added
- New policy-driven core architecture
- ModuleRegistry with centralized policy enforcement
- Runner orchestration layer
- Context-based execution model
- Canonical Result object
- Adapter-based module system
- CLI (`ss-osint`) entry point
- `dns.passive` adapter
- `whois.rdap` adapter
- `tls.info` adapter (deep-mode restricted)
- Per-module execution mode restrictions (`module_modes`)
- Comprehensive architecture and policy documentation

### Changed
- Execution flow is now strictly controlled via Policy and Registry
- CLI constructs default execution policy
- Deep mode is explicitly required for intrusive modules

### Deprecated
- Previous ad-hoc execution logic (kept for reference)

---

## [0.1.0]
- Initial experimental implementation
