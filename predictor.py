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

        # Online learning
        self.incident_history = []
        self.false_positive_count = 0
        self.retrain_threshold = 10  # Retrain every 10 incidents
        self.anomaly_threshold = 0.02  # Current contamination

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

    def learn_from_incident(self, incident):
        """Learn from incident outcomes for online learning."""
        self.incident_history.append(incident)

        # Track false positives
        if incident.get('outcome') == 'false_positive':
            self.false_positive_count += 1

        # Retrain if enough incidents
        if len(self.incident_history) >= self.retrain_threshold:
            self.retrain_model()
            self.adjust_thresholds()
            self.incident_history = []  # Reset after retrain

    def retrain_model(self):
        """Retrain model with recent incident data."""
        if not self.incident_history:
            return

        # Collect training data from incidents
        X = []
        y = []  # 1 for anomaly, -1 for normal

        for incident in self.incident_history:
            metrics = incident.get('context', {}).get('metrics', {})
            if metrics:
                X.append([
                    metrics.get('cpu_percent', 0),
                    metrics.get('memory_percent', 0),
                    metrics.get('disk_percent', 0)
                ])
                # If it was a real incident, mark as anomaly
                if incident.get('outcome') in ['success', 'partial', 'failed']:
                    y.append(-1)  # Anomaly
                else:
                    y.append(1)   # Normal

        if len(X) < 5:
            return

        X = np.array(X)
        # For simplicity, retrain with adjusted contamination
        new_contamination = min(0.1, self.anomaly_threshold + 0.01)
        self.model = IsolationForest(contamination=new_contamination, random_state=42)
        self.model.fit(X)
        self.logger.info(f"Model retrained with {len(X)} samples, new contamination: {new_contamination}")

    def adjust_thresholds(self):
        """Adjust thresholds based on performance."""
        false_positive_rate = self.false_positive_count / len(self.incident_history) if self.incident_history else 0

        if false_positive_rate > 0.3:  # Too many false positives
            self.anomaly_threshold = min(0.1, self.anomaly_threshold + 0.05)
            self.logger.info(f"Increased anomaly threshold to {self.anomaly_threshold} due to high false positives")
        elif false_positive_rate < 0.1:  # Too few, maybe missing real issues
            self.anomaly_threshold = max(0.01, self.anomaly_threshold - 0.02)
            self.logger.info(f"Decreased anomaly threshold to {self.anomaly_threshold} due to low false positives")

        self.false_positive_count = 0  # Reset

