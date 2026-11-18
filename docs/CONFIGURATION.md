# Configuration & Setup

## 🚀 Quick Start

1. **Install Dependencies**:
   ```bash
   pip install -e .
   ```

2. **Verify Environment**:
   Run the included PowerShell script to check for system dependencies like `minisign`:
   ```powershell
   .\setup_env.ps1
   ```

## ⚙️ Configuration

### Environment Variables
While most configuration is handled via `policy.json`, some modules may require environment variables for API keys (if applicable).

### Non-public targets

Loopback, private, link-local, reserved and other non-public IP addresses are
blocked by default. For an explicitly authorized internal assessment, set both
an exact `allowed_targets` list and:

```json
{
  "allow_non_public_targets": true
}
```

### Cryptographic Setup
The bundled `safestack.pub` is a SafeStack raw Ed25519 public-key envelope and
is used with `verify_signature.py`. Standard minisign keys and `.minisig` files
are a separate format. Keep the corresponding private key offline and never
commit it.

### Logging
Audit logs are stored in `logs/audit/`. Ensure the application has write permissions to this directory. You can customize the log directory in `core_control/runner.py`.

## 🧪 Testing
Run the test suite to ensure everything is configured correctly:
```bash
pytest
```
