from pydantic import BaseSettings, EmailStr, validator
from typing import Optional
from pathlib import Path
import secrets

# Constants for Study Plan statuses
class StudyPlanStatus:
    """Study plan status constants"""
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    
    @classmethod
    def all(cls):
        return [cls.TODO, cls.IN_PROGRESS, cls.COMPLETED]
    
    @classmethod
    def is_valid(cls, status: str) -> bool:
        return status in cls.all()


class Settings(BaseSettings):
    # Application settings
    APP_NAME: str = "Email OTP Authentication API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"  # development, staging, production
    
    # AWS Configuration
    AWS_REGION: str
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_SESSION_TOKEN: Optional[str] = None

    # DynamoDB Configuration
    DYNAMODB_TABLE: str
    DYNAMODB_MAX_RETRIES: int = 3
    DYNAMODB_TIMEOUT: int = 10

    # Email Configuration
    SES_SENDER_EMAIL: EmailStr
    
    # OTP Configuration
    OTP_LENGTH: int = 6
    OTP_EXPIRY_MINUTES: int = 5
    MAX_OTP_ATTEMPTS: int = 5

    # JWT Configuration
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60
    
    # Password Configuration
    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_REQUIRE_UPPERCASE: bool = False
    PASSWORD_REQUIRE_LOWERCASE: bool = False
    PASSWORD_REQUIRE_DIGIT: bool = False
    PASSWORD_REQUIRE_SPECIAL: bool = False

    # CORS Configuration
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 100
    AUTH_RATE_LIMIT_PER_MINUTE: int = 5

    @validator("JWT_SECRET_KEY")
    def validate_jwt_secret(cls, v):
        if len(v) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters long")
        return v
    
    @validator("ENVIRONMENT")
    def validate_environment(cls, v):
        allowed = ["development", "staging", "production"]
        if v not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of: {allowed}")
        return v

    class Config:
        # Load .env from the backend project root regardless of CWD
        env_file = str(Path(__file__).resolve().parents[2] / ".env")
        case_sensitive = True


def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

settings = get_settings()