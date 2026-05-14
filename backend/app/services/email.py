import boto3
from botocore.exceptions import ClientError
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Initialize boto3 client for SES
# In production, ensure AWS credentials are set in environment or IAM roles
ses_client = boto3.client('ses', region_name=settings.AWS_REGION)

def send_password_reset_email(to_email: str, token: str):
    """
    Send a password reset email using AWS SES.
    """
    SENDER = "noreply@yourdomain.com" # Replace with your verified SES sender
    RECIPIENT = to_email
    SUBJECT = "CloudOps SuperApp - Password Reset"
    
    # The frontend URL for password reset (placeholder)
    reset_link = f"https://yourdomain.com/reset-password?token={token}"
    
    BODY_TEXT = (f"CloudOps SuperApp Password Reset\r\n"
                 f"Please use the following link to reset your password: {reset_link}")
                 
    BODY_HTML = f"""<html>
    <head></head>
    <body>
      <h1>CloudOps SuperApp Password Reset</h1>
      <p>Please use the following link to reset your password:</p>
      <a href='{reset_link}'>Reset Password</a>
    </body>
    </html>
    """            

    CHARSET = "UTF-8"

    try:
        response = ses_client.send_email(
            Destination={'ToAddresses': [RECIPIENT]},
            Message={
                'Body': {
                    'Html': {'Charset': CHARSET, 'Data': BODY_HTML},
                    'Text': {'Charset': CHARSET, 'Data': BODY_TEXT},
                },
                'Subject': {'Charset': CHARSET, 'Data': SUBJECT},
            },
            Source=SENDER,
        )
    except ClientError as e:
        logger.error(f"Error sending email: {e.response['Error']['Message']}")
        raise e
    else:
        logger.info(f"Email sent! Message ID: {response['MessageId']}")
        return response
