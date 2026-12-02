# Policy System

The SafeStack OSINT framework uses a policy-driven execution model. Policies define the boundaries of what is allowed during an OSINT operation, ensuring compliance and accountability.

## Policy Schema

Policies are defined in JSON files. Below are the available fields:

| Field | Type | Description |
|-------|------|-------------|
| `allowed_modes` | `List[str]` | Global list of allowed execution modes (e.g., `["passive", "active"]`). |
| `module_modes` | `Dict[str, List[str]]` | Additional per-module mode restrictions. These do not override module allow-lists or deny-lists. |
| `allowed_modules`| `List[str]` | Explicit allow-list of modules. If defined, only these modules can run. |
| `denied_modules` | `List[str]` | Explicit deny-list. These modules will NEVER run. |
| `allowed_targets` | `List[str]` | (Optional) List of specific targets (domains/IPs) allowed for scanning. |
| `allow_non_public_targets` | `bool` | Explicit opt-in for loopback, private, link-local, reserved and other non-public IP targets. Defaults to `false`. |
| `notes` | `str` | Metadata for audit purposes (e.g., reason for the policy). |

## Example `policy.json`

```json
{
  "allowed_modes": ["passive"],
  "denied_modules": ["dns.bruteforce"],
  "module_modes": {
    "tls.info": ["passive", "deep"]
  },
  "allowed_targets": ["example.com"],
  "allow_non_public_targets": false,
  "notes": "Strict passive-only policy for external audits."
}
```

## Enforcement

Policies are loaded by the CLI using the `--policy` flag:

```bash
ss-osint run all example.com --policy policy.json
```

If a module execution violates the policy, the framework will raise a `PolicyViolationError` and log the event in the audit logs.

An authorized internal-network assessment must set
`allow_non_public_targets` to `true` and should pair it with an exact
`allowed_targets` list. DNS names that resolve to non-public addresses are also
blocked by the TLS connector unless this opt-in is present.
