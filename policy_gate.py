"""
Policy Gate Module
Enforces safety rules and risk controls before executing corrections.
"""

import json
import logging
from datetime import datetime, timedelta
from enum import Enum


class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PolicyGate:
    def __init__(self, config_path='config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.logger = logging.getLogger(__name__)
        
        # Policy rules
        self.rules = self._load_rules()
        
        # Execution history for rate limiting
        self.execution_history = []
        
        # Maintenance windows
        self.maintenance_windows = self.config.get('policy', {}).get('maintenance_windows', [])
        
    def _load_rules(self):
        """Load policy rules from configuration"""
        default_rules = {
            # Rate limiting
            'max_corrections_per_hour': 5,
            'max_restarts_per_hour': 3,
            'min_time_between_restarts': 300,  # 5 minutes
            
            # Safety rules
            'allow_kill_process': True,
            'allow_restart_service': True,
            'allow_config_change': True,
            'allow_disk_cleanup': True,
            
            # Risk thresholds
            'critical_cpu_threshold': 99,
            'critical_memory_threshold': 98,
            'critical_disk_threshold': 98,
            
            # Maintenance mode
            'maintenance_mode': False,
            'maintenance_notify': True,
            
            # Approval requirements
            'require_approval_for_critical': True,
            'auto_approve_safe_actions': True,
            'safe_actions': ['cleanup_logs', 'clear_cache', 'rotate_logs', 'restart_python_modules', 'monitor', 'alert'],
            
            # Cooldown periods (seconds)
            'correction_cooldowns': {
                'restart_service': 300,
                'kill_process': 60,
                'cleanup_logs': 3600,
                'scale_resources': 600,
                'rollback_config': 900
            }
        }
        
        # Merge with config
        policy_config = self.config.get('policy', {})
        for key, value in policy_config.items():
            default_rules[key] = value
        
        return default_rules
    
    def evaluate_action(self, action_type, context, analysis_result):
        """
        Evaluate if an action should be allowed.
        
        Args:
            action_type: Type of action to evaluate
            context: Current system context
            analysis_result: Analysis from AI analyzer
            
        Returns:
            dict: Evaluation result with allowed status and reason
        """
        self.logger.info(f"Evaluating action: {action_type}")

        evaluation = {
            'action': action_type,
            'allowed': True,
            'reason': 'All checks passed',
            'risk_level': RiskLevel.LOW.value,
            'warnings': [],
            'conditions': []
        }

        # Safety check: block dangerous actions
        safety_check = self.evaluate_policy({'action': action_type})
        if not safety_check['approved']:
            evaluation['allowed'] = False
            evaluation['reason'] = safety_check['reason']
            evaluation['risk_level'] = RiskLevel.CRITICAL.value
            return evaluation
        
        # 1. Check maintenance mode
        if self.rules.get('maintenance_mode', False):
            if self.rules.get('maintenance_notify', True):
                evaluation['warnings'].append('System is in maintenance mode')
            # Still allow but warn
        
        # 2. Check rate limiting
        rate_check = self._check_rate_limit(action_type)
        if not rate_check['allowed']:
            evaluation['allowed'] = False
            evaluation['reason'] = rate_check['reason']
            evaluation['risk_level'] = RiskLevel.MEDIUM.value
            return evaluation
        evaluation['conditions'].append(rate_check)
        
        # 3. Check cooldowns
        cooldown_check = self._check_cooldown(action_type)
        if not cooldown_check['allowed']:
            evaluation['allowed'] = False
            evaluation['reason'] = cooldown_check['reason']
            evaluation['risk_level'] = RiskLevel.MEDIUM.value
            return evaluation
        evaluation['conditions'].append(cooldown_check)
        
        # 4. Check resource safety
        resource_check = self._check_resource_safety(context)
        if not resource_check['allowed']:
            evaluation['allowed'] = False
            evaluation['reason'] = resource_check['reason']
            evaluation['risk_level'] = RiskLevel.CRITICAL.value
            return evaluation
        evaluation['conditions'].append(resource_check)
        
        # 5. Assess risk
        risk_assessment = self._assess_risk(action_type, context, analysis_result)
        evaluation['risk_level'] = risk_assessment['level']
        evaluation['risk_factors'] = risk_assessment['factors']
        
        # 6. Check if action is safe
        if action_type not in self.rules.get('safe_actions', []) and \
           not self.rules.get('auto_approve_safe_actions', True):
            evaluation['allowed'] = evaluation['risk_level'] in [RiskLevel.LOW.value, RiskLevel.MEDIUM.value]
            if not evaluation['allowed']:
                evaluation['reason'] = 'High-risk action requires approval'
                evaluation['risk_level'] = RiskLevel.HIGH.value
        
        # 7. Check for critical severity override
        if analysis_result.get('severity') == 'critical':
            evaluation['warnings'].append('Critical severity - action prioritized')
        
        # 8. Record execution
        self.execution_history.append({
            'action': action_type,
            'timestamp': datetime.now(),
            'allowed': evaluation['allowed']
        })
        
        self.logger.info(f"Action evaluation complete: {evaluation['allowed']} ({evaluation['reason']})")
        return evaluation

    def evaluate_policy(self, fix):
        """Evaluate policy for safety - block dangerous actions"""
        action = fix.get('action', '')
        if action == "delete_database":
            return {"approved": False, "reason": "Unsafe action: delete_database is prohibited"}
        # Add more dangerous actions as needed
        dangerous_actions = ["delete_filesystem", "shutdown_system", "format_disk"]
        if action in dangerous_actions:
            return {"approved": False, "reason": f"Unsafe action: {action} is prohibited"}
        return {"approved": True}
    
    def _check_rate_limit(self, action_type):
        """Check if action exceeds rate limits"""
        now = datetime.now()
        cutoff = now - timedelta(hours=1)
        
        recent_executions = [
            e for e in self.execution_history
            if e['timestamp'] > cutoff and e['action'] == action_type
        ]
        
        # Get limit based on action type
        if action_type == 'restart_service':
            limit = self.rules.get('max_restarts_per_hour', 3)
        else:
            limit = self.rules.get('max_corrections_per_hour', 5)
        
        if len(recent_executions) >= limit:
            return {
                'allowed': False,
                'reason': f"Rate limit exceeded: {len(recent_executions)} {action_type} in last hour"
            }
        
        return {'allowed': True, 'count': len(recent_executions)}
    
    def _check_cooldown(self, action_type):
        """Check if action is in cooldown period"""
        cooldowns = self.rules.get('correction_cooldowns', {})
        cooldown_time = cooldowns.get(action_type, 0)
        
        if cooldown_time == 0:
            return {'allowed': True}
        
        now = datetime.now()
        cutoff = now - timedelta(seconds=cooldown_time)
        
        recent = [
            e for e in self.execution_history
            if e['timestamp'] > cutoff and e['action'] == action_type
        ]
        
        if recent:
            last_execution = max(recent, key=lambda x: x['timestamp'])
            time_since = (now - last_execution['timestamp']).total_seconds()
            remaining = cooldown_time - time_since
            return {
                'allowed': False,
                'reason': f"Cooldown active: {remaining:.0f}s remaining"
            }
        
        return {'allowed': True}
    
    def _check_resource_safety(self, context):
        """Check if system resources are safe for action"""
        metrics = context.get('current_metrics', {})
        
        # Critical resource check
        if metrics.get('cpu_percent', 0) > self.rules.get('critical_cpu_threshold', 99):
            return {
                'allowed': False,
                'reason': 'CPU at critical level - avoiding additional load'
            }
        
        if metrics.get('memory_percent', 0) > self.rules.get('critical_memory_threshold', 98):
            return {
                'allowed': False,
                'reason': 'Memory at critical level - avoiding additional load'
            }
        
        if metrics.get('disk_percent', 0) > self.rules.get('critical_disk_threshold', 98):
            return {
                'allowed': False,
                'reason': 'Disk at critical level - read-only mode'
            }
        
        return {'allowed': True}
    
    def _assess_risk(self, action_type, context, analysis_result):
        """Assess risk level for the action"""
        risk_factors = []
        risk_score = 0
        
        # Action-specific risk
        action_risks = {
            'restart_service': 0.3,
            'kill_process': 0.6,
            'cleanup_logs': 0.1,
            'scale_resources': 0.4,
            'rollback_config': 0.5,
            'modify_config': 0.7,
            'restart_system': 0.9
        }
        
        risk_score += action_risks.get(action_type, 0.5)
        risk_factors.append(f"Action risk: {action_type}")
        
        # Severity-based risk
        severity = analysis_result.get('severity', 'low')
        severity_risk = {'low': 0, 'medium': 0.1, 'high': 0.2, 'critical': 0.3}
        risk_score += severity_risk.get(severity, 0)
        risk_factors.append(f"Severity: {severity}")
        
        # Resource impact risk
        metrics = context.get('current_metrics', {})
        if metrics.get('memory_percent', 0) > 90:
            risk_score += 0.1
            risk_factors.append("High memory usage")
        
        if metrics.get('cpu_percent', 0) > 90:
            risk_score += 0.1
            risk_factors.append("High CPU usage")
        
        # Determine risk level
        if risk_score >= 0.7:
            level = RiskLevel.CRITICAL.value
        elif risk_score >= 0.5:
            level = RiskLevel.HIGH.value
        elif risk_score >= 0.3:
            level = RiskLevel.MEDIUM.value
        else:
            level = RiskLevel.LOW.value
        
        return {'level': level, 'score': risk_score, 'factors': risk_factors}
    
    def request_approval(self, action_type, context, evaluation):
        """Request human approval for restricted actions"""
        self.logger.warning(f"Approval required for: {action_type}")
        
        # In a full implementation, this would:
        # 1. Send notification to admins (email, Slack, etc.)
        # 2. Wait for approval response
        # 3. Update evaluation based on response
        
        approval_request = {
            'action': action_type,
            'timestamp': datetime.now().isoformat(),
            'context': context,
            'evaluation': evaluation,
            'status': 'pending',
            'approvers': []
        }
        
        return approval_request
    
    def set_maintenance_mode(self, enabled, reason=""):
        """Enable or disable maintenance mode"""
        self.rules['maintenance_mode'] = enabled
        
        if enabled:
            self.logger.info(f"Maintenance mode enabled: {reason}")
        else:
            self.logger.info("Maintenance mode disabled")
        
        return True
    
    def get_policy_status(self):
        """Get current policy status"""
        return {
            'maintenance_mode': self.rules.get('maintenance_mode', False),
            'rate_limits': {
                'max_corrections_per_hour': self.rules.get('max_corrections_per_hour'),
                'max_restarts_per_hour': self.rules.get('max_restarts_per_hour')
            },
            'safety_rules': {
                'allow_kill_process': self.rules.get('allow_kill_process'),
                'allow_restart_service': self.rules.get('allow_restart_service'),
                'allow_config_change': self.rules.get('allow_config_change')
            },
            'recent_executions': len([
                e for e in self.execution_history
                if e['timestamp'] > datetime.now() - timedelta(hours=1)
            ])
        }

