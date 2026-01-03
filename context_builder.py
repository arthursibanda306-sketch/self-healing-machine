"""
Context Builder Module
Question: What is the full situation?
Aggregates all relevant information surrounding an incident.
"""

import json
import os
import subprocess
import psutil
import logging
from datetime import datetime, timedelta
from collections import deque


class ContextBuilder:
    """Build comprehensive context for an incident."""

    def __init__(self, config_path='config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.logger = logging.getLogger(__name__)
        self.metrics_history = deque(maxlen=100)
        self.error_patterns = self._load_error_patterns()

    def _load_error_patterns(self):
        """Load known error patterns."""
        return {
            'high_cpu': ['infinite loop', 'memory leak', 'ddos'],
            'high_memory': ['memory leak', 'oom', 'swap thrashing'],
            'high_disk': ['log explosion', 'disk full', 'inode exhaustion'],
            'service_crashed': ['segfault', 'exit code', 'timeout']
        }

    def get_full_situation(self, incident_type: str, metrics: dict) -> dict:
        """
        Answer: What is the full situation?
        Build comprehensive context for an incident.
        """
        current_time = datetime.now()
        
        # Add to history
        self.metrics_history.append({
            'timestamp': current_time.isoformat(),
            **metrics
        })

        return {
            'incident_type': incident_type,
            'timestamp': current_time.isoformat(),
            'current_metrics': metrics,
            'historical_metrics': list(self.metrics_history),
            'metrics_deviation': self._calculate_deviation(metrics),
            'process_info': self._get_process_info(incident_type, metrics),
            'system_info': self._get_system_info(),
            'thresholds': self.config.get('thresholds', {}),
            'error_patterns': self.error_patterns.get(incident_type, [])
        }

    def _calculate_deviation(self, metrics: dict) -> dict:
        """Calculate how far metrics deviate from thresholds."""
        thresholds = self.config.get('thresholds', {})
        deviation = {}
        
        for metric, value in metrics.items():
            if metric in thresholds:
                threshold = thresholds[metric]
                deviation[metric] = {
                    'current': value,
                    'threshold': threshold,
                    'deviation_percent': ((value - threshold) / threshold) * 100 if threshold > 0 else 0,
                    'exceeded': value > threshold
                }
        
        return deviation

    def _get_process_info(self, incident_type: str, metrics: dict) -> list:
        """Get relevant processes based on incident type."""
        processes = []
        threshold = 50 if incident_type == 'high_cpu' else 5
        
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                info = proc.info
                resource_key = 'cpu_percent' if incident_type == 'high_cpu' else 'memory_percent'
                if info.get(resource_key, 0) > threshold:
                    processes.append(info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        processes.sort(key=lambda x: x.get('cpu_percent', 0), reverse=True)
        return processes[:10]

    def _get_system_info(self) -> dict:
        """Get current system information."""
        return {
            'cpu_count': psutil.cpu_count(),
            'memory_total_gb': psutil.virtual_memory().total / (1024**3),
            'disk_total_gb': psutil.disk_usage('/').total / (1024**3),
            'uptime_seconds': (datetime.now() - datetime.fromtimestamp(psutil.boot_time())).total_seconds()
        }

