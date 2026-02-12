from fastapi import HTTPException, status
from datetime import datetime, timezone

from app.core.security import hash_password, verify_password, create_access_token, validate_password_strength
from app.core.config import settings
from app.core.logging import logger
from app.db.dynamo import UsersRepo, OtpRepo
from app.services.otp_service import create_and_send_otp


def register_user(email: str, password: str) -> None:
    """
    Register a new user with email and password.
    Validates password strength and sends OTP for email verification.
    """
    # Validate password strength
    is_valid, error_msg = validate_password_strength(password)
    if not is_valid:
        logger.warning(f"Weak password attempt for {email}: {error_msg}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )
    
    existing = UsersRepo.get_user(email)
    if existing:
        if existing.get("is_verified"):
            logger.warning(f"Registration attempt for already verified user: {email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already registered and verified"
            )
        # Resend OTP for existing unverified user
        logger.info(f"Resending OTP for unverified user: {email}")
        create_and_send_otp(email)
        return
    
    # Create new user and send OTP
    try:
        UsersRepo.create_user(email=email, password_hash=hash_password(password))
        create_and_send_otp(email)
        logger.info(f"User registered successfully: {email}")
    except Exception as e:
        logger.error(f"Failed to register user {email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register user"
        )


def verify_otp(email: str, otp: str) -> None:
    """
    Verify OTP for email verification.
    Includes attempt tracking and expiry validation.
    """
    item = OtpRepo.get_otp(email)
    if not item:
        logger.warning(f"OTP verification attempt with no OTP found: {email}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No OTP found. Please register or request a new OTP."
        )
    
    # Check expiry
    now_epoch = int(datetime.now(timezone.utc).timestamp())
    if now_epoch > int(item.get("expiry_time", 0)):
        OtpRepo.delete_otp(email)
        logger.warning(f"Expired OTP verification attempt: {email}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP expired. Please request a new one."
        )
    
    # Check attempts
    attempts = OtpRepo.increment_attempts(email)
    if attempts > settings.MAX_OTP_ATTEMPTS:
        OtpRepo.delete_otp(email)
        logger.warning(f"Too many OTP attempts for: {email}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Too many failed attempts. Please request a new OTP."
        )
    
    # Verify OTP
    if str(otp) != str(item.get("otp")):
        logger.warning(f"Invalid OTP attempt for {email} (attempt {attempts}/{settings.MAX_OTP_ATTEMPTS})")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid OTP. {settings.MAX_OTP_ATTEMPTS - attempts} attempts remaining."
        )
    
    # Mark verified and delete OTP
    try:
        UsersRepo.set_verified(email)
        OtpRepo.delete_otp(email)
        logger.info(f"Email verified successfully: {email}")
    except Exception as e:
        logger.error(f"Failed to verify email {email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify email"
        )


def login_user(email: str, password: str) -> str:
    """
    Authenticate user and return JWT token with user data embedded.
    """
    user = UsersRepo.get_user(email)
    if not user:
        logger.warning(f"Login attempt for non-existent user: {email}")
        # Use same error message to prevent user enumeration
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    if not user.get("is_verified"):
        logger.warning(f"Login attempt for unverified user: {email}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified. Please verify your email first."
        )
    
    if not verify_password(password, user.get("password_hash", "")):
        logger.warning(f"Failed login attempt for {email}: incorrect password")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    logger.info(f"Successful login: {email}")
    # Create token with user verification status embedded
    return create_access_token(subject=email, is_verified=user.get("is_verified", False))


def resend_otp(email: str) -> None:
    """
    Resend OTP verification code to user's email.
    """
    user = UsersRepo.get_user(email)
    if not user:
        logger.warning(f"OTP resend attempt for non-existent user: {email}")
        # For security, don't reveal if user exists
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please register first"
        )
    
    if user.get("is_verified"):
        logger.warning(f"OTP resend attempt for already verified user: {email}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already verified"
        )
    
    try:
        create_and_send_otp(email)
        logger.info(f"OTP resent to: {email}")
    except Exception as e:
        logger.error(f"Failed to resend OTP to {email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to resend OTP"
        )