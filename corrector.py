"""
Corrector Module
Question: What should be done?
Applies corrections based on detected errors.
"""

import subprocess
import json
import logging
import psutil


class Corrector:
    """Apply corrections for detected errors."""

    def __init__(self, config_path='config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.logger = logging.getLogger(__name__)

    def apply_correction(self, error_type):
        """Apply correction for the detected error type."""
        corrections = self.config['corrections']
        
        if error_type == 'high_cpu':
            self.restart_service(corrections['high_cpu']['service'])
        elif error_type == 'high_memory':
            self.kill_high_memory_process(corrections['high_memory']['threshold'])
        elif error_type == 'high_disk':
            self.cleanup_logs(corrections['high_disk']['path'], corrections['high_disk']['days'])
        else:
            self.logger.warning(f"No correction defined for {error_type}")
        
        # Send alert if enabled
        if self.config['alerting']['enabled']:
            self.send_alert(error_type)

    def restart_service(self, service):
        """Restart a specific service."""
        try:
            subprocess.run(['sudo', 'systemctl', 'restart', service], check=True)
            self.logger.info(f"Restarted {service} service")
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Failed to restart {service}: {e}")

    def kill_high_memory_process(self, threshold):
        """Kill the process with highest memory usage above threshold."""
        try:
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
                if proc.info['memory_percent'] > threshold:
                    processes.append(proc.info)
            
            processes.sort(key=lambda x: x['memory_percent'], reverse=True)
            
            if processes:
                pid = processes[0]['pid']
                subprocess.run(['kill', '-9', str(pid)], check=True)
                self.logger.info(f"Killed process {pid} ({processes[0]['name']}) for high memory")
        except Exception as e:
            self.logger.error(f"Failed to kill process: {e}")

    def cleanup_logs(self, path, days):
        """Remove old log files."""
        try:
            subprocess.run(
                ['find', path, '-name', '*.log', '-mtime', f'+{days}', '-delete'],
                check=True
            )
            self.logger.info(f"Cleaned up old log files in {path} older than {days} days")
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Failed to cleanup logs: {e}")

    def send_alert(self, error_type):
        """Send email alert."""
        import smtplib
        from email.mime.text import MIMEText
        alerting = self.config['alerting']
        
        try:
            msg = MIMEText(f"Alert: {error_type} detected on server.")
            msg['Subject'] = f"Self-Healing Alert: {error_type}"
            msg['From'] = alerting['sender_email']
            msg['To'] = alerting['receiver_email']
            
            server = smtplib.SMTP(alerting['smtp_server'], alerting['smtp_port'])
            server.starttls()
            server.login(alerting['sender_email'], alerting['password'])
            server.sendmail(alerting['sender_email'], alerting['receiver_email'], msg.as_string())
            server.quit()
            
            self.logger.info(f"Alert sent for {error_type}")
        except Exception as e:
            self.logger.error(f"Failed to send alert: {e}")

