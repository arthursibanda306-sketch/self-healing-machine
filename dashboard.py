from rich.console import Console
from rich.table import Table
from rich.live import Live
import time
import random

console = Console()

def generate_status():
    return {
        "Health Checker": random.choice(["OK", "FAIL"]),
        "Analyzer": random.choice(["Running", "Idle"]),
        "Predictor": f"{random.randint(70, 99)}%",
        "Policy Gate": "Approved",
        "Execution Engine": random.choice(["Running", "Stopped"]),
        "Feedback Loop": "Listening"
    }

def build_table(status):
    table = Table(title="AI Self-Healing System Dashboard")

    table.add_column("Module", style="cyan", no_wrap=True)
    table.add_column("Status", style="green")

    for module, state in status.items():
        table.add_row(module, state)

    return table

with Live(build_table(generate_status()), refresh_per_second=2, console=console):
    while True:
        time.sleep(1)