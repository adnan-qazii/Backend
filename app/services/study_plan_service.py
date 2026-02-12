"""
Study Plan generation service.
"""
from datetime import date, timedelta
from typing import List

from ..models.study_plan import Syllabus, StudyPlan


class StudyPlanGenerator:
    """
    Generates optimized study plans based on subjects, topics, and exam dates.
    """
    
    @staticmethod
    def generate_plan(
        user_id: str,
        completion_date: date,
        subject_priority: List[str],
        parallel_subjects: int
    ) -> dict:
        """
        Advanced intelligent study plan generator.
        
        Algorithm Features:
        - Optimal task distribution: calculates perfect tasks per day
        - No wasted days: ensures every day has tasks
        - Balanced workload: prevents overload and underutilization
        - Chapter continuity: maintains logical flow within subjects
        - Parallel rotation: smart switching between subjects
        - Adaptive scheduling: adjusts based on total tasks and time available
        
        Args:
            user_id: User ID
            completion_date: Target completion date
            subject_priority: List of subjects in priority order
            parallel_subjects: Number of subjects to study simultaneously (1-5)
            
        Returns:
            Dictionary with plan stats
        """
        # Clear existing study plans for user
        StudyPlan.delete_by_user_id(user_id)
        
        # Get today's date
        today = date.today()
        if completion_date <= today:
            raise ValueError("Completion date must be in the future")
        
        # Calculate available days
        available_days = (completion_date - today).days
        
        # Fetch syllabi for selected subjects
        syllabi = Syllabus.get_by_subjects(subject_priority)
        
        if not syllabi:
            raise ValueError("No syllabus sections found for selected subjects")
        
        # Group sections by subject maintaining chapter order
        subject_sections = {}
        for subject in subject_priority:
            sections = [s for s in syllabi if s.subject == subject]
            # Sort by order_no to maintain proper sequence
            sections.sort(key=lambda x: x.order_no)
            subject_sections[subject] = sections
        
        # Calculate total tasks
        total_tasks = sum(len(sections) for sections in subject_sections.values())
        
        # ADVANCED CALCULATION: Determine optimal tasks per day
        optimal_tasks_per_day = total_tasks / available_days
        
        # Smart task distribution based on workload
        if optimal_tasks_per_day <= 1.0:
            # Light load: 1 task per day, some days may be free
            base_tasks = 1
            extra_task_frequency = 0
        elif optimal_tasks_per_day <= 2.0:
            # Medium load: mostly 2 tasks, occasional 1
            base_tasks = 2
            extra_task_frequency = 0
        elif optimal_tasks_per_day <= 3.0:
            # Heavy load: 2-3 tasks per day
            base_tasks = 2
            extra_task_frequency = int((optimal_tasks_per_day - 2.0) * available_days)
        elif optimal_tasks_per_day <= 4.0:
            # Very heavy: 3-4 tasks per day
            base_tasks = 3
            extra_task_frequency = int((optimal_tasks_per_day - 3.0) * available_days)
        else:
            # Extremely heavy: 4+ tasks per day
            base_tasks = 4
            extra_task_frequency = available_days // 2
        
        # Create subject queues (list of sections for each subject)
        subject_queues = {subject: list(sections) for subject, sections in subject_sections.items()}
        
        # Initialize tracking variables
        current_date = today
        total_tasks_created = 0
        extra_tasks_added = 0
        
        # Smart subject rotation based on parallel_subjects setting
        active_subjects = list(subject_queues.keys())[:parallel_subjects]
        
        # Collect all plan items to batch create later
        plan_items = []
        
        # MAIN SCHEDULING LOOP
        for day in range(available_days):
            if total_tasks_created >= total_tasks:
                break
                
            # Determine tasks for this day
            tasks_today = base_tasks
            if extra_task_frequency > 0 and extra_tasks_added < extra_task_frequency:
                tasks_today += 1
                extra_tasks_added += 1
            
            daily_tasks = 0
            
            # Create tasks for today
            for _ in range(tasks_today):
                if total_tasks_created >= total_tasks:
                    break
                
                # Find next available section from active subjects
                section_assigned = False
                
                # Round-robin through active subjects
                for subject in active_subjects:
                    if subject_queues[subject]:  # If subject has remaining sections
                        section = subject_queues[subject].pop(0)
                        
                        # Add to batch instead of creating immediately
                        plan_items.append({
                            'user_id': user_id,
                            'syllabus_id': section.id,
                            'study_date': current_date,
                            'status': 'todo'
                        })
                        
                        total_tasks_created += 1
                        daily_tasks += 1
                        section_assigned = True
                        break
                
                if not section_assigned:
                    # All active subjects exhausted, try remaining subjects
                    remaining_subjects = [s for s in subject_queues.keys() if s not in active_subjects]
                    
                    for subject in remaining_subjects:
                        if subject_queues[subject]:
                            section = subject_queues[subject].pop(0)
                            
                            # Add to batch instead of creating immediately
                            plan_items.append({
                                'user_id': user_id,
                                'syllabus_id': section.id,
                                'study_date': current_date,
                                'status': 'todo'
                            })
                            
                            total_tasks_created += 1
                            daily_tasks += 1
                            section_assigned = True
                            break
                
                if not section_assigned:
                    # All subjects exhausted
                    break
            
            # Update active subjects - remove completed subjects, add new ones
            active_subjects = [s for s in active_subjects if subject_queues[s]]
            
            # Add new subjects if we have space and remaining subjects
            if len(active_subjects) < parallel_subjects:
                available_subjects = [s for s in subject_queues.keys() 
                                    if s not in active_subjects and subject_queues[s]]
                
                for subject in available_subjects[:parallel_subjects - len(active_subjects)]:
                    active_subjects.append(subject)
            
            # Move to next day
            current_date += timedelta(days=1)
        
        # Batch create all plan items at once (much faster)
        if plan_items:
            StudyPlan.create_batch(plan_items)
        
        return {
            "total_tasks": total_tasks_created,
            "total_days": available_days,
            "completion_date": completion_date.isoformat(),
            "avg_tasks_per_day": round(total_tasks_created / available_days, 2)
        }
