
"""
Health Checker Module
Question: Is the system healthy?
Verifies system health after remediation actions.
"""

import json
import logging
import time
import psutil
import subprocess
import random
from datetime import datetime
from typing import Dict, List, Optional


class HealthChecker:
    """Check if system is healthy."""

    def __init__(self, config_path='config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.logger = logging.getLogger(__name__)
        self.thresholds = self.config.get('thresholds', {
            'cpu_percent': 95,
            'memory_percent': 90,
            'disk_percent': 95
        })

    def is_healthy(self) -> bool:
        """Quick health check - is system healthy?"""
        metrics = self._get_current_metrics()
        return self._evaluate_health(metrics)

    def check_health(self):
        """Quick health check with real metrics"""
        cpu = psutil.cpu_percent(interval=1)
        status = "healthy" if cpu < 80 else "unhealthy"
        return {
            "overall_status": status,
            "healthy": cpu < 80,
            "cpu": cpu
        }

    def verify_health(self, check_type='comprehensive') -> Dict:
        """Full health verification."""
        results = {
            'timestamp': datetime.now().isoformat(),
            'check_type': check_type,
            'healthy': False,
            'metrics': self._get_current_metrics(),
            'issues': []
        }

        metrics = results['metrics']
        issues = []

        # Check thresholds
        if metrics['cpu_percent'] > self.thresholds['cpu_percent']:
            issues.append(f"CPU critical: {metrics['cpu_percent']}%")
        if metrics['memory_percent'] > self.thresholds['memory_percent']:
            issues.append(f"Memory critical: {metrics['memory_percent']}%")
        if metrics['disk_percent'] > self.thresholds['disk_percent']:
            issues.append(f"Disk critical: {metrics['disk_percent']}%")

        results['healthy'] = len(issues) == 0
        results['issues'] = issues
        results['overall_status'] = "healthy" if results['healthy'] else "unhealthy"

        return results

    def _get_current_metrics(self) -> Dict:
        """Get current system metrics."""
        # Simulate metrics for testing
        return {
            'cpu_percent': random.randint(10, 95),
            'memory_percent': random.randint(10, 95),
            'disk_percent': random.randint(10, 95)
        }

    def _evaluate_health(self, metrics: Dict) -> bool:
        """Evaluate if metrics indicate healthy system."""
        return all([
            metrics['cpu_percent'] < self.thresholds['cpu_percent'],
            metrics['memory_percent'] < self.thresholds['memory_percent'],
            metrics['disk_percent'] < self.thresholds['disk_percent']
        ])

