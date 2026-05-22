from app.services.aws.client import get_boto3_client
from datetime import datetime
import time

def get_recent_logs(instance_id: str, limit: int = 50):
    """
    In a real scenario, this uses boto3 logs.filter_log_events.
    Here we mock a stream that includes some HTTP errors to demonstrate AI Analysis.
    """
    now = datetime.utcnow()
    return [
        {"timestamp": now.isoformat(), "message": "Starting application daemon...", "level": "INFO"},
        {"timestamp": now.isoformat(), "message": f"Connected to backend services for {instance_id}", "level": "INFO"},
        {"timestamp": now.isoformat(), "message": "GET /api/v1/health 200 OK", "level": "INFO"},
        {"timestamp": now.isoformat(), "message": "Exception: 404 Not Found at /var/www/html/index.html", "level": "ERROR"},
        {"timestamp": now.isoformat(), "message": "Warning: High memory consumption detected (>85%)", "level": "WARN"},
        {"timestamp": now.isoformat(), "message": "Database Connection Refused. 500 Internal Server Error", "level": "ERROR"},
    ]

def analyze_log_error(message: str):
    """
    Simulates an AI engine inspecting log messages for known failure states.
    Returns a remediation suggestion dictionary if an error is detected.
    """
    msg_lower = message.lower()
    if "404" in msg_lower:
        return {
            "root_cause": "The web server could not find the requested file path.",
            "remediation_steps": "1. Check if the recent deployment moved the files (e.g. from /var/www/html to /var/www/application).\n2. Verify Nginx/Apache configuration points to the correct DocumentRoot.\n3. Consider executing a Rollback to the previous stable state."
        }
    if "500" in msg_lower or "connection refused" in msg_lower:
        return {
            "root_cause": "The application crashed while trying to connect to a downstream database or service.",
            "remediation_steps": "1. Verify if the associated RDS/Database instance is running.\n2. Check VPC Security Groups for blocked ports.\n3. Restart the application container."
        }
    return None
