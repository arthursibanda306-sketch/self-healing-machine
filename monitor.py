import psutil
import json
import logging
import random

class Monitor:
    def __init__(self, config_path='config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.logger = logging.getLogger(__name__)

    def get_system_metrics(self):
        # Simulate metrics for testing - force failures
        metrics = {
            'cpu_percent': random.randint(20, 95),
            'memory_percent': random.randint(20, 95),
            'disk_percent': random.randint(20, 95),
            'network_connections': random.randint(10, 100)
        }
        self.logger.info(f"System metrics: {metrics}")
        return metrics

    def detect_errors(self, metrics):
        errors = []
        thresholds = self.config['thresholds']
        if metrics['cpu_percent'] > thresholds['cpu_percent']:
            errors.append('high_cpu')
        if metrics['memory_percent'] > thresholds['memory_percent']:
            errors.append('high_memory')
        if metrics['disk_percent'] > thresholds['disk_percent']:
            errors.append('high_disk')
        return errors
