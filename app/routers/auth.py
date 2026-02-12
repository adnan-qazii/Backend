from fastapi import APIRouter, HTTPException, status, Depends, Request

from app.models.user import (
    RegisterRequest, VerifyRequest, LoginRequest, 
    TokenResponse, ResendRequest, UserProfileResponse,
    UpdateProfileRequest, ChangePasswordRequest
)
from app.services.auth_service import register_user, verify_otp, login_user, resend_otp
from app.utils.deps import get_current_user
from app.middleware.rate_limit import rate_limit_middleware, auth_limiter
from app.core.logging import logger

router = APIRouter()


async def auth_rate_limit(request: Request):
    """Apply rate limiting to authentication endpoints."""
    await rate_limit_middleware(request, auth_limiter)


@router.post("/register", dependencies=[Depends(auth_rate_limit)])
async def register(payload: RegisterRequest):
    """
    Register a new user with email and password.
    Sends an OTP to the provided email for verification.
    """
    try:
        logger.info(f"Registration attempt for: {payload.email}")
        register_user(email=payload.email, password=payload.password)
        return {
            "message": "OTP sent to your email",
            "email": payload.email
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error for {payload.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed. Please try again later."
        )


@router.post("/verify", dependencies=[Depends(auth_rate_limit)])
async def verify(payload: VerifyRequest):
    """
    Verify email with OTP code.
    Completes the registration process.
    """
    try:
        logger.info(f"Verification attempt for: {payload.email}")
        verify_otp(email=payload.email, otp=payload.otp)
        return {
            "message": "Email verified successfully",
            "email": payload.email
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Verification error for {payload.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Verification failed. Please try again later."
        )


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(auth_rate_limit)])
async def login(payload: LoginRequest):
    """
    Authenticate user with email and password.
    Returns a JWT access token on success.
    """
    try:
        logger.info(f"Login attempt for: {payload.email}")
        token = login_user(email=payload.email, password=payload.password)
        return TokenResponse(access_token=token)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error for {payload.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed. Please try again later."
        )


@router.post("/resend", dependencies=[Depends(auth_rate_limit)])
async def resend(payload: ResendRequest):
    """
    Resend OTP verification code to email.
    """
    try:
        logger.info(f"OTP resend request for: {payload.email}")
        resend_otp(email=payload.email)
        return {
            "message": "OTP resent to your email",
            "email": payload.email
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OTP resend error for {payload.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to resend OTP. Please try again later."
        )


@router.get("/me", response_model=UserProfileResponse)
async def get_profile(current_user: dict = Depends(get_current_user)):
    """
    Get current authenticated user profile.
    Requires valid JWT token.
    """
    return UserProfileResponse(
        email=current_user.get("email"),
        is_verified=bool(current_user.get("is_verified")),
        full_name=current_user.get("full_name"),
        phone=current_user.get("phone"),
        location=current_user.get("location"),
        bio=current_user.get("bio"),
        avatar_url=current_user.get("avatar_url"),
        created_at=current_user.get("created_at")
    )


@router.put("/profile", response_model=UserProfileResponse)
async def update_profile(
    payload: UpdateProfileRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Update current user profile information.
    Requires valid JWT token.
    """
    try:
        from app.db.dynamo import UsersRepo
        
        email = current_user.get("email")
        logger.info(f"Profile update attempt for: {email}")
        
        # Update profile in database
        profile_data = payload.model_dump(exclude_none=True)
        UsersRepo.update_profile(email, profile_data)
        
        # Get updated user data
        updated_user = UsersRepo.get_user(email)
        
        return UserProfileResponse(
            email=updated_user.get("email"),
            is_verified=bool(updated_user.get("is_verified")),
            full_name=updated_user.get("full_name"),
            phone=updated_user.get("phone"),
            location=updated_user.get("location"),
            bio=updated_user.get("bio"),
            avatar_url=updated_user.get("avatar_url"),
            created_at=updated_user.get("created_at")
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Profile update error for {current_user.get('email')}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile. Please try again later."
        )


@router.post("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Change user password.
    Requires current password validation and valid JWT token.
    """
    try:
        from app.db.dynamo import UsersRepo
        from app.core.security import verify_password, hash_password, validate_password_strength
        
        email = current_user.get("email")
        logger.info(f"Password change attempt for: {email}")
        
        # Get user data
        user = UsersRepo.get_user(email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Verify current password
        if not verify_password(payload.current_password, user.get("password_hash")):
            logger.warning(f"Invalid current password for: {email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )
        
        # Validate new password strength
        is_valid, error_msg = validate_password_strength(payload.new_password)
        if not is_valid:
            logger.warning(f"Weak new password attempt for {email}: {error_msg}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        
        # Update password
        new_hash = hash_password(payload.new_password)
        UsersRepo.update_password(email, new_hash)
        
        logger.info(f"Password changed successfully for: {email}")
        return {
            "message": "Password changed successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Password change error for {current_user.get('email')}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to change password. Please try again later."
        )