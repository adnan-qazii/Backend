from datetime import datetime, timedelta, timezone
from typing import Optional
import re

from jose import jwt, JWTError
from passlib.context import CryptContext

from app.core.config import settings
from app.core.logging import logger

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_access_token(subject: str, is_verified: bool = True, expires_minutes: Optional[int] = None) -> str:
    """
    Create a JWT access token with user data embedded.
    
    Args:
        subject: User email
        is_verified: User verification status
        expires_minutes: Token expiration in minutes
        
    Returns:
        Encoded JWT token
    """
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expires_minutes or settings.JWT_EXPIRE_MINUTES
    )
    to_encode = {
        "sub": subject,
        "email": subject,  # Redundant but explicit
        "is_verified": is_verified,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access"
    }
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    logger.info(f"Access token created for: {subject}")
    return encoded_jwt


def verify_access_token(token: str) -> Optional[dict]:
    """
    Verify and decode JWT access token.
    
    Returns:
        Dictionary with user data (email, is_verified) or None if invalid
    """
    try:
        payload = jwt.decode(
            token, 
            settings.JWT_SECRET_KEY, 
            algorithms=[settings.JWT_ALGORITHM]
        )
        email: str = payload.get("sub") or payload.get("email")
        is_verified: bool = payload.get("is_verified", False)
        
        if email is None:
            return None
            
        return {
            "email": email,
            "is_verified": is_verified
        }
    except JWTError as e:
        logger.warning(f"JWT verification failed: {str(e)}")
        return None


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(password, hashed)


def validate_password_strength(password: str) -> tuple[bool, Optional[str]]:
    """
    Validate password strength based on configured requirements.
    Returns (is_valid, error_message).
    """
    if len(password) < settings.PASSWORD_MIN_LENGTH:
        return False, f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters long"
    
    if settings.PASSWORD_REQUIRE_UPPERCASE and not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"
    
    if settings.PASSWORD_REQUIRE_LOWERCASE and not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"
    
    if settings.PASSWORD_REQUIRE_DIGIT and not re.search(r"\d", password):
        return False, "Password must contain at least one digit"
    
    if settings.PASSWORD_REQUIRE_SPECIAL and not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character"
    
    return True, None