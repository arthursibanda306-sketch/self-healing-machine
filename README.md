# AI-Driven Self-Healing Machine

An intelligent, AI-driven system for continuous monitoring, analysis, and automatic repair of server infrastructure without constant human intervention.

## Overview

This system implements a comprehensive self-healing architecture with the following capabilities:

### Architecture Components

1. **Monitor** (`monitor.py`)
   - Collects system metrics (CPU, memory, disk, network)
   - Detects threshold violations
   - Monitors service health

2. **Predictor** (`predictor.py`)
   - Machine learning-based anomaly detection using Isolation Forest
   - Calibrated training data for accurate predictions
   - Proactive error prediction before thresholds are reached

3. **Context Builder** (`context_builder.py`)
   - Aggregates incident context with historical data
   - Collects system information, process details, log analysis
   - Tracks recent changes and dependency status
   - Calculates metric deviations from thresholds

4. **AI Analyzer** (`analyzer.py`)
   - Root cause analysis using pattern recognition
   - ML classification for incident typing
   - Statistical analysis of metrics
   - Generates prioritized root causes and recovery plans

5. **Policy Gate** (`policy_gate.py`)
   - Enforces safety rules and risk controls
   - Rate limiting and cooldown management
   - Resource safety checks
   - Risk assessment before actions

6. **Execution Engine** (`execution_engine.py`)
   - Safe execution of remediation actions
   - Backup before critical operations
   - Rollback capability
   - Post-execution verification

7. **Health Checker** (`health_checker.py`)
   - Comprehensive health verification
   - Service status checks
   - Resource utilization analysis
   - Network connectivity tests

8. **Feedback Loop** (`feedback_loop.py`)
   - Records all incidents and resolutions
   - Learns from outcomes to improve future decisions
   - Updates model weights based on effectiveness
   - Identifies patterns for improvement

## Main Loop (`main.py`)

The main loop implements the complete AI-driven self-healing workflow:

1. **Collect Metrics** - Gather current system state
2. **Detect Errors** - Check for threshold violations
3. **Predict Anomalies** - ML-based early warning
4. **Build Context** - Aggregate all relevant information
5. **Analyze Root Cause** - AI-powered diagnosis
6. **Generate Recovery Plan** - Step-by-step remediation
7. **Enforce Policy** - Safety and risk validation
8. **Execute Actions** - Safe remediation with rollback
9. **Verify Health** - Confirm system restoration
10. **Learn & Improve** - Record for future enhancement

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Dependencies include:
# - psutil: System monitoring
# - scikit-learn: Machine learning
# - requests: HTTP client for integrations
```

## Configuration

Edit `config.json` to customize:

```json
{
  "monitoring_interval": 60,
  "thresholds": {
    "cpu_percent": 95,
    "memory_percent": 90,
    "disk_percent": 95
  },
  "policy": {
    "maintenance_mode": false,
    "max_corrections_per_hour": 10,
    "max_restarts_per_hour": 3,
    "allow_kill_process": true,
    "auto_approve_safe_actions": true
  },
  "learning": {
    "enabled": true,
    "min_samples_for_update": 10
  }
}
```

## Usage

```bash
# Start the self-healing machine
python main.py

# With custom config
python main.py /path/to/config.json
```

## Supported Actions

| Action | Description | Risk Level |
|--------|-------------|------------|
| `restart_service` | Restart a system service | Medium |
| `kill_process` | Terminate high-resource process | High |
| `cleanup_logs` | Remove old log files | Low |
| `scale_resources` | Scale infrastructure | Medium |
| `reload_config` | Reload service configuration | Medium |
| `rollback_config` | Rollback configuration | Medium |

## Policy & Safety

The system includes multiple safety mechanisms:

- **Rate Limiting**: Max 10 corrections/hour, 3 restarts/hour
- **Cooldowns**: Minimum time between similar actions
- **Resource Guards**: Won't act if resources are critical
- **Maintenance Mode**: Pause all automated actions
- **Approval Required**: High-risk actions can require approval

## Learning & Improvement

The system continuously learns from:

1. **Incident Outcomes**: Success/failure of each remediation
2. **False Positives**: Identify and reduce false alarms
3. **Effective Actions**: Prioritize successful remediation strategies
4. **Pattern Evolution**: Adapt to changing system behavior

## Logging

All events are logged to `self_healing.log`:

```
2024-01-15 10:30:00 - INFO - Self-Healing Machine initialized
2024-01-15 10:30:01 - INFO - Initial health status: healthy
2024-01-15 10:31:00 - INFO - Loop iteration started
2024-01-15 10:31:05 - WARNING - Detected error: high_cpu
2024-01-15 10:31:05 - INFO - Context built successfully
2024-01-15 10:31:06 - INFO - Analysis complete: 3 root causes identified
2024-01-15 10:31:07 - INFO - Executing: restart_service (Risk: medium)
2024-01-15 10:31:10 - INFO - Action restart_service completed: Successfully restarted nginx
2024-01-15 10:31:11 - INFO - Post-remediation health: healthy
```

## Files

| File | Description |
|------|-------------|
| `main.py` | Main entry point and loop |
| `monitor.py` | System metrics collection |
| `predictor.py` | ML-based anomaly detection |
| `context_builder.py` | Incident context aggregation |
| `analyzer.py` | AI root cause analysis |
| `policy_gate.py` | Safety and policy enforcement |
| `execution_engine.py` | Safe remediation execution |
| `health_checker.py` | Health verification |
| `feedback_loop.py` | Learning and improvement |
| `config.json` | Configuration file |
| `requirements.txt` | Python dependencies |

## Extending the System

### Adding New Incident Types

1. Add to `config.json` thresholds
2. Define signatures in `analyzer.py`
3. Add correction logic to `execution_engine.py`

### Adding New Actions

1. Implement in `execution_engine.py`
2. Add to `config.json` correction rules
3. Update risk assessment in `policy_gate.py`

### Customizing Notifications

1. Modify `send_alert()` in `corrector.py`
2. Add webhook/Slack/other integrations
3. Configure notification channels in `config.json`

## Troubleshooting

- **High false positive rate**: Reduce `contamination` in `predictor.py`
- **Actions blocked**: Check policy settings and maintenance mode
- **Import errors**: Ensure all dependencies are installed
- **Permission errors**: Run with sudo for service management

## License

MIT

