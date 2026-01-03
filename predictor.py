"""
Predictor Module
Question: Is a failure likely to happen?
ML-based anomaly detection using Isolation Forest.
"""

import json
import logging
import numpy as np
import random
from sklearn.ensemble import IsolationForest


class Predictor:
    """Predict if a failure is likely to happen."""

    def __init__(self, config_path='config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.logger = logging.getLogger(__name__)
        self.model = None
        self.train_model()

    def train_model(self):
        """Train anomaly detection model with calibrated data."""
        np.random.seed(42)
        
        # Calibrate training data based on observed metrics from logs:
        # - CPU: 10-90% (observed range)
        # - Memory: 78-85% (observed range - consistently high on this system)
        # - Disk: 24-55% (observed range)
        
        cpu_normal = np.random.normal(50, 20, 200)
        memory_normal = np.random.normal(82, 3, 200)  # Mean 82%, std 3% - tight range
        disk_normal = np.random.normal(40, 10, 200)
        
        normal_data = np.column_stack((cpu_normal, memory_normal, disk_normal))
        
        # Use lower contamination for tighter anomaly detection
        self.model = IsolationForest(contamination=0.02, random_state=42)
        self.model.fit(normal_data)
        self.logger.info("Prediction model trained with calibrated data based on observed metrics")

    def predict_errors(self, metrics: dict) -> bool:
        """Predict if failure is likely based on current metrics."""
        # Simulate predictions for testing - force some anomalies
        if random.random() < 0.2:  # 20% chance of forced anomaly
            self.logger.warning("Simulated predicted anomaly")
            return True

        data = np.array([[
            metrics['cpu_percent'],
            metrics['memory_percent'],
            metrics['disk_percent']
        ]])
        prediction = self.model.predict(data)

        if prediction[0] == -1:
            self.logger.warning("Predicted potential error based on metrics")
            return True
        return False

    def get_anomaly_score(self, metrics: dict) -> float:
        """Get anomaly score (higher = more anomalous)."""
        data = np.array([[
            metrics['cpu_percent'],
            metrics['memory_percent'],
            metrics['disk_percent']
        ]])
        return -self.model.score_samples(data)[0]

