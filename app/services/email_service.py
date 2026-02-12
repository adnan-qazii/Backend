from botocore.exceptions import ClientError

from app.db.dynamo import ses_client
from app.core.config import settings
from app.core.logging import logger


def send_otp_email(to_email: str, otp: str) -> None:
    """
    Send OTP verification email using AWS SES.
    Includes both text and HTML versions.
    """
    subject = "Your OTP Verification Code"
    body_text = (
        f"Your OTP code is: {otp}\n\n"
        f"This code will expire in {settings.OTP_EXPIRY_MINUTES} minutes.\n\n"
        "If you didn't request this code, please ignore this email."
    )
    body_html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .otp-box {{ background: #f8f9fa; border-left: 4px solid #667eea; padding: 20px; margin: 20px 0; }}
            .otp-code {{ font-size: 32px; font-weight: bold; color: #667eea; letter-spacing: 5px; }}
            .footer {{ margin-top: 30px; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h2>Email Verification</h2>
            <p>Thank you for registering! Please use the following code to verify your email address:</p>
            <div class="otp-box">
                <div class="otp-code">{otp}</div>
            </div>
            <p>This code will expire in <strong>{settings.OTP_EXPIRY_MINUTES} minutes</strong>.</p>
            <p>If you didn't request this code, please ignore this email.</p>
            <div class="footer">
                <p>This is an automated email. Please do not reply.</p>
            </div>
        </div>
    </body>
    </html>
    """

    try:
        response = ses_client.send_email(
            Source=str(settings.SES_SENDER_EMAIL),
            Destination={"ToAddresses": [to_email]},
            Message={
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": {
                    "Text": {"Data": body_text, "Charset": "UTF-8"},
                    "Html": {"Data": body_html, "Charset": "UTF-8"},
                },
            },
        )
        logger.info(f"OTP email sent to {to_email}, MessageId: {response.get('MessageId')}")
    except ClientError as e:
        error_msg = e.response['Error'].get('Message', str(e))
        logger.error(f"Failed to send email to {to_email}: {error_msg}")
        raise RuntimeError(f"Failed to send verification email: {error_msg}")