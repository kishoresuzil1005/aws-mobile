import json
import logging
import requests
from typing import Dict, Any
from app.services.aws.client import get_boto3_client
from app.models.alert import Alert

logger = logging.getLogger(__name__)

def send_email_alert(alert: Alert, to_email: str):
    """Sends an email alert using AWS SES."""
    ses_client = get_boto3_client('ses')
    SENDER = "alerts@yourdomain.com"
    SUBJECT = f"CloudOps Alert: {alert.name}"
    BODY_TEXT = f"Alert '{alert.name}' has been triggered.\nCondition: {alert.condition}\nStatus: {alert.status}"
    
    try:
        response = ses_client.send_email(
            Destination={'ToAddresses': [to_email]},
            Message={
                'Body': {'Text': {'Charset': "UTF-8", 'Data': BODY_TEXT}},
                'Subject': {'Charset': "UTF-8", 'Data': SUBJECT},
            },
            Source=SENDER,
        )
        logger.info(f"Email sent successfully. MessageId: {response['MessageId']}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email alert: {e}")
        return False

def send_sms_alert(alert: Alert, phone_number: str):
    """Sends an SMS alert using AWS SNS."""
    sns_client = get_boto3_client('sns')
    MESSAGE = f"CloudOps Alert: {alert.name} is {alert.status}. Condition: {alert.condition}"
    
    try:
        response = sns_client.publish(
            PhoneNumber=phone_number,
            Message=MESSAGE
        )
        logger.info(f"SMS sent successfully. MessageId: {response['MessageId']}")
        return True
    except Exception as e:
        logger.error(f"Failed to send SMS alert: {e}")
        return False

def send_push_notification(alert: Alert, target_arn: str):
    """Sends a mobile push notification using AWS SNS Platform Application Endpoint."""
    sns_client = get_boto3_client('sns')
    payload = {
        "default": f"CloudOps Alert: {alert.name}",
        "APNS": json.dumps({"aps": {"alert": alert.name, "sound": "default"}}),
        "GCM": json.dumps({"data": {"message": alert.name, "status": alert.status}})
    }
    
    try:
        response = sns_client.publish(
            TargetArn=target_arn,
            Message=json.dumps(payload),
            MessageStructure='json'
        )
        logger.info(f"Push notification sent successfully. MessageId: {response['MessageId']}")
        return True
    except Exception as e:
        logger.error(f"Failed to send push notification: {e}")
        return False

def send_slack_alert(alert: Alert, webhook_url: str):
    """Sends a Slack notification using an incoming webhook."""
    payload = {
        "text": f"🚨 *CloudOps Alert Triggered* 🚨\n*Name:* {alert.name}\n*Condition:* {alert.condition}\n*Status:* {alert.status}"
    }
    
    try:
        response = requests.post(webhook_url, json=payload, timeout=5)
        response.raise_for_status()
        logger.info("Slack alert sent successfully.")
        return True
    except Exception as e:
        logger.error(f"Failed to send Slack alert: {e}")
        return False

def dispatch_alert(alert_id: str, db):
    """Fetches the alert and dispatches it to all configured channels."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        logger.warning(f"Alert {alert_id} not found for dispatch.")
        return False
        
    logger.info(f"Dispatching alert {alert.name} ({alert.id}) to channels...")
    
    # In a real system, you would fetch the Team/User preferences here.
    # For now, we mock the destinations.
    mock_email = "admin@yourdomain.com"
    mock_phone = "+1234567890"
    mock_slack_webhook = "https://hooks.slack.com/services/placeholder/webhook/url"
    mock_push_target_arn = "arn:aws:sns:us-east-1:123456789012:endpoint/APNS/App/123456"
    
    # Fire and forget integrations
    send_email_alert(alert, mock_email)
    send_sms_alert(alert, mock_phone)
    send_slack_alert(alert, mock_slack_webhook)
    send_push_notification(alert, mock_push_target_arn)
    
    return True
