import secrets
from datetime import datetime, timedelta, timezone

from app.db.dynamo import OtpRepo
from app.services.email_service import send_otp_email
from app.core.config import settings
from app.core.logging import logger


def generate_otp() -> str:
    """
    Generate a cryptographically secure numeric OTP.
    Uses configured OTP_LENGTH from settings.
    """
    max_value = 10 ** settings.OTP_LENGTH
    otp = str(secrets.randbelow(max_value)).zfill(settings.OTP_LENGTH)
    return otp


def compute_expiry_epoch(minutes: int = None) -> int:
    """
    Compute epoch timestamp for OTP expiry.
    Uses configured OTP_EXPIRY_MINUTES if not specified.
    """
    if minutes is None:
        minutes = settings.OTP_EXPIRY_MINUTES
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return int(expires_at.timestamp())


def create_and_send_otp(email: str) -> None:
    """
    Generate OTP, store in database, and send to user's email.
    """
    try:
        otp = generate_otp()
        expiry = compute_expiry_epoch()
        OtpRepo.put_otp(email=email, otp=otp, expiry_epoch=expiry, attempts=0)
        send_otp_email(to_email=email, otp=otp)
        logger.info(f"OTP created and sent to: {email}")
    except Exception as e:
        logger.error(f"Failed to create/send OTP for {email}: {str(e)}")
        raise