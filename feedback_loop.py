"""
Feedback Loop Module
Learns from incidents to improve future detection, diagnosis, and remediation.
"""

import json
import logging
import os
from datetime import datetime, timedelta
from collections import defaultdict
import numpy as np


class FeedbackLoop:
    def __init__(self, config_path='config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.logger = logging.getLogger(__name__)
        
        # Incident database
        self.incidents_db = self._load_incidents_db()
        
        # Learning metrics
        self.learning_metrics = {
            'total_incidents': 0,
            'successful_resolutions': 0,
            'failed_resolutions': 0,
            'false_positives': 0,
            'model_updates': 0
        }
        
        # Pattern improvements
        self.pattern_improvements = defaultdict(list)
        
        # Configuration for learning
        self.learning_config = self.config.get('learning', {
            'enabled': True,
            'min_samples_for_update': 10,
            'improvement_threshold': 0.1,
            'retrain_interval_hours': 24
        })
        
        # Last model update
        self.last_model_update = None
    
    def _load_incidents_db(self):
        """Load incident database from file"""
        db_file = 'incidents_db.json'
        
        if os.path.exists(db_file):
            try:
                with open(db_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.warning(f"Could not load incidents DB: {e}")
        
        return {
            'incidents': [],
            'resolutions': [],
            'patterns': {},
            'model_weights': {}
        }
    
    def _save_incidents_db(self):
        """Save incident database to file"""
        db_file = 'incidents_db.json'
        
        try:
            with open(db_file, 'w') as f:
                json.dump(self.incidents_db, f, indent=2, default=str)
        except Exception as e:
            self.logger.error(f"Could not save incidents DB: {e}")
    
    def record_incident(self, incident_type, context, analysis, resolution, outcome):
        """
        Record an incident and its resolution for learning.
        
        Args:
            incident_type: Type of incident
            context: Context from ContextBuilder
            analysis: Analysis from AIAnalyzer
            resolution: Actions taken
            outcome: Resolution outcome (success, partial, failed)
        """
        incident = {
            'id': len(self.incidents_db['incidents']) + 1,
            'timestamp': datetime.now().isoformat(),
            'type': incident_type,
            'context': {
                'metrics': context.get('current_metrics', {}),
                'deviation': context.get('metrics_deviation', {}),
                'error_patterns': context.get('error_patterns', [])
            },
            'analysis': {
                'root_causes': analysis.get('root_causes', []),
                'recommended_actions': analysis.get('recommended_actions', []),
                'severity': analysis.get('severity', 'unknown')
            },
            'resolution': resolution,
            'outcome': outcome
        }
        
        self.incidents_db['incidents'].append(incident)
        
        # Record resolution
        self.incidents_db['resolutions'].append({
            'incident_id': incident['id'],
            'type': incident_type,
            'actions': resolution,
            'outcome': outcome,
            'timestamp': datetime.now().isoformat()
        })
        
        # Update learning metrics
        self.learning_metrics['total_incidents'] += 1
        if outcome == 'success':
            self.learning_metrics['successful_resolutions'] += 1
        elif outcome == 'failed':
            self.learning_metrics['failed_resolutions'] += 1
        elif outcome == 'false_positive':
            self.learning_metrics['false_positives'] += 1
        
        # Update patterns
        self._update_patterns(incident)
        
        # Save database
        self._save_incidents_db()
        
        self.logger.info(f"Recorded incident #{incident['id']}: {incident_type}, outcome: {outcome}")

        # Record timeline of incidents
        self.record_incident_timeline(incident)

        # Check if we need to update models
        self._check_model_update()

    def record_incident_timeline(self, incident):
        """Record incident timeline with key metrics"""
        timeline_entry = {
            "timestamp": incident["timestamp"],
            "metrics": incident["context"]["metrics"],
            "predicted_risk": incident["analysis"]["severity"],
            "action_taken": incident["resolution"],
            "outcome": incident["outcome"]
        }

        # Append to incidents.json
        try:
            with open("incidents.json", "a") as f:
                f.write(json.dumps(timeline_entry) + "\n")
        except Exception as e:
            self.logger.error(f"Failed to record incident timeline: {e}")

    def record_outcome(self, incident):
        """Simple learning: record incident outcome to history file"""
        with open("history.json", "a") as f:
            f.write(json.dumps(incident) + "\n")
    
    def _update_patterns(self, incident):
        """Update learned patterns from incident"""
        incident_type = incident['type']
        analysis = incident['analysis']
        
        # Update root cause patterns
        for cause in analysis.get('root_causes', []):
            cause_name = cause.get('cause', 'unknown')
            self.incidents_db['patterns'][incident_type] = self.incidents_db['patterns'].get(incident_type, {
                'root_causes': defaultdict(int),
                'effective_actions': defaultdict(int),
                'occurrences': 0
            })
            
            self.incidents_db['patterns'][incident_type]['root_causes'][cause_name] += 1
            self.incidents_db['patterns'][incident_type]['occurrences'] += 1
        
        # Update effective actions
        resolution = incident.get('resolution', [])
        for action in resolution:
            self.incidents_db['patterns'][incident_type]['effective_actions'][action] += 1
    
    def _check_model_update(self):
        """Check if models need updating"""
        if not self.learning_config.get('enabled', True):
            return
        
        min_samples = self.learning_config.get('min_samples_for_update', 10)
        
        # Check if enough new incidents
        total = self.learning_metrics['total_incidents']
        last_update = self.last_model_update or datetime.min
        
        if total - (self.learning_metrics.get('last_total', 0)) >= min_samples:
            if datetime.now() - last_update > timedelta(hours=self.learning_config.get('retrain_interval_hours', 24)):
                self._update_models()
    
    def _update_models(self):
        """Update ML models based on accumulated data"""
        self.logger.info("Updating models with new data")
        
        # Collect training data from incidents
        X = []
        y = []
        
        for incident in self.incidents_db['incidents']:
            metrics = incident.get('context', {}).get('metrics', {})
            if metrics:
                X.append([
                    metrics.get('cpu_percent', 0),
                    metrics.get('memory_percent', 0),
                    metrics.get('disk_percent', 0),
                    metrics.get('network_connections', 0)
                ])
                y.append(incident.get('type', 'unknown'))
        
        if len(X) < self.learning_config.get('min_samples_for_update', 10):
            self.logger.info("Not enough samples for model update")
            return
        
        # In a full implementation, this would retrain the ML model
        # For now, we update pattern weights
        self._update_pattern_weights()
        
        self.learning_metrics['model_updates'] += 1
        self.learning_metrics['last_total'] = self.learning_metrics['total_incidents']
        self.last_model_update = datetime.now()
        
        self.logger.info(f"Model update complete. Total updates: {self.learning_metrics['model_updates']}")
    
    def _update_pattern_weights(self):
        """Update pattern recognition weights based on effectiveness"""
        for incident_type, patterns in self.incidents_db['patterns'].items():
            # Calculate action effectiveness
            action_counts = patterns.get('effective_actions', {})
            total_actions = sum(action_counts.values())
            
            if total_actions > 0:
                action_weights = {
                    action: count / total_actions
                    for action, count in action_counts.items()
                }
                self.incidents_db['model_weights'][incident_type] = {
                    'action_weights': action_weights,
                    'root_causes': dict(patterns.get('root_causes', {})),
                    'updated': datetime.now().isoformat()
                }
    
    def get_effectiveness_metrics(self):
        """Get effectiveness metrics for the self-healing system"""
        total = self.learning_metrics['total_incidents']
        successful = self.learning_metrics['successful_resolutions']
        failed = self.learning_metrics['failed_resolutions']
        false_positives = self.learning_metrics['false_positives']
        
        return {
            'total_incidents': total,
            'successful_resolutions': successful,
            'failed_resolutions': failed,
            'false_positives': false_positives,
            'success_rate': (successful / total * 100) if total > 0 else 0,
            'false_positive_rate': (false_positives / total * 100) if total > 0 else 0,
            'model_updates': self.learning_metrics['model_updates']
        }
    
    def get_common_patterns(self, incident_type=None):
        """Get common patterns for incidents"""
        if incident_type:
            return self.incidents_db['patterns'].get(incident_type, {})
        
        return dict(self.incidents_db['patterns'])
    
    def get_recommended_actions(self, incident_type, historical_outcome=None):
        """Get recommended actions based on historical effectiveness"""
        patterns = self.incidents_db['patterns'].get(incident_type, {})
        action_effectiveness = patterns.get('effective_actions', {})
        
        # Sort actions by effectiveness
        sorted_actions = sorted(action_effectiveness.items(), key=lambda x: x[1], reverse=True)
        
        return [action for action, count in sorted_actions]
    
    def analyze_resolution_patterns(self, time_window_days=7):
        """Analyze resolution patterns over a time window"""
        cutoff = datetime.now() - timedelta(days=time_window_days)
        
        recent_incidents = [
            i for i in self.incidents_db['incidents']
            if datetime.fromisoformat(i['timestamp']) > cutoff
        ]
        
        if not recent_incidents:
            return {'message': 'No incidents in time window'}
        
        # Group by type
        by_type = defaultdict(list)
        for incident in recent_incidents:
            by_type[incident['type']].append(incident)
        
        patterns = {}
        for incident_type, incidents in by_type.items():
            outcomes = [i['outcome'] for i in incidents]
            success_count = outcomes.count('success')
            total = len(outcomes)
            
            patterns[incident_type] = {
                'count': total,
                'success_rate': (success_count / total * 100) if total > 0 else 0,
                'common_actions': self.get_recommended_actions(incident_type)[:3]
            }
        
        return {
            'time_window_days': time_window_days,
            'total_incidents': len(recent_incidents),
            'by_type': patterns,
            'overall_success_rate': (
                sum(1 for i in recent_incidents if i['outcome'] == 'success') / len(recent_incidents) * 100
            ) if recent_incidents else 0
        }
    
    def identify_improvements(self):
        """Identify areas for improvement"""
        improvements = []
        
        # Check success rate by incident type
        patterns = self.incidents_db.get('patterns', {})
        
        for incident_type, data in patterns.items():
            occurrences = data.get('occurrences', 0)
            if occurrences < 5:
                continue
            
            action_effectiveness = data.get('effective_actions', {})
            if action_effectiveness:
                # Check if there's a consistent pattern
                total = sum(action_effectiveness.values())
                success_rate = max(action_effectiveness.values()) / total if total > 0 else 0
                
                if success_rate < 0.5:
                    improvements.append({
                        'type': 'low_success_rate',
                        'incident_type': incident_type,
                        'current_success_rate': success_rate * 100,
                        'suggestion': 'Review and update remediation strategies'
                    })
        
        # Check for recurring incidents
        recent = datetime.now() - timedelta(days=1)
        recent_incidents = [
            i for i in self.incidents_db['incidents']
            if datetime.fromisoformat(i['timestamp']) > recent
        ]
        
        type_counts = defaultdict(int)
        for incident in recent_incidents:
            type_counts[incident['type']] += 1
        
        for incident_type, count in type_counts.items():
            if count > 3:
                improvements.append({
                    'type': 'recurring_incidents',
                    'incident_type': incident_type,
                    'count_last_24h': count,
                    'suggestion': 'Investigate root cause - may indicate underlying issue'
                })
        
        return improvements
    
    def export_learning_data(self, filepath='learning_data.json'):
        """Export learning data for external analysis"""
        export_data = {
            'export_timestamp': datetime.now().isoformat(),
            'metrics': self.learning_metrics,
            'patterns': self.incidents_db['patterns'],
            'model_weights': self.incidents_db['model_weights'],
            'recent_incidents': self.incidents_db['incidents'][-100:]  # Last 100
        }
        
        with open(filepath, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)
        
        self.logger.info(f"Exported learning data to {filepath}")
        return filepath
    
    def clear_old_data(self, days_to_keep=30):
        """Clear incidents older than specified days"""
        cutoff = datetime.now() - timedelta(days=days_to_keep)
        
        original_count = len(self.incidents_db['incidents'])
        
        self.incidents_db['incidents'] = [
            i for i in self.incidents_db['incidents']
            if datetime.fromisoformat(i['timestamp']) > cutoff
        ]
        
        removed = original_count - len(self.incidents_db['incidents'])
        
        if removed > 0:
            self._save_incidents_db()
            self.logger.info(f"Cleared {removed} incidents older than {days_to_keep} days")
        
        return removed

