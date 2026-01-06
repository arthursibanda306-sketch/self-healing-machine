"""
AI Analysis Engine Module
Performs root cause analysis using pattern recognition and machine learning.
"""

import json
import logging
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from datetime import datetime
from collections import Counter


class AIAnalyzer:
    def __init__(self, config_path='config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.logger = logging.getLogger(__name__)
        
        # Pattern recognition weights
        self.pattern_weights = {
            'cpu_spike': 0.3,
            'memory_growth': 0.25,
            'disk_growth': 0.15,
            'log_errors': 0.2,
            'service_status': 0.1
        }
        
        # Known root causes with their signatures
        self.root_cause_signatures = self._load_signatures()
        
        # ML model for classification
        self.classifier = None
        self.scaler = StandardScaler()
        self._init_classifier()
        
        # Incident history for learning
        self.incident_history = []
        
    def _load_signatures(self):
        """Load known root cause signatures"""
        return {
            'memory_leak': {
                'indicators': ['memory_percent > 80', 'memory_percent increasing', 'no_single_process > 20%'],
                'likely_actions': ['restart_service', 'scale_memory', 'investigate_processes'],
                'severity': 'high',
                'recovery_time': 'medium'
            },
            'cpu_spike': {
                'indicators': ['cpu_percent > 90', 'cpu_percent sudden', 'specific_process > 80%'],
                'likely_actions': ['restart_service', 'kill_process', 'scale_cpu'],
                'severity': 'high',
                'recovery_time': 'short'
            },
            'disk_full': {
                'indicators': ['disk_percent > 90', 'disk_percent increasing', 'log_files growing'],
                'likely_actions': ['cleanup_logs', 'scale_disk', 'archive_data'],
                'severity': 'critical',
                'recovery_time': 'medium'
            },
            'service_unresponsive': {
                'indicators': ['service not active', 'connection refused', 'timeout'],
                'likely_actions': ['restart_service', 'check_logs', 'reload_config'],
                'severity': 'high',
                'recovery_time': 'short'
            },
            'network_bottleneck': {
                'indicators': ['network_connections high', 'latency increase', 'packet_loss'],
                'likely_actions': ['restart_network', 'scale_bandwidth', 'check_firewall'],
                'severity': 'medium',
                'recovery_time': 'medium'
            },
            'configuration_error': {
                'indicators': ['recent_config_change', 'syntax_error', 'permission_denied'],
                'likely_actions': ['rollback_config', 'fix_permissions', 'reload_config'],
                'severity': 'high',
                'recovery_time': 'short'
            },
            'resource_exhaustion': {
                'indicators': ['all_resources_high', 'system_slow', 'timeouts'],
                'likely_actions': ['scale_horizontal', 'optimize_workload', 'queue_requests'],
                'severity': 'critical',
                'recovery_time': 'long'
            }
        }
    
    def _init_classifier(self):
        """Initialize ML classifier for incident classification"""
        # Train on synthetic data
        np.random.seed(42)
        
        # Generate training data: [cpu, memory, disk, network] -> incident_type
        n_samples = 200
        X = []
        y = []
        
        for _ in range(n_samples):
            if np.random.random() < 0.2:
                # High CPU incident
                X.append([np.random.uniform(85, 100), np.random.uniform(40, 70), 
                         np.random.uniform(30, 60), np.random.randint(50, 200)])
                y.append('cpu_spike')
            elif np.random.random() < 0.25:
                # Memory leak
                X.append([np.random.uniform(30, 60), np.random.uniform(85, 100), 
                         np.random.uniform(30, 60), np.random.randint(10, 50)])
                y.append('memory_leak')
            elif np.random.random() < 0.3:
                # Disk full
                X.append([np.random.uniform(20, 50), np.random.uniform(40, 60), 
                         np.random.uniform(85, 100), np.random.randint(10, 50)])
                y.append('disk_full')
            else:
                # Normal
                X.append([np.random.uniform(10, 50), np.random.uniform(20, 50), 
                         np.random.uniform(20, 50), np.random.randint(0, 30)])
                y.append('normal')
        
        X = np.array(X)
        y = np.array(y)
        
        # Normalize features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train classifier
        self.classifier = RandomForestClassifier(n_estimators=50, random_state=42)
        self.classifier.fit(X_scaled, y)
        
        self.logger.info("AI Analyzer classifier initialized")
    
    def analyze_root_cause(self, context):
        """
        Perform root cause analysis on the given context.
        
        Args:
            context: Context from ContextBuilder
            
        Returns:
            dict: Analysis results with root cause and recommendations
        """
        self.logger.info(f"Analyzing root cause for {context.get('incident_type')}")
        
        # 1. Pattern matching against known signatures
        pattern_match = self._match_patterns(context)
        
        # 2. ML classification
        ml_prediction = self._ml_classify(context)
        
        # 3. Statistical analysis
        statistical_analysis = self._statistical_analysis(context)
        
        # 4. Combine results
        analysis_result = {
            'timestamp': datetime.now().isoformat(),
            'incident_type': context.get('incident_type'),
            'ml_prediction': ml_prediction,
            'pattern_match': pattern_match,
            'statistical_analysis': statistical_analysis,
            'confidence_scores': self._calculate_confidence(pattern_match, ml_prediction),
            'root_causes': self._prioritize_root_causes(pattern_match, ml_prediction, statistical_analysis),
            'recommended_actions': self._generate_actions(pattern_match, ml_prediction),
            'severity': self._assess_severity(context, pattern_match, ml_prediction),
            'recovery_plan': self._create_recovery_plan(pattern_match, ml_prediction)
        }
        
        # Store for learning
        self.incident_history.append(analysis_result)
        
        self.logger.info(f"Analysis complete: {analysis_result['root_causes']}")
        return analysis_result
    
    def _match_patterns(self, context):
        """Match context against known error patterns"""
        matches = []
        metrics = context.get('current_metrics', {})
        deviation = context.get('metrics_deviation', {})
        
        for cause, signature in self.root_cause_signatures.items():
            match_score = 0
            matched_indicators = []
            
            for indicator in signature['indicators']:
                if self._check_indicator(indicator, metrics, deviation, context):
                    match_score += 1
                    matched_indicators.append(indicator)
            
            if matched_indicators:
                matches.append({
                    'cause': cause,
                    'score': match_score / len(signature['indicators']),
                    'matched_indicators': matched_indicators,
                    'severity': signature['severity'],
                    'recovery_time': signature['recovery_time']
                })
        
        # Sort by score
        matches.sort(key=lambda x: x['score'], reverse=True)
        return matches
    
    def _check_indicator(self, indicator, metrics, deviation, context):
        """Check if a specific indicator matches"""
        try:
            if '>' in indicator:
                metric, value = indicator.split('>')
                metric = metric.strip()
                value = float(value.strip())
                return metrics.get(metric, 0) > value
            elif '<' in indicator:
                metric, value = indicator.split('<')
                metric = metric.strip()
                value = float(value.strip())
                return metrics.get(metric, 0) < value
            elif 'increasing' in indicator:
                history = context.get('historical_metrics', [])
                if len(history) >= 3:
                    recent = [h.get('cpu_percent', 0) for h in history[-3:]]
                    return recent[-1] > recent[0] > recent[-2]
                return False
            elif 'sudden' in indicator:
                history = context.get('historical_metrics', [])
                if len(history) >= 2:
                    return abs(history[-1].get('cpu_percent', 0) - history[-2].get('cpu_percent', 0)) > 30
                return False
            elif 'specific_process' in indicator:
                processes = context.get('process_info', [])
                value = float(indicator.split('>')[1].replace('%', ''))
                return any(p.get('cpu_percent', 0) > value or p.get('memory_percent', 0) > value for p in processes)
            elif 'log_files growing' in indicator:
                log_analysis = context.get('log_analysis', [])
                return len(log_analysis) > 0
            elif 'all_resources_high' in indicator:
                return all(m > 80 for m in [metrics.get('cpu_percent', 0), 
                                              metrics.get('memory_percent', 0),
                                              metrics.get('disk_percent', 0)])
            else:
                # Check for keywords in logs
                if 'log_analysis' in context:
                    return any(indicator in str(context['log_analysis']).lower())
                return False
        except Exception as e:
            self.logger.debug(f"Error checking indicator {indicator}: {e}")
            return False
    
    def _ml_classify(self, context):
        """Use ML classifier to predict incident type"""
        metrics = context.get('current_metrics', {})
        
        features = np.array([[
            metrics.get('cpu_percent', 0),
            metrics.get('memory_percent', 0),
            metrics.get('disk_percent', 0),
            metrics.get('network_connections', 0)
        ]])
        
        features_scaled = self.scaler.transform(features)
        prediction = self.classifier.predict(features_scaled)[0]
        probabilities = self.classifier.predict_proba(features_scaled)[0]
        
        return {
            'predicted_type': prediction,
            'confidence': max(probabilities),
            'all_probabilities': dict(zip(self.classifier.classes_, probabilities))
        }
    
    def _statistical_analysis(self, context):
        """Perform statistical analysis on metrics"""
        history = context.get('historical_metrics', [])
        
        if len(history) < 3:
            return {'status': 'insufficient_data'}
        
        stats = {}
        for metric in ['cpu_percent', 'memory_percent', 'disk_percent']:
            values = [h.get(metric, 0) for h in history]
            if values:
                stats[metric] = {
                    'mean': np.mean(values),
                    'std': np.std(values),
                    'trend': 'increasing' if values[-1] > values[0] + np.std(values) else 
                             'decreasing' if values[-1] < values[0] - np.std(values) else 'stable',
                    'current_vs_avg': values[-1] - np.mean(values)
                }
        
        return {
            'status': 'analyzed',
            'statistics': stats,
            'anomaly_score': self._calculate_anomaly_score(stats)
        }
    
    def _calculate_anomaly_score(self, stats):
        """Calculate overall anomaly score from statistics"""
        score = 0
        weights = {'cpu_percent': 0.4, 'memory_percent': 0.35, 'disk_percent': 0.25}
        
        for metric, weight in weights.items():
            if metric in stats and stats[metric]['std'] > 0:
                deviation = abs(stats[metric]['current_vs_avg']) / stats[metric]['std']
                score += weight * min(deviation / 3, 1)  # Cap at 1
        
        return min(score, 1)
    
    def _calculate_confidence(self, pattern_match, ml_prediction):
        """Calculate overall confidence scores"""
        return {
            'pattern_confidence': pattern_match[0]['score'] if pattern_match else 0,
            'ml_confidence': ml_prediction['confidence'],
            'overall_confidence': (pattern_match[0]['score'] if pattern_match else 0) * 0.6 + 
                                   ml_prediction['confidence'] * 0.4
        }
    
    def _prioritize_root_causes(self, pattern_match, ml_prediction, statistical_analysis):
        """Prioritize root causes based on all analyses"""
        causes = []
        
        # Add pattern matches
        for match in pattern_match[:3]:
            causes.append({
                'cause': match['cause'],
                'source': 'pattern',
                'score': match['score'],
                'severity': match['severity'],
                'recovery_time': match['recovery_time']
            })
        
        # Add ML prediction if different
        ml_cause = ml_prediction['predicted_type']
        if not any(c['cause'] == ml_cause for c in causes):
            causes.append({
                'cause': ml_cause,
                'source': 'ml',
                'score': ml_prediction['confidence'],
                'severity': 'medium',
                'recovery_time': 'unknown'
            })
        
        # Sort by score
        causes.sort(key=lambda x: x['score'], reverse=True)
        return causes[:5]
    
    def _generate_actions(self, pattern_match, ml_prediction):
        """Generate recommended actions based on analysis"""
        actions = set()
        
        # Get actions from pattern matches
        for match in pattern_match:
            cause = match['cause']
            if cause in self.root_cause_signatures:
                actions.update(self.root_cause_signatures[cause]['likely_actions'])
        
        # Add actions based on ML prediction
        ml_cause = ml_prediction['predicted_type']
        if ml_cause in self.root_cause_signatures:
            actions.update(self.root_cause_signatures[ml_cause]['likely_actions'])
        
        # Always add monitoring
        actions.add('monitor')

        # Add safe self-healing actions
        safe_actions = ['clear_cache', 'rotate_logs', 'restart_python_modules', 'alert']
        actions.update(safe_actions)

        return list(actions)
    
    def _assess_severity(self, context, pattern_match, ml_prediction):
        """Assess overall severity"""
        metrics = context.get('current_metrics', {})
        
        # Calculate severity based on metrics
        severity_score = 0
        for metric, value in metrics.items():
            if metric in context.get('thresholds', {}):
                threshold = context['thresholds'][metric]
                if value > threshold:
                    severity_score += min((value - threshold) / threshold, 1)
        
        # Factor in pattern match severity
        if pattern_match:
            severity_map = {'low': 0.3, 'medium': 0.5, 'high': 0.7, 'critical': 1.0}
            severity_score = max(severity_score, severity_map.get(pattern_match[0]['severity'], 0.5))
        
        # Determine severity level
        if severity_score >= 0.8:
            return 'critical'
        elif severity_score >= 0.6:
            return 'high'
        elif severity_score >= 0.4:
            return 'medium'
        else:
            return 'low'
    
    def _create_recovery_plan(self, pattern_match, ml_prediction):
        """Create a step-by-step recovery plan"""
        plan = []
        
        # Immediate actions
        plan.append({
            'step': 1,
            'action': 'alert',
            'description': 'Send alert to administrators',
            'automated': True
        })
        
        # Primary remediation
        primary_causes = [c['cause'] for c in pattern_match[:2]]
        for i, cause in enumerate(primary_causes, start=2):
            if cause in self.root_cause_signatures:
                for action in self.root_cause_signatures[cause]['likely_actions'][:2]:
                    rollback_action = self._get_rollback_action(action)
                    plan.append({
                        'step': i,
                        'action': action,
                        'rollback': rollback_action,
                        'description': f'Apply {action} for {cause}',
                        'automated': True,
                        'cause': cause
                    })
        
        # Verification
        plan.append({
            'step': len(plan) + 1,
            'action': 'verify',
            'description': 'Verify system health after remediation',
            'automated': True
        })
        
        # Follow-up
        plan.append({
            'step': len(plan) + 1,
            'action': 'monitor',
            'description': 'Continue monitoring for recurrence',
            'automated': True
        })
        
        return plan

    def _get_rollback_action(self, action):
        """Get rollback action for a given action."""
        rollback_map = {
            'cleanup_logs': 'restore_logs',
            'clear_cache': 'restore_cache',
            'rotate_logs': 'unrotate_logs',
            'restart_python_modules': 'reload_modules',
            'restart_service': 'stop_service',
            'kill_process': 'restart_process',
            'reload_config': 'rollback_config'
        }
        return rollback_map.get(action, 'monitor')

    def learn_from_incident(self, incident_type, context, outcome):
        """Learn from incident outcomes to improve future analysis"""
        # This would update the model weights or patterns
        self.logger.info(f"Learning from incident: {incident_type}, outcome: {outcome}")
        
        # In a full implementation, this would:
        # 1. Update pattern weights based on outcome
        # 2. Retrain classifier with new data
        # 3. Update root cause signatures
        
        self.incident_history.append({
            'type': incident_type,
            'context': context,
            'outcome': outcome,
            'timestamp': datetime.now().isoformat()
        })

