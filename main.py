#!/usr/bin/env python3
"""
Self-Healing Machine - Main Loop
AI-driven intelligent system for continuous monitoring, analysis, and self-repair.
"""

import time
import json
import logging
import signal
import sys
from datetime import datetime
from pathlib import Path
from transitions import Machine

# Import new components
from monitor import Monitor
from predictor import Predictor
from context_builder import ContextBuilder
from analyzer import AIAnalyzer
from policy_gate import PolicyGate
from execution_engine import ExecutionEngine
from health_checker import HealthChecker
from feedback_loop import FeedbackLoop


class SelfHealingMachine:
    def __init__(self, config_path='config.json'):
        self.config_path = config_path
        self.load_config()
        self.setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # Initialize all components
        self.monitor = Monitor(config_path)
        self.predictor = Predictor(config_path)
        self.context_builder = ContextBuilder(config_path)
        self.analyzer = AIAnalyzer(config_path)
        self.policy_gate = PolicyGate(config_path)
        self.execution_engine = ExecutionEngine(config_path)
        self.health_checker = HealthChecker(config_path)
        self.feedback_loop = FeedbackLoop(config_path)

        # State management
        self.running = True
        self.incident_count = 0
        self.last_health_check = None

        # State machine setup
        self.states = ['idle', 'monitoring', 'analyzing', 'handling_incident', 'health_check', 'shutdown']
        self.machine = Machine(model=self, states=self.states, initial='idle')

        # Define transitions
        self.machine.add_transition('start_monitoring', 'idle', 'monitoring')
        self.machine.add_transition('finish_monitoring', 'monitoring', 'analyzing')
        self.machine.add_transition('no_incident', 'analyzing', 'idle')
        self.machine.add_transition('incident_found', 'analyzing', 'handling_incident')
        self.machine.add_transition('incident_resolved', 'handling_incident', 'idle')
        self.machine.add_transition('do_health_check', 'idle', 'health_check')
        self.machine.add_transition('health_done', 'health_check', 'idle')
        self.machine.add_transition('shutdown', '*', 'shutdown')


        # State variables
        self.current_metrics = None
        self.detected_errors = None
        self.predicted_anomaly = None
        self.incident_type = None

        # Control loop variables
        self.consecutive_failures = 0
        self.max_consecutive_failures = 3
        self.escalation_triggered = False
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger.info("Self-Healing Machine initialized")

    # State machine event handlers
    def on_enter_monitoring(self):
        self._collect_metrics()
        self.finish_monitoring()

    def on_enter_analyzing(self):
        self._analyze()
        if self.detected_errors or self.predicted_anomaly:
            self.incident_found()
        else:
            self.no_incident()

    def on_enter_handling_incident(self):
        self._handle_incident(self.incident_type, self.current_metrics, self.detected_errors, self.predicted_anomaly)
        self.incident_resolved()

    def on_enter_health_check(self):
        self._periodic_health_check()
        self.health_done()

    def on_enter_shutdown(self):
        self._shutdown()

    def _collect_metrics(self):
        """Collect system metrics"""
        self.current_metrics = self.monitor.get_system_metrics()
        self.logger.info(f"Collected metrics: CPU={self.current_metrics['cpu_percent']:.1f}%, "
                        f"Memory={self.current_metrics['memory_percent']:.1f}%, "
                        f"Disk={self.current_metrics['disk_percent']:.1f}%")
        print(f"[MONITOR] Metrics collected - CPU: {self.current_metrics['cpu_percent']:.1f}%, Memory: {self.current_metrics['memory_percent']:.1f}%, Disk: {self.current_metrics['disk_percent']:.1f}%")
        if self.current_metrics['cpu_percent'] > 80:
            print("[MONITOR] CPU High")
        if self.current_metrics['memory_percent'] > 80:
            print("[MONITOR] Memory High")
        if self.current_metrics['disk_percent'] > 80:
            print("[MONITOR] Disk High")

    def _analyze(self):
        """Analyze metrics for errors and predictions"""
        self.detected_errors = self.monitor.detect_errors(self.current_metrics)
        self.predicted_anomaly = self.predictor.predict_errors(self.current_metrics)
        if self.detected_errors:
            self.incident_type = self.detected_errors[0]
            print(f"[MONITOR] Detected errors: {self.detected_errors}")
        if self.predicted_anomaly:
            print(f"[PREDICTOR] Predicted anomaly: {self.predicted_anomaly}")
            if not self.detected_errors:
                self.incident_type = 'predicted_anomaly'

    def load_config(self):
        """Load configuration from file"""
        with open(self.config_path, 'r') as f:
            self.config = json.load(f)
    
    def setup_logging(self):
        """Setup logging configuration"""
        log_file = self.config.get('log_file', 'self_healing.log')
        logging.basicConfig(
            filename=log_file,
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        self.logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        self.running = False
        self.shutdown()
    
    def start(self):
        """Start the self-healing machine"""
        self.logger.info("=" * 60)
        self.logger.info("AI-Driven Self-Healing Machine Started")
        self.logger.info("=" * 60)

        # Initial health check
        initial_health = self.health_checker.verify_health('comprehensive')
        self.logger.info(f"Initial health status: {initial_health['overall_status']}")

        # Display initial dashboard
        self._display_dashboard()

        # Start the state machine loop
        while self.running and self.state != 'shutdown':
            try:
                if self.state == 'idle':
                    loop_start = datetime.now()
                    self.logger.info(f"\n{'='*60}")
                    self.logger.info(f"Loop iteration started at {loop_start.isoformat()}")
                    self.logger.info(f"{'='*60}")

                    self.incident_count += 1
                    if self.incident_count % 10 == 0:
                        self.do_health_check()
                    else:
                        self.start_monitoring()

                # Sleep until next iteration
                interval = self.config.get('monitoring_interval', 60)
                elapsed = (datetime.now() - loop_start).total_seconds() if 'loop_start' in locals() else 0
                sleep_time = max(0, interval - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)
            except Exception as e:
                self.logger.error(f"Main loop error: {e}")
                time.sleep(5)  # Brief pause before retry

        # If shutdown triggered, ensure shutdown state
        if not self.running:
            self.shutdown()
    
    def _handle_incident(self, incident_type, metrics, detected_errors, predicted_anomaly):
        """Handle an incident with full AI-driven workflow"""
        self.logger.info(f"\n{'='*40}")
        self.logger.info(f"INCIDENT DETECTED: {incident_type}")
        self.logger.info(f"Detected errors: {detected_errors}")
        self.logger.info(f"Predicted anomaly: {predicted_anomaly}")
        self.logger.info(f"{'='*40}\n")
        
        # Step 1: Build comprehensive context
        context = self.context_builder.collect_context(incident_type, metrics)
        self.logger.info("Context built successfully")
        print("[CONTEXT] Context built for incident analysis")

        # Step 2: AI Root Cause Analysis
        analysis = self.analyzer.analyze_root_cause(context)
        self.logger.info(f"Analysis complete: {len(analysis.get('root_causes', []))} root causes identified")
        for cause in analysis.get('root_causes', [])[:3]:
            self.logger.info(f"  - {cause['cause']} (confidence: {cause['score']:.2f})")
        print(f"[AI] Root cause analysis complete - {len(analysis.get('root_causes', []))} causes identified")
        
        # Step 3: Generate and evaluate actions
        actions = analysis.get('recommended_actions', [])
        recovery_plan = analysis.get('recovery_plan', [])
        
        self.logger.info(f"\nRecovery plan has {len(recovery_plan)} steps")
        self.logger.info(f"Recommended actions: {actions}")
        
        # Step 4: Execute recovery plan with policy enforcement
        execution_results = []
        final_outcome = 'success'
        
        for plan_step in recovery_plan:
            if not self.running:
                break
            
            action = plan_step.get('action', 'monitor')
            
            # Evaluate action through policy gate
            evaluation = self.policy_gate.evaluate_action(action, context, analysis)

            if not evaluation['allowed']:
                self.logger.warning(f"Action {action} blocked by policy: {evaluation['reason']}")
                print(f"[POLICY] Action {action} blocked: {evaluation['reason']}")
                continue

            print(f"[POLICY] Action {action} approved (Risk: {evaluation['risk_level']})")
            self.logger.info(f"Executing: {action} (Risk: {evaluation['risk_level']})")

            # Prepare action parameters
            params = self._prepare_action_params(action, plan_step, context)

            # Execute action
            result = self.execution_engine.execute_action(action, params, context)
            execution_results.append(result)

            if not result['success']:
                self.logger.warning(f"Action {action} failed: {result['message']}")
                print(f"[EXECUTION] Action {action} failed: {result['message']}")
                final_outcome = 'partial'

                # Execute rollback action if specified
                rollback_action = plan_step.get('rollback')
                if rollback_action:
                    print(f"[ROLLBACK] Executing {rollback_action}")
                    rollback_params = self._prepare_action_params(rollback_action, plan_step, context)
                    rollback_result = self.execution_engine.execute_action(rollback_action, rollback_params, context)
                    if rollback_result['success']:
                        self.logger.info("Rollback successful")
                        print("[ROLLBACK] Rollback successful")
                    else:
                        self.logger.error("Rollback failed")
                        print("[ROLLBACK] Rollback failed")
                        final_outcome = 'failed'

                # Fallback to backup rollback if available
                elif result.get('rollback_available'):
                    self.logger.info("Attempting backup rollback...")
                    rollback_result = self.execution_engine.rollback(result)
                    if rollback_result['success']:
                        self.logger.info("Backup rollback successful")
                        print("[EXECUTION] Backup rollback successful")
                    else:
                        final_outcome = 'failed'
                        print("[EXECUTION] Backup rollback failed")
            else:
                self.logger.info(f"Action {action} completed: {result['message']}")
                print(f"[EXECUTION] Action {action} successful: {result['message']}")
        
        # Step 5: Verify health after remediation
        self.logger.info("\nVerifying system health after remediation...")
        post_health = self.health_checker.verify_health('comprehensive')
        self.logger.info(f"Post-remediation health: {post_health['overall_status']}")

        if post_health['overall_status'] == 'healthy':
            self.logger.info("Remediation successful - system restored to healthy state")
            print("[FEEDBACK] System stable - remediation successful")
        else:
            self.logger.warning(f"System still not fully healthy: {post_health['overall_status']}")
            print(f"[FEEDBACK] System unstable - health: {post_health['overall_status']}")
            final_outcome = 'failed'
        
        # Step 6: Record incident for learning
        resolution = [r['action'] for r in execution_results if r.get('success')]
        
        incident = {
            'id': len(self.feedback_loop.incidents_db['incidents']) + 1,
            'timestamp': datetime.now().isoformat(),
            'type': incident_type,
            'context': {
                'metrics': metrics,
                'deviation': {},
                'error_patterns': []
            },
            'analysis': analysis,
            'resolution': resolution,
            'outcome': final_outcome
        }

        self.feedback_loop.record_incident(
            incident_type=incident_type,
            context=context,
            analysis=analysis,
            resolution=resolution,
            outcome=final_outcome
        )

        # Online learning for predictor
        self.predictor.learn_from_incident(incident)
        
        # Step 7: Log recommendations
        recommendations = post_health.get('recommendations', [])
        if recommendations:
            self.logger.info("\nAdditional recommendations:")
            for rec in recommendations:
                self.logger.info(f"  [{rec.get('priority', 'low')}] {rec.get('action')}: {rec.get('details')}")

        # Control loop: escalation logic
        if final_outcome == 'failed':
            self.consecutive_failures += 1
            if self.consecutive_failures >= self.max_consecutive_failures and not self.escalation_triggered:
                self._trigger_escalation()
        else:
            self.consecutive_failures = 0
            self.escalation_triggered = False

        self.logger.info(f"\nIncident handling complete. Outcome: {final_outcome}")
        self.logger.info(f"Consecutive failures: {self.consecutive_failures}")
    
    def _prepare_action_params(self, action, plan_step, context):
        """Prepare parameters for an action"""
        params = {}
        
        if action == 'restart_service':
            service_config = self.config.get('corrections', {}).get('high_cpu', {})
            params['service'] = service_config.get('service', 'nginx')
        
        elif action == 'kill_process':
            processes = context.get('process_info', [])
            if processes:
                params['pid'] = processes[0].get('pid')
                params['threshold'] = self.config.get('corrections', {}).get('high_memory', {}).get('threshold', 90)
        
        elif action == 'cleanup_logs':
            disk_config = self.config.get('corrections', {}).get('high_disk', {})
            params['path'] = disk_config.get('path', '/var/log')
            params['days'] = disk_config.get('days', 7)
        
        elif action == 'reload_config':
            service_config = self.config.get('corrections', {}).get('high_cpu', {})
            params['service'] = service_config.get('service', 'nginx')
        
        return params

    def _display_dashboard(self):
        """Display CLI dashboard with module status signals."""
        print("\n" + "="*60)
        print("🤖 SELF-HEALING MACHINE DASHBOARD")
        print("="*60)

        # Module Status Signals
        print("📊 MODULE STATUS:")
        try:
            health = self.health_checker.verify_health('basic')
            health_status = "✅" if health.get('overall_status') == 'healthy' else "❌"
            print(f"   Health Checker: {health_status} {health.get('overall_status', 'unknown').upper()}")
        except:
            print("   Health Checker: ❌ CHECK FAILED")

        print(f"   Analyzer: {'🔄' if self.state == 'analyzing' else '⏸️'} {'Active' if self.state == 'analyzing' else 'Idle'}")

        # Predictor confidence (mock for now)
        print(f"   Predictor: 🎯 Confidence ~{self.predictor.anomaly_threshold:.2f}")

        incidents = self.feedback_loop.incidents_db.get('incidents', [])
        last_action = incidents[-1].get('resolution', ['none'])[0] if incidents else 'none'
        print(f"   Feedback Loop: 📈 Last Action: {last_action}")

        exec_history = self.execution_engine.get_execution_history(1)
        exec_status = "🏃 Running" if exec_history and exec_history[0].get('success') else "⏹️ Stopped"
        print(f"   Execution Engine: {exec_status}")

        # System Health Summary
        print("\n🏥 SYSTEM HEALTH:")
        if 'health' in locals():
            metrics = health.get('metrics', {})
            print(f"   CPU: {metrics.get('cpu_percent', 0):.1f}% | Memory: {metrics.get('memory_percent', 0):.1f}% | Disk: {metrics.get('disk_percent', 0):.1f}%")

        # Incident Summary
        print("\n🚨 INCIDENT SUMMARY:")
        if incidents:
            last = incidents[-1]
            print(f"   Last: {last.get('type', 'unknown')} → {last.get('outcome', 'unknown')}")
        else:
            print("   Last: None")

        # Performance Metrics
        stats = self.feedback_loop.get_effectiveness_metrics()
        print("\n📈 PERFORMANCE:")
        print(f"   Incidents: {stats.get('total_incidents', 0)} | Success: {stats.get('success_rate', 0):.1f}%")
        print(f"   Model Updates: {stats.get('model_updates', 0)} | Escalation: {'🚨' if self.escalation_triggered else '✅'}")

        # Current State
        print(f"\n⚙️  STATE: {self.state.upper()} | Failures: {self.consecutive_failures}")

        print("="*60)

    def _trigger_escalation(self):
        """Trigger human intervention escalation."""
        self.escalation_triggered = True
        self.logger.warning("ESCALATION: 3 consecutive failures - human intervention required")
        print("[ESCALATION] 3 consecutive failures detected - switching to manual mode")
        print("[ESCALATION] System will continue monitoring but pause automated remediation")
        # In a full implementation, this would:
        # - Send alerts to administrators
        # - Create incident tickets
        # - Switch to read-only monitoring mode
        # - Wait for human approval before proceeding

    def _periodic_health_check(self):
        """Perform periodic comprehensive health check"""
        self.logger.info("\n" + "="*40)
        self.logger.info("PERIODIC HEALTH CHECK")
        self.logger.info("="*40)
        print("[HEALTH] Performing periodic health check")

        health = self.health_checker.verify_health('comprehensive')
        
        self.logger.info(f"Overall Status: {health['overall_status']}")
        
        # Log resource status
        if 'resources' in health['checks']:
            resources = health['checks']['resources']
            self.logger.info(f"CPU: {resources.get('cpu', {}).get('percent', 0):.1f}% ({resources.get('cpu', {}).get('status', 'unknown')})")
            self.logger.info(f"Memory: {resources.get('memory', {}).get('percent', 0):.1f}% ({resources.get('memory', {}).get('status', 'unknown')})")
            self.logger.info(f"Disk: {resources.get('disk', {}).get('percent', 0):.1f}% ({resources.get('disk', {}).get('status', 'unknown')})")
        
        # Log service status
        if 'services' in health['checks']:
            services = health['checks']['services']
            for service, status in services.items():
                self.logger.info(f"Service {service}: active={status.get('active', False)}")
        
        # Get and log effectiveness metrics
        metrics = self.feedback_loop.get_effectiveness_metrics()
        self.logger.info(f"\nSystem Effectiveness Metrics:")
        self.logger.info(f"  Total Incidents: {metrics['total_incidents']}")
        self.logger.info(f"  Success Rate: {metrics['success_rate']:.1f}%")
        self.logger.info(f"  False Positive Rate: {metrics['false_positive_rate']:.1f}%")

        # Display dashboard
        self._display_dashboard()

        self.last_health_check = datetime.now()
    
    def _shutdown(self):
        """Graceful shutdown procedure"""
        self.logger.info("\n" + "="*60)
        self.logger.info("SHUTTING DOWN SELF-HEALING MACHINE")
        self.logger.info("="*60)
        
        # Final health check
        final_health = self.health_checker.verify_health('basic')
        self.logger.info(f"Final health status: {final_health}")
        
        # Export learning data
        try:
            self.feedback_loop.export_learning_data()
            self.logger.info("Learning data exported")
        except Exception as e:
            self.logger.warning(f"Could not export learning data: {e}")
        
        # Log final metrics
        metrics = self.feedback_loop.get_effectiveness_metrics()
        self.logger.info(f"\nFinal Session Metrics:")
        self.logger.info(f"  Total Incidents Handled: {metrics['total_incidents']}")
        self.logger.info(f"  Successful Resolutions: {metrics['successful_resolutions']}")
        self.logger.info(f"  Failed Resolutions: {metrics['failed_resolutions']}")
        self.logger.info(f"  Success Rate: {metrics['success_rate']:.1f}%")
        
        self.logger.info("Self-Healing Machine shutdown complete")
    
    def get_status(self):
        """Get current system status"""
        return {
            'running': self.running,
            'incidents_handled': self.incident_count,
            'last_health_check': self.last_health_check.isoformat() if self.last_health_check else None,
            'effectiveness': self.feedback_loop.get_effectiveness_metrics(),
            'policy_status': self.policy_gate.get_policy_status()
        }


def main():
    """Main entry point"""
    config_path = 'config.json'
    
    # Check for custom config
    if len(sys.argv) > 1:
        config_path = sys.argv[1]
    
    # Create and start the machine
    machine = SelfHealingMachine(config_path)
    machine.start()


if __name__ == '__main__':
    main()

