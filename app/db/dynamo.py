import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import ClientError, EndpointConnectionError
from typing import Optional, Dict, Any
from datetime import datetime
import time
from functools import wraps

from app.core.config import settings
from app.core.logging import logger

# Optimized boto config for faster failures
_boto_config = BotoConfig(
    retries={
        "max_attempts": 2,  # Reduced from 3 to fail faster
        "mode": "standard"  # Changed from adaptive for predictable behavior
    },
    connect_timeout=3,  # Reduced from 10 to 3 seconds
    read_timeout=5,     # Reduced from 10 to 5 seconds
    tcp_keepalive=True,
    max_pool_connections=10,  # Connection pooling
)

# Circuit breaker state
_circuit_breaker = {
    "failures": 0,
    "last_failure_time": 0,
    "is_open": False,
    "threshold": 3,  # Open circuit after 3 failures
    "timeout": 30,   # Reset after 30 seconds
}


def circuit_breaker(func):
    """Circuit breaker decorator to fail fast when AWS is down."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Check if circuit is open
        if _circuit_breaker["is_open"]:
            if time.time() - _circuit_breaker["last_failure_time"] > _circuit_breaker["timeout"]:
                logger.info("Circuit breaker resetting - attempting connection")
                _circuit_breaker["is_open"] = False
                _circuit_breaker["failures"] = 0
            else:
                raise EndpointConnectionError(
                    endpoint_url="DynamoDB",
                    error=Exception("Circuit breaker is OPEN - AWS connection unavailable")
                )
        
        try:
            result = func(*args, **kwargs)
            # Success - reset failure count
            _circuit_breaker["failures"] = 0
            return result
        except (EndpointConnectionError, ClientError) as e:
            # Increment failure count
            _circuit_breaker["failures"] += 1
            _circuit_breaker["last_failure_time"] = time.time()
            
            # Open circuit if threshold exceeded
            if _circuit_breaker["failures"] >= _circuit_breaker["threshold"]:
                _circuit_breaker["is_open"] = True
                logger.error(f"Circuit breaker OPENED after {_circuit_breaker['failures']} failures")
            
            raise
    return wrapper


@circuit_breaker
def _resource():
    """Create DynamoDB resource with proper configuration."""
    kwargs = {
        "region_name": settings.AWS_REGION,
        "config": _boto_config,
    }
    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
        kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
        kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY
        if settings.AWS_SESSION_TOKEN:
            kwargs["aws_session_token"] = settings.AWS_SESSION_TOKEN
    return boto3.resource("dynamodb", **kwargs)


@circuit_breaker
def _client(service: str):
    """Create AWS client with proper configuration."""
    kwargs = {
        "region_name": settings.AWS_REGION,
        "config": _boto_config,
    }
    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
        kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
        kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY
        if settings.AWS_SESSION_TOKEN:
            kwargs["aws_session_token"] = settings.AWS_SESSION_TOKEN
    return boto3.client(service, **kwargs)


def table():
    """Get DynamoDB table instance."""
    return _resource().Table(settings.DYNAMODB_TABLE)


def get_dynamo_resource():
    """Get DynamoDB resource for custom table access."""
    return _resource()


# Create SES client for email service
ses_client = _client("ses")


class UsersRepo:
    """Repository for user operations."""
    USER_SK = "USER"

    @staticmethod
    def create_user(email: str, password_hash: str) -> None:
        """Create a new user in DynamoDB."""
        try:
            t = table()
            t.put_item(
                Item={
                    "email": email,
                    "item_type": UsersRepo.USER_SK,
                    "password_hash": password_hash,
                    "is_verified": False,
                    "created_at": datetime.utcnow().isoformat(),
                },
                ConditionExpression="attribute_not_exists(item_type)",
            )
            logger.info(f"User created: {email}")
        except ClientError as e:
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                logger.warning(f"User already exists: {email}")
                raise
            logger.error(f"Error creating user {email}: {str(e)}")
            raise

    @staticmethod
    def get_user(email: str) -> Optional[Dict[str, Any]]:
        """Retrieve user by email."""
        try:
            t = table()
            resp = t.get_item(Key={"email": email, "item_type": UsersRepo.USER_SK})
            return resp.get("Item")
        except ClientError as e:
            logger.error(f"Error getting user {email}: {str(e)}")
            return None

    @staticmethod
    def set_verified(email: str) -> None:
        """Mark user as verified."""
        try:
            t = table()
            t.update_item(
                Key={"email": email, "item_type": UsersRepo.USER_SK},
                UpdateExpression="SET is_verified = :v, verified_at = :t",
                ExpressionAttributeValues={
                    ":v": True,
                    ":t": datetime.utcnow().isoformat()
                },
            )
            logger.info(f"User verified: {email}")
        except ClientError as e:
            logger.error(f"Error verifying user {email}: {str(e)}")
            raise

    @staticmethod
    def update_profile(email: str, profile_data: Dict[str, Any]) -> None:
        """Update user profile information."""
        try:
            # Build update expression dynamically based on provided fields
            update_parts = []
            attr_values = {}
            
            for key, value in profile_data.items():
                if value is not None:  # Only update non-None values
                    update_parts.append(f"{key} = :{key}")
                    attr_values[f":{key}"] = value
            
            if not update_parts:
                return  # Nothing to update
            
            # Add updated_at timestamp
            update_parts.append("updated_at = :updated_at")
            attr_values[":updated_at"] = datetime.utcnow().isoformat()
            
            update_expression = "SET " + ", ".join(update_parts)
            
            t = table()
            t.update_item(
                Key={"email": email, "item_type": UsersRepo.USER_SK},
                UpdateExpression=update_expression,
                ExpressionAttributeValues=attr_values,
            )
            logger.info(f"Profile updated for user: {email}")
        except ClientError as e:
            logger.error(f"Error updating profile for {email}: {str(e)}")
            raise

    @staticmethod
    def update_password(email: str, new_password_hash: str) -> None:
        """Update user password."""
        try:
            t = table()
            t.update_item(
                Key={"email": email, "item_type": UsersRepo.USER_SK},
                UpdateExpression="SET password_hash = :ph, password_updated_at = :t",
                ExpressionAttributeValues={
                    ":ph": new_password_hash,
                    ":t": datetime.utcnow().isoformat()
                },
            )
            logger.info(f"Password updated for user: {email}")
        except ClientError as e:
            logger.error(f"Error updating password for {email}: {str(e)}")
            raise


class OtpRepo:
    """Repository for OTP operations."""
    OTP_SK = "OTP"

    @staticmethod
    def put_otp(email: str, otp: str, expiry_epoch: int, attempts: int = 0) -> None:
        """Store OTP for email verification."""
        try:
            t = table()
            t.put_item(
                Item={
                    "email": email,
                    "item_type": OtpRepo.OTP_SK,
                    "otp": otp,
                    "expiry_time": expiry_epoch,
                    "attempts": attempts,
                    "created_at": datetime.utcnow().isoformat(),
                },
            )
            logger.info(f"OTP stored for: {email}")
        except ClientError as e:
            logger.error(f"Error storing OTP for {email}: {str(e)}")
            raise

    @staticmethod
    def get_otp(email: str) -> Optional[Dict[str, Any]]:
        """Retrieve OTP for email."""
        try:
            t = table()
            resp = t.get_item(Key={"email": email, "item_type": OtpRepo.OTP_SK})
            return resp.get("Item")
        except ClientError as e:
            logger.error(f"Error getting OTP for {email}: {str(e)}")
            return None

    @staticmethod
    def increment_attempts(email: str) -> int:
        """Increment OTP verification attempts."""
        try:
            t = table()
            resp = t.update_item(
                Key={"email": email, "item_type": OtpRepo.OTP_SK},
                UpdateExpression="SET attempts = if_not_exists(attempts, :zero) + :inc",
                ExpressionAttributeValues={":inc": 1, ":zero": 0},
                ReturnValues="UPDATED_NEW"
            )
            return int(resp.get("Attributes", {}).get("attempts", 1))
        except ClientError as e:
            logger.error(f"Error incrementing OTP attempts for {email}: {str(e)}")
            return 0

    @staticmethod
    def delete_otp(email: str) -> None:
        """Delete OTP after successful verification."""
        try:
            t = table()
            t.delete_item(Key={"email": email, "item_type": OtpRepo.OTP_SK})
            logger.info(f"OTP deleted for: {email}")
        except ClientError as e:
            logger.error(f"Error deleting OTP for {email}: {str(e)}")
            raise


ses_client = _client("ses")