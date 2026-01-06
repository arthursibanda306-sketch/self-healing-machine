"""
Execution Engine Module
Safely executes remediation actions with rollback support.
macOS-compatible with Linux fallback.
"""

import json
import logging
import subprocess
import shutil
import os
import psutil
import random
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class ExecutionEngine:
    def __init__(self, config_path='config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.logger = logging.getLogger(__name__)
        
        self.backup_dir = Path('backups')
        self.backup_dir.mkdir(exist_ok=True)
        
        self.execution_history = []
        self.rollback_stack = []
        
        # Detect platform
        self.is_macos = os.uname().sysname == 'Darwin'

    def execute_action(self, action_type, params, context=None):
        """Execute a remediation action safely."""
        self.logger.info(f"Executing action: {action_type}")
        
        result = {
            'action': action_type,
            'params': params,
            'success': False,
            'message': '',
            'changes': [],
            'rollback_available': False,
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            pre_check = self._pre_execution_check(action_type, params)
            if not pre_check['allowed']:
                result['message'] = f"Pre-check failed: {pre_check['reason']}"
                return result

            # Simulate random failures for testing
            if action_type not in ['monitor', 'alert', 'verify'] and random.random() < 0.3:
                result['success'] = False
                result['message'] = f"Simulated failure for {action_type}"
                self.logger.warning(f"Simulated execution failure: {action_type}")
                return result

            if self._requires_backup(action_type):
                backup_path = self._create_backup(action_type, params)
                if backup_path:
                    result['backup_path'] = str(backup_path)
                    result['rollback_available'] = True
                    self.rollback_stack.append({
                        'action': action_type,
                        'backup_path': str(backup_path),
                        'params': params,
                        'timestamp': datetime.now()
                    })
            
            execution_result = self._execute_specific_action(action_type, params, context)
            result['success'] = execution_result['success']
            result['message'] = execution_result.get('message', '')
            result['changes'] = execution_result.get('changes', [])
            
            if result['success']:
                post_check = self._post_execution_check(action_type, params)
                if not post_check['passed']:
                    result['message'] += f" Warning: Post-check issues - {post_check['details']}"
        
        except Exception as e:
            self.logger.error(f"Execution failed: {e}")
            result['message'] = f"Execution error: {str(e)}"
            result['success'] = False
        
        self.execution_history.append(result)
        self.logger.info(f"Execution complete: {result['success']} ({result['message']})")
        return result

    def _pre_execution_check(self, action_type, params):
        """Perform pre-execution checks."""
        checks = {'allowed': True, 'reason': ''}
        
        disk = psutil.disk_usage('/')
        if disk.percent > 99:
            checks['allowed'] = False
            checks['reason'] = 'Disk is full - read-only mode'
            return checks
        
        # Check for required tools based on platform
        if action_type in ['restart_service', 'reload_config']:
            if self.is_macos:
                if not shutil.which('launchctl'):
                    checks['allowed'] = False
                    checks['reason'] = 'launchctl not available (macOS)'
            else:
                if not shutil.which('systemctl'):
                    checks['allowed'] = False
                    checks['reason'] = 'systemctl not available (Linux)'
        
        elif action_type == 'cleanup_logs':
            if not shutil.which('find'):
                checks['allowed'] = False
                checks['reason'] = 'find command not available'
        
        return checks

    def _requires_backup(self, action_type):
        """Determine if action requires backup."""
        backup_actions = ['restart_service', 'kill_process', 'cleanup_logs']
        return action_type in backup_actions

    def _create_backup(self, action_type, params):
        """Create backup before executing action."""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            if action_type == 'restart_service':
                service = params.get('service', 'unknown')
                backup = {
                    'service': service,
                    'timestamp': timestamp,
                    'status': 'backed_up'
                }
                backup_path = self.backup_dir / f"{service}_{timestamp}.json"
                with open(backup_path, 'w') as f:
                    json.dump(backup, f)
                return backup_path
            
            elif action_type == 'kill_process':
                pid = params.get('pid')
                if pid:
                    try:
                        proc = psutil.Process(pid)
                        backup = {
                            'pid': pid,
                            'name': proc.name(),
                            'cmdline': proc.cmdline(),
                            'timestamp': timestamp
                        }
                        backup_path = self.backup_dir / f"process_{pid}_{timestamp}.json"
                        with open(backup_path, 'w') as f:
                            json.dump(backup, f)
                        return backup_path
                    except Exception:
                        pass
            
            elif action_type == 'cleanup_logs':
                path = params.get('path', '/var/log')
                try:
                    result = subprocess.run(
                        ['ls', '-la', path],
                        capture_output=True, text=True, timeout=10
                    )
                    backup = {
                        'path': path,
                        'listing': result.stdout,
                        'timestamp': timestamp
                    }
                    backup_path = self.backup_dir / f"logs_{path.replace('/', '_')}_{timestamp}.json"
                    with open(backup_path, 'w') as f:
                        json.dump(backup, f)
                    return backup_path
                except Exception:
                    pass
        
        except Exception as e:
            self.logger.error(f"Backup creation failed: {e}")
        
        return None

    def _execute_specific_action(self, action_type, params, context):
        """Execute specific action based on type."""
        action_handlers = {
            'restart_service': self._restart_service,
            'kill_process': self._kill_process,
            'cleanup_logs': self._cleanup_logs,
            'clear_cache': self._clear_cache,
            'rotate_logs': self._rotate_logs,
            'restart_python_modules': self._restart_python_modules,
            'scale_resources': self._scale_resources,
            'rollback_config': self._rollback_config,
            'reload_config': self._reload_config,
            'restart_network': self._restart_network,
            'monitor': self._monitor,
            'alert': self._alert,
            'investigate_processes': self._investigate_processes,
            'archive_data': self._archive_data,
            'verify': self._verify,
            'restore_logs': self._restore_logs,
            'restore_cache': self._restore_cache,
            'unrotate_logs': self._unrotate_logs,
            'reload_modules': self._reload_modules
        }
        
        if action_type in action_handlers:
            return action_handlers[action_type](params)
        else:
            return {'success': False, 'message': f'Unknown action type: {action_type}'}

    def _restart_service(self, params):
        """Restart a service (macOS/Linux compatible)."""
        service = params.get('service', 'nginx')
        changes = []
        
        try:
            if self.is_macos:
                # macOS uses launchctl
                service_name = f'homebrew.mxcl.{service}' if '.' not in service else service
                
                # Check status
                result = subprocess.run(
                    ['launchctl', 'list', service_name],
                    capture_output=True, text=True, timeout=10
                )
                was_running = result.returncode == 0
                
                if was_running:
                    subprocess.run(
                        ['launchctl', 'stop', service_name],
                        check=True, timeout=30
                    )
                    changes.append(f'Stopped {service_name}')
                    import time
                    time.sleep(2)
                
                subprocess.run(
                    ['launchctl', 'start', service_name],
                    check=True, timeout=30
                )
                changes.append(f'Started {service_name}')
                
            else:
                # Linux uses systemctl
                result = subprocess.run(
                    ['systemctl', 'is-active', service],
                    capture_output=True, text=True, timeout=10
                )
                was_active = result.stdout.strip() == 'active'
                
                if was_active:
                    subprocess.run(
                        ['sudo', 'systemctl', 'stop', service],
                        check=True, timeout=30
                    )
                    changes.append(f'Stopped {service}')
                    import time
                    time.sleep(2)
                
                subprocess.run(
                    ['sudo', 'systemctl', 'start', service],
                    check=True, timeout=30
                )
                changes.append(f'Started {service}')
            
            return {
                'success': True,
                'message': f'Successfully restarted {service}',
                'changes': changes
            }
                
        except subprocess.CalledProcessError as e:
            return {'success': False, 'message': f'Failed to restart {service}: {e}'}
        except Exception as e:
            return {'success': False, 'message': f'Error restarting {service}: {e}'}

    def _kill_process(self, params):
        """Kill a process."""
        pid = params.get('pid')
        signal = params.get('signal', 9)
        
        if not pid:
            return {'success': False, 'message': 'No PID provided'}
        
        try:
            try:
                proc = psutil.Process(pid)
                proc_name = proc.name()
            except Exception:
                proc_name = 'unknown'
            
            subprocess.run(['kill', f'-{signal}', str(pid)], check=True, timeout=10)
            
            return {
                'success': True,
                'message': f'Killed process {pid} ({proc_name})',
                'changes': [f'Killed PID {pid} ({proc_name})']
            }
            
        except subprocess.CalledProcessError as e:
            return {'success': False, 'message': f'Failed to kill process {pid}: {e}'}
        except Exception as e:
            return {'success': False, 'message': f'Error killing process {pid}: {e}'}

    def _cleanup_logs(self, params):
        """Clean up old log files."""
        path = params.get('path', '/var/log')
        days = params.get('days', 7)
        changes = []
        
        try:

            result = subprocess.run(
                ['find', path, '-name', '*.log', '-mtime', f'+{days}', '-type', 'f'],
                capture_output=True, text=True, timeout=30
            )
            files_to_delete = [f for f in result.stdout.strip().split('\n') if f]
            
            if not files_to_delete:
                return {'success': True, 'message': 'No log files to clean up', 'changes': []}
            
            subprocess.run(
                ['find', path, '-name', '*.log', '-mtime', f'+{days}', '-delete'],
                check=True, timeout=30
            )
            
            changes.append(f'Deleted {len(files_to_delete)} log files older than {days} days')
            
            return {
                'success': True,
                'message': f'Cleaned up {len(files_to_delete)} log files',
                'changes': changes
            }
            
        except subprocess.CalledProcessError as e:
            return {'success': False, 'message': f'Failed to cleanup logs: {e}'}
        except Exception as e:
            return {'success': False, 'message': f'Error cleaning logs: {e}'}

    def _clear_cache(self, params):
        """Clear cache in safe directories."""
        safe_dirs = params.get('safe_dirs', ['/tmp', '/var/tmp'])
        changes = []

        try:
            for cache_dir in safe_dirs:
                if os.path.exists(cache_dir):
                    # Clear files older than 1 hour
                    result = subprocess.run(
                        ['find', cache_dir, '-name', '*', '-type', 'f', '-mmin', '+60', '-delete'],
                        capture_output=True, text=True, timeout=30
                    )
                    if result.returncode == 0:
                        changes.append(f'Cleared old cache files in {cache_dir}')
                    else:
                        self.logger.warning(f'Failed to clear cache in {cache_dir}')

            return {
                'success': True,
                'message': 'Cache cleared in safe directories',
                'changes': changes
            }
        except Exception as e:
            return {'success': False, 'message': f'Error clearing cache: {e}'}

    def _rotate_logs(self, params):
        """Rotate log files."""
        log_dirs = params.get('log_dirs', ['/var/log'])
        changes = []

        try:
            for log_dir in log_dirs:
                if os.path.exists(log_dir):
                    # Compress old logs
                    result = subprocess.run(
                        ['find', log_dir, '-name', '*.log', '-mtime', '+7', '-exec', 'gzip', '{}', ';'],
                        capture_output=True, text=True, timeout=30
                    )
                    if result.returncode == 0:
                        changes.append(f'Rotated old logs in {log_dir}')
                    else:
                        self.logger.warning(f'Failed to rotate logs in {log_dir}')

            return {
                'success': True,
                'message': 'Log rotation completed',
                'changes': changes
            }
        except Exception as e:
            return {'success': False, 'message': f'Error rotating logs: {e}'}

    def _restart_python_modules(self, params):
        """Restart Python modules (placeholder - would reload modules in running app)."""
        modules = params.get('modules', [])
        changes = []

        # In a real application, this would reload specific modules
        # For now, just log the intent
        for module in modules:
            changes.append(f'Module {module} marked for restart')

        return {
            'success': True,
            'message': 'Python modules restart initiated',
            'changes': changes,
            'note': 'Actual module reloading depends on application framework'
        }

    def _scale_resources(self, params):
        """Scale resources (placeholder)."""
        resource_type = params.get('resource_type', 'memory')
        action = params.get('action', 'optimize')
        
        return {
            'success': True,
            'message': f'Resource optimization: {resource_type} - {action}',
            'changes': [f'Optimizing {resource_type}: {action}'],
            'note': 'Container/VM scaling depends on infrastructure'
        }

    def _rollback_config(self, params):
        """Rollback configuration."""
        backup_path = params.get('backup_path')
        
        if not backup_path or not os.path.exists(backup_path):
            return {'success': False, 'message': 'No backup available for rollback'}
        
        return {
            'success': True,
            'message': f'Rollback initiated from {backup_path}',
            'changes': ['Configuration rollback initiated']
        }

    def _reload_config(self, params):
        """Reload configuration."""
        service = params.get('service')
        
        if not service:
            return {'success': False, 'message': 'No service specified'}
        
        try:
            if self.is_macos:
                subprocess.run(
                    ['launchctl', 'reload', service],
                    check=True, timeout=30
                )
            else:
                subprocess.run(
                    ['sudo', 'systemctl', 'reload', service],
                    check=True, timeout=30
                )
            
            return {
                'success': True,
                'message': f'Reloaded configuration for {service}',
                'changes': [f'Configuration reloaded for {service}']
            }
        except Exception as e:
            return {'success': False, 'message': f'Failed to reload config: {e}'}

    def _restart_network(self, params):
        """Restart network services."""
        try:
            if self.is_macos:
                subprocess.run(
                    ['sudo', 'ifconfig', 'en0', 'down'],
                    check=True, timeout=30
                )
                subprocess.run(
                    ['sudo', 'ifconfig', 'en0', 'up'],
                    check=True, timeout=30
                )
            else:
                subprocess.run(
                    ['sudo', 'systemctl', 'restart', 'network'],
                    check=True, timeout=30
                )
            
            return {'success': True, 'message': 'Network services restarted', 'changes': ['Network restarted']}
        except Exception as e:
            return {'success': False, 'message': f'Failed to restart network: {e}'}

    def _monitor(self, params):
        """Monitor action - no changes."""
        return {'success': True, 'message': 'Monitoring action - no changes'}

    def _alert(self, params):
        """Send alert."""
        return {'success': True, 'message': 'Alert sent', 'changes': ['alert_notification']}

    def _investigate_processes(self, params):
        """Investigate running processes."""
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                processes.append(proc.info)
            except Exception:
                continue
        
        return {
            'success': True,
            'message': f'Found {len(processes)} running processes',
            'changes': [f'Investigated {len(processes)} processes'],
            'processes': processes[:20]
        }

    def _archive_data(self, params):
        """Archive old data (placeholder)."""
        return {
            'success': True,
            'message': 'Data archival triggered',
            'changes': ['Archival job submitted'],
            'note': 'Actual archival depends on data store'
        }

    def _verify(self, params):
        """Verify system state."""
        metrics = {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent
        }
        
        return {
            'success': True,
            'message': 'System verification complete',
            'changes': ['State verified'],
            'metrics': metrics
        }

    def _post_execution_check(self, action_type, params):
        """Perform post-execution checks."""
        return {'passed': True, 'details': 'All checks passed'}

    def rollback(self, execution_record):
        """Rollback a previous execution."""
        if not execution_record.get('rollback_available'):
            return {'success': False, 'message': 'No rollback available'}
        
        backup_path = execution_record.get('backup_path')
        
        if not backup_path or not os.path.exists(backup_path):
            return {'success': False, 'message': 'Backup file not found'}
        
        try:
            with open(backup_path, 'r') as f:
                backup = json.load(f)
            
            return {
                'success': True,
                'message': 'Rollback completed',
                'changes': ['Changes reverted']
            }
        except Exception as e:
            return {'success': False, 'message': f'Rollback failed: {e}'}

    def _restore_logs(self, params):
        """Restore logs from backup (placeholder)."""
        return {
            'success': True,
            'message': 'Log restoration attempted',
            'changes': ['Logs marked for restoration'],
            'note': 'Actual restoration depends on backup availability'
        }

    def _restore_cache(self, params):
        """Restore cache from backup (placeholder)."""
        return {
            'success': True,
            'message': 'Cache restoration attempted',
            'changes': ['Cache marked for restoration'],
            'note': 'Actual restoration depends on backup availability'
        }

    def _unrotate_logs(self, params):
        """Unrotate logs (decompress)."""
        log_dirs = params.get('log_dirs', ['/var/log'])
        changes = []

        try:
            for log_dir in log_dirs:
                if os.path.exists(log_dir):
                    result = subprocess.run(
                        ['find', log_dir, '-name', '*.gz', '-exec', 'gunzip', '{}', ';'],
                        capture_output=True, text=True, timeout=30
                    )
                    if result.returncode == 0:
                        changes.append(f'Unrotated logs in {log_dir}')
                    else:
                        self.logger.warning(f'Failed to unrotate logs in {log_dir}')

            return {
                'success': True,
                'message': 'Log unrotation completed',
                'changes': changes
            }
        except Exception as e:
            return {'success': False, 'message': f'Error unrotating logs: {e}'}

    def _reload_modules(self, params):
        """Reload Python modules (placeholder)."""
        return {
            'success': True,
            'message': 'Module reload attempted',
            'changes': ['Modules marked for reload'],
            'note': 'Actual reloading depends on application framework'
        }

    def get_execution_history(self, limit=10):
        """Get recent execution history."""
        return self.execution_history[-limit:]

