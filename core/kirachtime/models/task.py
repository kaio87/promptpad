"""
Core data models for KirachTime scheduling system
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from enum import Enum


class TaskPriority(Enum):
    """Task priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TaskStatus(Enum):
    """Task completion status"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"


class EnergyLevel(Enum):
    """Required energy/focus level for task"""
    LOW = "low"      # Admin, email, simple tasks
    MEDIUM = "medium"  # Regular work, meetings
    HIGH = "high"     # Deep work, complex problem solving


class BlockType(Enum):
    """Types of schedule blocks"""
    TASK = "task"
    MEETING = "meeting"
    BREAK = "break"
    FOCUS = "focus"      # Deep work session
    BUFFER = "buffer"    # Transition time
    PERSONAL = "personal"


@dataclass
class Task:
    """
    Represents a single task to be scheduled.
    Core unit of work in KirachTime.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    title: str = ""
    description: str = ""
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING

    # Time management
    deadline: Optional[datetime] = None
    estimated_duration: int = 30  # minutes
    actual_duration: Optional[int] = None

    # Categorization
    category: str = "general"
    tags: List[str] = field(default_factory=list)

    # Dependencies and relationships
    dependencies: List[str] = field(default_factory=list)  # Task IDs that must complete first
    parent_task_id: Optional[str] = None
    subtasks: List[str] = field(default_factory=list)

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

    # Scheduling hints
    energy_level_required: EnergyLevel = EnergyLevel.MEDIUM
    flexibility: str = "flexible"  # flexible, preferred, fixed
    preferred_time_of_day: Optional[str] = None  # morning, afternoon, evening
    location: Optional[str] = None
    tools_required: List[str] = field(default_factory=list)

    # Effectiveness tracking
    productivity_score: Optional[float] = None  # 0-1, how well did it go?
    focus_score: Optional[float] = None  # 0-1, how focused was user?

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority.value,
            "status": self.status.value,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "estimated_duration": self.estimated_duration,
            "actual_duration": self.actual_duration,
            "category": self.category,
            "tags": self.tags,
            "dependencies": self.dependencies,
            "parent_task_id": self.parent_task_id,
            "subtasks": self.subtasks,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "energy_level_required": self.energy_level_required.value,
            "flexibility": self.flexibility,
            "preferred_time_of_day": self.preferred_time_of_day,
            "location": self.location,
            "tools_required": self.tools_required,
            "productivity_score": self.productivity_score,
            "focus_score": self.focus_score,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Task':
        """Create Task from dictionary"""
        task = cls()
        task.id = data.get("id", task.id)
        task.user_id = data.get("user_id", "")
        task.title = data.get("title", "")
        task.description = data.get("description", "")

        # Enums
        if "priority" in data:
            task.priority = TaskPriority(data["priority"])
        if "status" in data:
            task.status = TaskStatus(data["status"])
        if "energy_level_required" in data:
            task.energy_level_required = EnergyLevel(data["energy_level_required"])

        # Datetime fields
        if "deadline" in data and data["deadline"]:
            task.deadline = datetime.fromisoformat(data["deadline"])
        if "created_at" in data:
            task.created_at = datetime.fromisoformat(data["created_at"])
        if "updated_at" in data:
            task.updated_at = datetime.fromisoformat(data["updated_at"])
        if "completed_at" in data and data["completed_at"]:
            task.completed_at = datetime.fromisoformat(data["completed_at"])

        # Other fields
        task.estimated_duration = data.get("estimated_duration", 30)
        task.actual_duration = data.get("actual_duration")
        task.category = data.get("category", "general")
        task.tags = data.get("tags", [])
        task.dependencies = data.get("dependencies", [])
        task.parent_task_id = data.get("parent_task_id")
        task.subtasks = data.get("subtasks", [])
        task.flexibility = data.get("flexibility", "flexible")
        task.preferred_time_of_day = data.get("preferred_time_of_day")
        task.location = data.get("location")
        task.tools_required = data.get("tools_required", [])
        task.productivity_score = data.get("productivity_score")
        task.focus_score = data.get("focus_score")

        return task

    def is_overdue(self) -> bool:
        """Check if task is past deadline"""
        if not self.deadline:
            return False
        return datetime.utcnow() > self.deadline and self.status != TaskStatus.COMPLETED

    def time_until_deadline(self) -> Optional[timedelta]:
        """Get time remaining until deadline"""
        if not self.deadline:
            return None
        return self.deadline - datetime.utcnow()

    def mark_completed(self):
        """Mark task as completed"""
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def calculate_urgency_score(self) -> float:
        """
        Calculate urgency score based on deadline and priority.
        Higher score = more urgent
        """
        score = 0.0

        # Priority contribution
        priority_weights = {
            TaskPriority.LOW: 0.25,
            TaskPriority.MEDIUM: 0.5,
            TaskPriority.HIGH: 0.75,
            TaskPriority.URGENT: 1.0
        }
        score += priority_weights[self.priority] * 50

        # Deadline contribution
        if self.deadline:
            time_left = self.time_until_deadline()
            if time_left:
                hours_left = time_left.total_seconds() / 3600
                if hours_left < 0:
                    score += 50  # Overdue!
                elif hours_left < 24:
                    score += 40  # Due today
                elif hours_left < 72:
                    score += 30  # Due in 3 days
                elif hours_left < 168:
                    score += 20  # Due this week
                else:
                    score += 10  # Due later

        return min(score, 100)  # Cap at 100


@dataclass
class ScheduleBlock:
    """
    Represents a time block in the schedule.
    Can be a task, meeting, break, or other activity.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""

    # Time range
    start_time: datetime = field(default_factory=datetime.utcnow)
    end_time: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(minutes=30))

    # Associated task (if any)
    task_id: Optional[str] = None
    task_title: str = ""

    # Block properties
    block_type: BlockType = BlockType.TASK
    is_fixed: bool = False  # Cannot be moved?

    # Effectiveness tracking
    effectiveness_score: Optional[float] = None  # How well did this block work?
    actual_productivity: Optional[float] = None  # User self-reported
    adherence: bool = True  # Did user follow the schedule?

    # Metadata
    notes: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)

    def duration_minutes(self) -> int:
        """Calculate block duration in minutes"""
        delta = self.end_time - self.start_time
        return int(delta.total_seconds() / 60)

    def overlaps_with(self, other: 'ScheduleBlock') -> bool:
        """Check if this block overlaps with another"""
        return not (self.end_time <= other.start_time or self.start_time >= other.end_time)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "task_id": self.task_id,
            "task_title": self.task_title,
            "block_type": self.block_type.value,
            "is_fixed": self.is_fixed,
            "effectiveness_score": self.effectiveness_score,
            "actual_productivity": self.actual_productivity,
            "adherence": self.adherence,
            "notes": self.notes,
            "duration_minutes": self.duration_minutes(),
        }


@dataclass
class SchedulingStrategy:
    """
    Defines a strategy for scheduling tasks.
    Integrates with PromptPad as shareable/remixable prompts.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    prompt_id: Optional[str] = None  # Links to PromptShell
    user_id: str = ""

    # Strategy identity
    name: str = ""
    description: str = ""
    strategy_type: str = "balanced"  # time_blocking, energy_based, deadline_driven, balanced

    # Strategy parameters
    parameters: Dict[str, Any] = field(default_factory=dict)
    # Example parameters:
    # - focus_block_duration: 90 (minutes)
    # - break_frequency: 25 (minutes)
    # - max_meetings_per_day: 3
    # - deep_work_hours: ["09:00-12:00"]
    # - buffer_percentage: 0.15 (15% buffer time)

    # Effectiveness tracking
    effectiveness_metrics: Dict[str, float] = field(default_factory=dict)
    # Metrics:
    # - completion_rate: 0.85
    # - user_satisfaction: 0.9
    # - schedule_adherence: 0.78

    # Usage statistics (for viral mechanics)
    usage_count: int = 0
    remix_count: int = 0
    success_rate: float = 0.0

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    is_public: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "prompt_id": self.prompt_id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "strategy_type": self.strategy_type,
            "parameters": self.parameters,
            "effectiveness_metrics": self.effectiveness_metrics,
            "usage_count": self.usage_count,
            "remix_count": self.remix_count,
            "success_rate": self.success_rate,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "is_public": self.is_public,
        }

    def calculate_effectiveness(self) -> float:
        """Calculate overall effectiveness score"""
        if not self.effectiveness_metrics:
            return 0.5  # Neutral for new strategies

        # Weighted average of metrics
        weights = {
            "completion_rate": 0.4,
            "user_satisfaction": 0.35,
            "schedule_adherence": 0.25,
        }

        score = 0.0
        for metric, weight in weights.items():
            score += self.effectiveness_metrics.get(metric, 0.5) * weight

        return score


@dataclass
class UserPreferences:
    """
    User preferences for scheduling.
    Guides the optimization engine.
    """
    user_id: str = ""

    # Working hours
    work_start_time: str = "09:00"
    work_end_time: str = "17:00"
    working_days: List[int] = field(default_factory=lambda: [0, 1, 2, 3, 4])  # Mon-Fri

    # Focus preferences
    preferred_focus_duration: int = 90  # minutes
    break_frequency: int = 25  # minutes (Pomodoro style)
    max_focus_blocks_per_day: int = 4

    # Meeting preferences
    meeting_buffer_minutes: int = 5  # Time between meetings
    max_meetings_per_day: int = 5
    no_meeting_blocks: List[str] = field(default_factory=list)  # e.g., ["09:00-12:00"]

    # Energy pattern
    energy_pattern: str = "morning_person"  # morning_person, night_owl, consistent
    peak_hours: List[str] = field(default_factory=lambda: ["09:00-12:00"])
    low_energy_hours: List[str] = field(default_factory=lambda: ["14:00-15:00"])

    # Notifications
    reminder_minutes_before: int = 15
    daily_digest_time: Optional[str] = "08:00"

    # Timezone
    timezone: str = "UTC"

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "user_id": self.user_id,
            "work_start_time": self.work_start_time,
            "work_end_time": self.work_end_time,
            "working_days": self.working_days,
            "preferred_focus_duration": self.preferred_focus_duration,
            "break_frequency": self.break_frequency,
            "max_focus_blocks_per_day": self.max_focus_blocks_per_day,
            "meeting_buffer_minutes": self.meeting_buffer_minutes,
            "max_meetings_per_day": self.max_meetings_per_day,
            "no_meeting_blocks": self.no_meeting_blocks,
            "energy_pattern": self.energy_pattern,
            "peak_hours": self.peak_hours,
            "low_energy_hours": self.low_energy_hours,
            "reminder_minutes_before": self.reminder_minutes_before,
            "daily_digest_time": self.daily_digest_time,
            "timezone": self.timezone,
        }
