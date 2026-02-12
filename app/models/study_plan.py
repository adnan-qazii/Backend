"""
Study Plan and Syllabus models for DynamoDB.
"""
from datetime import date, datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
import uuid
import os
from ..db.dynamo import get_dynamo_resource


class SyllabusBase(BaseModel):
    """Base Syllabus model for validation."""
    subject: str
    chapter: str
    section: str
    title: str
    weightage: int
    order_no: int


class Syllabus(SyllabusBase):
    """Syllabus model for DynamoDB operations."""
    id: Optional[str] = None
    
    class Config:
        from_attributes = True
    
    @staticmethod
    def _get_table():
        """Get DynamoDB table reference."""
        dynamodb = get_dynamo_resource()
        table_name = os.getenv('DYNAMODB_SYLLABUS_TABLE', 'email_otp_app_syllabus')
        return dynamodb.Table(table_name)
    
    @staticmethod
    def create(subject: str, chapter: str, section: str, title: str, weightage: int, order_no: int) -> "Syllabus":
        """Create a new syllabus entry."""
        table = Syllabus._get_table()
        
        syllabus_id = str(uuid.uuid4())
        item = {
            'id': syllabus_id,
            'subject': subject,
            'chapter': chapter,
            'section': section,
            'title': title,
            'weightage': weightage,
            'order_no': order_no,
            'created_at': datetime.utcnow().isoformat()
        }
        
        table.put_item(Item=item)
        
        return Syllabus(
            id=syllabus_id,
            subject=subject,
            chapter=chapter,
            section=section,
            title=title,
            weightage=weightage,
            order_no=order_no
        )
    
    @staticmethod
    def get_by_id(syllabus_id: str) -> Optional["Syllabus"]:
        """Get syllabus by ID."""
        table = Syllabus._get_table()
        
        response = table.get_item(Key={'id': syllabus_id})
        item = response.get('Item')
        
        if not item:
            return None
        
        return Syllabus(
            id=item['id'],
            subject=item['subject'],
            chapter=item['chapter'],
            section=item['section'],
            title=item['title'],
            weightage=item['weightage'],
            order_no=item['order_no']
        )
    
    @staticmethod
    def get_by_ids(syllabus_ids: List[str]) -> Dict[str, "Syllabus"]:
        """
        Batch get syllabi by IDs using DynamoDB batch_get_item.
        
        Args:
            syllabus_ids: List of syllabus IDs to fetch
            
        Returns:
            Dictionary mapping syllabus_id to Syllabus object
        """
        if not syllabus_ids:
            return {}
        
        from ..db.dynamo import get_dynamo_resource
        dynamodb = get_dynamo_resource()
        table_name = os.getenv('DYNAMODB_SYLLABUS_TABLE', 'email_otp_app_syllabus')
        
        # Remove duplicates
        unique_ids = list(set(syllabus_ids))
        syllabi_dict = {}
        
        # DynamoDB batch_get_item supports max 100 items per request
        batch_size = 100
        for i in range(0, len(unique_ids), batch_size):
            batch_ids = unique_ids[i:i + batch_size]
            
            # Prepare request items
            keys = [{'id': sid} for sid in batch_ids]
            
            response = dynamodb.batch_get_item(
                RequestItems={
                    table_name: {
                        'Keys': keys
                    }
                }
            )
            
            # Process responses
            for item in response.get('Responses', {}).get(table_name, []):
                syllabus = Syllabus(
                    id=item['id'],
                    subject=item['subject'],
                    chapter=item['chapter'],
                    section=item['section'],
                    title=item['title'],
                    weightage=item['weightage'],
                    order_no=item['order_no']
                )
                syllabi_dict[item['id']] = syllabus
            
            # Handle unprocessed keys (rate limiting, etc.)
            unprocessed = response.get('UnprocessedKeys', {})
            while unprocessed:
                response = dynamodb.batch_get_item(RequestItems=unprocessed)
                for item in response.get('Responses', {}).get(table_name, []):
                    syllabus = Syllabus(
                        id=item['id'],
                        subject=item['subject'],
                        chapter=item['chapter'],
                        section=item['section'],
                        title=item['title'],
                        weightage=item['weightage'],
                        order_no=item['order_no']
                    )
                    syllabi_dict[item['id']] = syllabus
                unprocessed = response.get('UnprocessedKeys', {})
        
        return syllabi_dict
    
    @staticmethod
    def get_by_subjects(subjects: List[str]) -> List["Syllabus"]:
        """
        Get all syllabus entries for given subjects, ordered by order_no.
        
        Args:
            subjects: List of subject names
            
        Returns:
            List of Syllabus objects sorted by order_no
        """
        if not subjects:
            return []
        
        table = Syllabus._get_table()
        syllabi = []
        
        # Fetch subjects from database
        for subject in subjects:
            response = table.query(
                IndexName='subject-index',
                KeyConditionExpression='subject = :subject',
                ExpressionAttributeValues={':subject': subject}
            )
            
            for item in response.get('Items', []):
                syllabi.append(Syllabus(
                    id=item['id'],
                    subject=item['subject'],
                    chapter=item['chapter'],
                    section=item['section'],
                    title=item['title'],
                    weightage=item['weightage'],
                    order_no=item['order_no']
                ))
        
        # Sort by order_no to maintain proper sequence
        syllabi.sort(key=lambda x: x.order_no)
        return syllabi
    
    @staticmethod
    def get_all(limit: int = None) -> List["Syllabus"]:
        """
        Get all syllabus entries.
        Warning: Can be slow for large datasets. Consider using get_by_subjects instead.
        
        Args:
            limit: Maximum number of items to return (None for all)
            
        Returns:
            List of all syllabus entries
        """
        table = Syllabus._get_table()
        
        scan_kwargs = {}
        if limit:
            scan_kwargs['Limit'] = limit
        
        response = table.scan(**scan_kwargs)
        syllabi = []
        
        for item in response.get('Items', []):
            syllabi.append(Syllabus(
                id=item['id'],
                subject=item['subject'],
                chapter=item['chapter'],
                section=item['section'],
                title=item['title'],
                weightage=item['weightage'],
                order_no=item['order_no']
            ))
            
            # Stop if we've reached the limit
            if limit and len(syllabi) >= limit:
                break
        
        # Handle pagination (up to 10 pages or limit)
        page_count = 1
        max_pages = 10 if not limit else 100
        
        while 'LastEvaluatedKey' in response and page_count < max_pages:
            if limit and len(syllabi) >= limit:
                break
                
            response = table.scan(
                ExclusiveStartKey=response['LastEvaluatedKey'],
                **scan_kwargs
            )
            for item in response.get('Items', []):
                syllabi.append(Syllabus(
                    id=item['id'],
                    subject=item['subject'],
                    chapter=item['chapter'],
                    section=item['section'],
                    title=item['title'],
                    weightage=item['weightage'],
                    order_no=item['order_no']
                ))
                
                if limit and len(syllabi) >= limit:
                    break
            
            page_count += 1
        
        return syllabi
    
    # Cache for subjects to avoid repeated scans
    _subjects_cache = None
    _subjects_cache_time = None
    
    @staticmethod
    def get_all_subjects(use_cache: bool = True) -> List[str]:
        """
        Get unique list of all subjects.
        Uses caching to avoid expensive table scans.
        
        Args:
            use_cache: If True, uses cached result (valid for 5 minutes)
            
        Returns:
            Sorted list of unique subjects
        """
        from datetime import datetime, timedelta
        
        # Check cache (5 minute TTL)
        if use_cache and Syllabus._subjects_cache is not None:
            if Syllabus._subjects_cache_time:
                age = datetime.utcnow() - Syllabus._subjects_cache_time
                if age < timedelta(minutes=5):
                    return Syllabus._subjects_cache
        
        table = Syllabus._get_table()
        
        response = table.scan(
            ProjectionExpression='subject',
            Limit=1000  # Limit to prevent slow scans
        )
        subjects = set()
        
        for item in response.get('Items', []):
            subjects.add(item['subject'])
        
        # Handle pagination (but limit total items)
        page_count = 1
        while 'LastEvaluatedKey' in response and page_count < 10:
            response = table.scan(
                ExclusiveStartKey=response['LastEvaluatedKey'],
                ProjectionExpression='subject',
                Limit=1000
            )
            for item in response.get('Items', []):
                subjects.add(item['subject'])
            page_count += 1
        
        result = sorted(list(subjects))
        
        # Update cache
        Syllabus._subjects_cache = result
        Syllabus._subjects_cache_time = datetime.utcnow()
        
        return result


class StudyPlanBase(BaseModel):
    """Base StudyPlan model for validation."""
    user_id: str
    syllabus_id: str
    study_date: str  # ISO format date string
    status: str  # todo, in_progress, completed


class StudyPlan(StudyPlanBase):
    """StudyPlan model for DynamoDB operations."""
    id: Optional[str] = None
    completed_at: Optional[str] = None
    
    class Config:
        from_attributes = True
    
    @staticmethod
    def _get_table():
        """Get DynamoDB table reference."""
        dynamodb = get_dynamo_resource()
        table_name = os.getenv('DYNAMODB_STUDY_PLAN_TABLE', 'email_otp_app_study_plan')
        return dynamodb.Table(table_name)
    
    @staticmethod
    def create(user_id: str, syllabus_id: str, study_date: date, status: str = "todo") -> "StudyPlan":
        """Create a new study plan entry."""
        table = StudyPlan._get_table()
        
        plan_id = str(uuid.uuid4())
        date_str = study_date.isoformat() if isinstance(study_date, date) else study_date
        
        item = {
            'id': plan_id,
            'user_id': user_id,
            'syllabus_id': syllabus_id,
            'study_date': date_str,
            'status': status,
            'created_at': datetime.utcnow().isoformat()
        }
        
        table.put_item(Item=item)
        
        return StudyPlan(
            id=plan_id,
            user_id=user_id,
            syllabus_id=syllabus_id,
            study_date=date_str,
            status=status
        )
    
    @staticmethod
    def create_batch(items: List[Dict[str, Any]]) -> int:
        """
        Create multiple study plan entries in batch (up to 25 at a time).
        
        Args:
            items: List of dicts with keys: user_id, syllabus_id, study_date, status
            
        Returns:
            Number of items created
        """
        table = StudyPlan._get_table()
        
        created_count = 0
        batch_size = 25  # DynamoDB batch write limit
        
        # Process in batches of 25
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            
            with table.batch_writer() as writer:
                for item_data in batch:
                    plan_id = str(uuid.uuid4())
                    date_str = item_data['study_date'].isoformat() if isinstance(item_data['study_date'], date) else item_data['study_date']
                    
                    item = {
                        'id': plan_id,
                        'user_id': item_data['user_id'],
                        'syllabus_id': item_data['syllabus_id'],
                        'study_date': date_str,
                        'status': item_data.get('status', 'todo'),
                        'created_at': datetime.utcnow().isoformat()
                    }
                    
                    writer.put_item(Item=item)
                    created_count += 1
        
        return created_count
    
    @staticmethod
    def get_by_user_id(user_id: str) -> List["StudyPlan"]:
        """
        Get all study plans for a user, ordered by study_date.
        Handles pagination to ensure all items are retrieved.
        """
        table = StudyPlan._get_table()
        
        response = table.query(
            IndexName='user-date-index',
            KeyConditionExpression='user_id = :user_id',
            ExpressionAttributeValues={':user_id': user_id}
        )
        
        plans = []
        for item in response.get('Items', []):
            plans.append(StudyPlan(
                id=item['id'],
                user_id=item['user_id'],
                syllabus_id=item['syllabus_id'],
                study_date=item['study_date'],
                status=item['status'],
                completed_at=item.get('completed_at')
            ))
        
        # Handle pagination to get all items
        while 'LastEvaluatedKey' in response:
            response = table.query(
                IndexName='user-date-index',
                KeyConditionExpression='user_id = :user_id',
                ExpressionAttributeValues={':user_id': user_id},
                ExclusiveStartKey=response['LastEvaluatedKey']
            )
            
            for item in response.get('Items', []):
                plans.append(StudyPlan(
                    id=item['id'],
                    user_id=item['user_id'],
                    syllabus_id=item['syllabus_id'],
                    study_date=item['study_date'],
                    status=item['status'],
                    completed_at=item.get('completed_at')
                ))
        
        return plans
    
    @staticmethod
    def get_by_id(plan_id: str) -> Optional["StudyPlan"]:
        """Get study plan by ID."""
        table = StudyPlan._get_table()
        
        response = table.get_item(Key={'id': plan_id})
        item = response.get('Item')
        
        if not item:
            return None
        
        return StudyPlan(
            id=item['id'],
            user_id=item['user_id'],
            syllabus_id=item['syllabus_id'],
            study_date=item['study_date'],
            status=item['status'],
            completed_at=item.get('completed_at')
        )
    
    @staticmethod
    def update_status(plan_id: str, status: str, user_id: str = None) -> dict:
        """
        Update the status of a study plan atomically.
        Uses ConditionExpression for ownership verification - no extra get_by_id call.
        
        Args:
            plan_id: Study plan ID
            status: New status value
            user_id: User ID for ownership verification (optional)
            
        Returns:
            dict with 'success' bool and optional 'error' string
        """
        from botocore.exceptions import ClientError
        table = StudyPlan._get_table()
        
        update_expr = 'SET #status = :status'
        expr_attr_names = {'#status': 'status'}
        expr_attr_values = {':status': status}
        
        if status == 'completed':
            update_expr += ', completed_at = :completed_at'
            expr_attr_values[':completed_at'] = datetime.utcnow().isoformat()
        
        # Build atomic update with optional ownership verification
        update_kwargs = {
            'Key': {'id': plan_id},
            'UpdateExpression': update_expr,
            'ExpressionAttributeNames': expr_attr_names,
            'ExpressionAttributeValues': expr_attr_values,
            'ReturnValues': 'ALL_NEW'
        }
        
        # Add ownership verification as atomic condition (avoids extra get_by_id call)
        if user_id:
            update_kwargs['ConditionExpression'] = 'user_id = :user_id'
            expr_attr_values[':user_id'] = user_id
        
        try:
            response = table.update_item(**update_kwargs)
            return {'success': True, 'attributes': response.get('Attributes')}
        except ClientError as e:
            from ..core.logging import logger
            
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                # Item doesn't exist or user_id doesn't match
                logger.warning(f"Conditional check failed for plan {plan_id}: Not found or unauthorized")
                return {'success': False, 'error': 'not_found_or_unauthorized'}
            
            logger.error(f"Error updating status for plan {plan_id}: {str(e)}")
            return {'success': False, 'error': 'database_error'}
        except Exception as e:
            from ..core.logging import logger
            logger.error(f"Unexpected error updating status for plan {plan_id}: {str(e)}")
            return {'success': False, 'error': 'unexpected_error'}
    
    @staticmethod
    def delete_by_user_id(user_id: str) -> int:
        """Delete all study plans for a user efficiently using batch operations."""
        table = StudyPlan._get_table()
        from ..core.logging import logger
        
        try:
            # First, get all plans for the user
            response = table.query(
                IndexName='user-date-index',
                KeyConditionExpression='user_id = :user_id',
                ExpressionAttributeValues={':user_id': user_id},
                ProjectionExpression='id'
            )
            
            items_to_delete = response.get('Items', [])
            deleted_count = 0
            
            # Use batch_writer for efficient deletion (25 items at a time)
            if items_to_delete:
                with table.batch_writer() as batch:
                    for item in items_to_delete:
                        batch.delete_item(Key={'id': item['id']})
                        deleted_count += 1
            
            logger.info(f"Deleted {deleted_count} study plans for user {user_id}")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error deleting study plans for user {user_id}: {str(e)}")
            raise


class StudyPlanWithSyllabus(BaseModel):
    """Study plan with populated syllabus details."""
    id: str
    user_id: str
    study_date: str
    status: str
    completed_at: Optional[str] = None
    syllabus: Optional[Syllabus] = None
    
    class Config:
        from_attributes = True
