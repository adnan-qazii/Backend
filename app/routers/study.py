"""
Study plan routes.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any
from datetime import date
from pydantic import BaseModel, validator
from botocore.exceptions import EndpointConnectionError, ClientError as BotoClientError

from ..models.study_plan import Syllabus, StudyPlan, StudyPlanWithSyllabus
from ..services.study_plan_service import StudyPlanGenerator
from ..utils.deps import get_current_user
from ..core.logging import logger
from ..core.config import StudyPlanStatus
from functools import lru_cache

router = APIRouter(prefix="/study", tags=["study"])


class GeneratePlanRequest(BaseModel):
    """Request model for generating study plan."""
    completion_date: str  # ISO format date
    subject_priority: List[str]
    parallel_subjects: int = 2
    
    class Config:
        json_schema_extra = {
            "example": {
                "completion_date": "2026-06-01",
                "subject_priority": ["Surveying", "RCC", "SOM"],
                "parallel_subjects": 2
            }
        }


class UpdateStatusRequest(BaseModel):
    """Request model for updating plan status."""
    status: str
    
    @validator('status')
    def validate_status(cls, v):
        if not StudyPlanStatus.is_valid(v):
            raise ValueError(f"Invalid status. Must be one of: {', '.join(StudyPlanStatus.all())}")
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "completed"
            }
        }


@router.get("/subjects", response_model=List[str])
def get_all_subjects():
    """
    Get all available subjects from syllabus.
    
    Returns:
        List of subject names
    """
    try:
        subjects = Syllabus.get_all_subjects()
        return subjects
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch subjects: {str(e)}"
        )


@router.post("/generate-plan")
def generate_study_plan(
    request: GeneratePlanRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Generate a personalized study plan.
    
    Args:
        request: Plan generation parameters
        current_user: Authenticated user
        
    Returns:
        Plan generation statistics
    """
    try:
        logger.info(f"Generating study plan for user: {current_user['email']}")
        
        # Parse completion date
        completion_date = date.fromisoformat(request.completion_date)
        
        # Validate parallel_subjects
        if not 1 <= request.parallel_subjects <= 5:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="parallel_subjects must be between 1 and 5"
            )
        
        # Validate subjects list
        if not request.subject_priority or len(request.subject_priority) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one subject must be selected"
            )
        
        # Validate completion date is in the future
        if completion_date <= date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Completion date must be in the future"
            )
        
        # Generate plan
        result = StudyPlanGenerator.generate_plan(
            user_id=current_user["email"],
            completion_date=completion_date,
            subject_priority=request.subject_priority,
            parallel_subjects=request.parallel_subjects
        )
        
        logger.info(f"Study plan generated successfully for {current_user['email']}: {result}")
        
        return {
            "message": "Study plan generated successfully",
            "stats": result
        }
        
    except ValueError as e:
        logger.error(f"Validation error generating study plan: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except EndpointConnectionError as e:
        logger.error(f"AWS connection error during plan generation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database temporarily unavailable. Please check your network connection."
        )
    except BotoClientError as e:
        logger.error(f"AWS client error during plan generation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service error. Please try again later."
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating study plan: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate study plan: {str(e)}"
        )


@router.get("/my-plan", response_model=List[StudyPlanWithSyllabus])
def get_my_study_plan(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Get the current user's study plan with syllabus details.
    
    Args:
        current_user: Authenticated user
        
    Returns:
        List of study plan items with populated syllabus
    """
    try:
        logger.info(f"Fetching study plan for user: {current_user['email']}")
        plans = StudyPlan.get_by_user_id(current_user["email"])
        
        logger.info(f"Found {len(plans)} study plan items")
        
        if not plans:
            return []
        
        # Batch fetch all syllabi to avoid N+1 queries
        syllabus_ids = [plan.syllabus_id for plan in plans]
        syllabi_dict = Syllabus.get_by_ids(syllabus_ids)
        
        # Populate syllabus details
        plans_with_syllabus = []
        for plan in plans:
            syllabus = syllabi_dict.get(plan.syllabus_id)
            
            if not syllabus:
                logger.warning(f"Syllabus not found for syllabus_id: {plan.syllabus_id}")
            
            plan_with_syllabus = StudyPlanWithSyllabus(
                id=plan.id,
                user_id=plan.user_id,
                study_date=plan.study_date,
                status=plan.status,
                completed_at=plan.completed_at,
                syllabus=syllabus
            )
            plans_with_syllabus.append(plan_with_syllabus)
        
        logger.info(f"Successfully populated {len(plans_with_syllabus)} study plan items")
        return plans_with_syllabus
    
    except EndpointConnectionError as e:
        logger.error(f"AWS connection error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database temporarily unavailable. Please check your network connection or try again later."
        )
    except BotoClientError as e:
        logger.error(f"AWS client error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service error. Please try again later."
        )
    except Exception as e:
        logger.error(f"Error fetching study plan: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch study plan: {str(e)}"
        )


@router.patch("/plan/{plan_id}/status")
def update_plan_status(
    plan_id: str,
    request: UpdateStatusRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update the status of a study plan item.
    
    Args:
        plan_id: Study plan item ID
        request: Status update request
        current_user: Authenticated user
        
    Returns:
        Success message
    """
    try:
        # Status validation already done by pydantic validator
        
        # Atomic update with ownership verification (single database call)
        result = StudyPlan.update_status(plan_id, request.status, current_user['email'])
        
        if not result['success']:
            error = result.get('error')
            
            if error == 'not_found_or_unauthorized':
                # Could be either not found or unauthorized - check which one
                # This extra call only happens on failure (rare case)
                plan = StudyPlan.get_by_id(plan_id)
                if not plan:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Study plan item not found"
                    )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Not authorized to update this plan"
                    )
            else:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to update study plan item"
                )
        
        logger.info(f"Updated plan {plan_id} status to {request.status}")
        return {"message": "Status updated successfully"}
        
    except HTTPException:
        raise
    except EndpointConnectionError as e:
        logger.error(f"AWS connection error during status update: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database temporarily unavailable. Please check your network connection."
        )
    except BotoClientError as e:
        logger.error(f"AWS client error during status update: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service error. Please try again later."
        )
    except Exception as e:
        logger.error(f"Error updating plan status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update status: {str(e)}"
        )


@router.delete("/my-plan")
def delete_my_plan(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Delete the current user's entire study plan.
    
    Args:
        current_user: Authenticated user
        
    Returns:
        Deletion confirmation with count
    """
    try:
        count = StudyPlan.delete_by_user_id(current_user["email"])
        
        return {
            "message": f"Study plan deleted successfully",
            "deleted_count": count
        }
        
    except EndpointConnectionError as e:
        logger.error(f"AWS connection error during plan deletion: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database temporarily unavailable. Please check your network connection."
        )
    except BotoClientError as e:
        logger.error(f"AWS client error during plan deletion: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service error. Please try again later."
        )
    except Exception as e:
        logger.error(f"Error deleting study plan: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete study plan: {str(e)}"
        )
