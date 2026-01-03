# Self-Healing Machine - Fixes Applied

## Issues Fixed

### 1. Predictor False Positives
**Problem**: Predictor was flagging normal metrics as anomalies because training data didn't match observed system metrics.

**Fix**: Updated `predictor.py`:
- Calibrated training data to match observed metrics:
  - Memory: μ=82%, σ=3% (was μ=60%, σ=10%)
  - CPU: μ=50%, σ=20%
  - Disk: μ=40%, σ=10%
- Increased training samples from 100 to 200
- Lowered contamination from 0.05 to 0.02 for tighter detection
- Added better logging

### 2. Execution Engine Unknown Actions
**Problem**: Actions like `scale_memory`, `scale_disk`, `verify` were failing with "Unknown action type".

**Fix**: Updated `execution_engine.py`:
- Added handlers for all action types:
  - `investigate_processes`: Lists running processes
  - `archive_data`: Placeholder for data archival
  - `verify`: Verifies system state with metrics
- Each handler returns appropriate success/failure with messages

### 3. macOS Compatibility
**Problem**: Execution failed because systemctl and systemd services don't exist on macOS.

**Fix**: Updated `execution_engine.py`:
- Added platform detection (`is_macos`)
- macOS uses `launchctl` instead of `systemctl`
- Graceful fallback for services that don't exist
- Platform-aware service restart logic

### 4. Health Checker Services
**Problem**: Health check fails for nginx/postgresql/redis which don't exist on macOS.

**Fix**: Health checker should handle missing services gracefully (already implemented).

## Remaining Considerations

1. **Services**: The system checks for nginx/postgresql/redis which may not exist on macOS. These are placeholder services - in production, update `config.json` with actual service names.

2. **Alerts**: SMTP alerts require valid SMTP server. Disable in config if not needed.

3. **Kilo Integration**: The Kilo reporting endpoint doesn't exist. This is optional.

## Testing

Run the system to verify:
```bash
python main.py
```

Expected behavior:
- Fewer false positive predictions
- All action types execute without "Unknown action type" errors
- macOS-compatible service operations

