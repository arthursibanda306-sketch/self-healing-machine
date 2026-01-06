from fastapi import FastAPI
from pydantic import BaseModel
from health_checker import HealthChecker
from feedback_loop import FeedbackLoop
from policy_gate import PolicyGate
import time

app = FastAPI()
system_state = {}

class PhoneSignal(BaseModel):
    source: str
    value: str

@app.post("/signal")
async def receive_signal(data: PhoneSignal):
    system_state[data.source] = data.value
    return {"status": "received"}

@app.get("/state")
async def get_state():
    return system_state

@app.get("/status")
async def get_system_status():
    """Get real-time system status from components"""
    try:
        # Create temporary instances for status checking
        health_checker = HealthChecker()
        feedback_loop = FeedbackLoop()
        policy_gate = PolicyGate()

        health = health_checker.verify_health('basic')
        metrics = feedback_loop.get_effectiveness_metrics()
        policy = policy_gate.get_policy_status()

        status = {
            "timestamp": time.time(),
            "health": {
                "status": health.get('overall_status', 'unknown'),
                "cpu": health.get('metrics', {}).get('cpu_percent', 0),
                "memory": health.get('metrics', {}).get('memory_percent', 0),
                "disk": health.get('metrics', {}).get('disk_percent', 0)
            },
            "learning": {
                "total_incidents": metrics.get('total_incidents', 0),
                "success_rate": metrics.get('success_rate', 0),
                "model_updates": metrics.get('model_updates', 0)
            },
            "policy": {
                "maintenance_mode": policy.get('maintenance_mode', False),
                "recent_executions": policy.get('recent_executions', 0)
            },
            "system_state": "running"
        }
        return status
    except Exception as e:
        return {"error": str(e), "system_state": "error"}
