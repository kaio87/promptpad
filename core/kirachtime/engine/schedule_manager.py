"""
ScheduleManager: Central orchestrator for calendar and task management
Handles schedule creation, conflict detection, and synchronization
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from ..models.task import Task, ScheduleBlock, BlockType, TaskStatus
from ..models.task import UserPreferences


class ScheduleManager:
    """
    Manage user schedules, detect conflicts, and coordinate tasks.
    """

    def __init__(self):
        self.schedules: Dict[str, List[ScheduleBlock]] = {}  # user_id -> blocks
        self.preferences: Dict[str, UserPreferences] = {}  # user_id -> prefs

    def get_schedule(self, user_id: str, start_date: datetime, end_date: datetime) -> List[ScheduleBlock]:
        """Get all schedule blocks for user in date range"""
        user_blocks = self.schedules.get(user_id, [])

        return [
            block for block in user_blocks
            if block.start_time >= start_date and block.end_time <= end_date
        ]

    def add_block(self, block: ScheduleBlock) -> Tuple[bool, Optional[str]]:
        """
        Add a schedule block.
        Returns (success, error_message)
        """
        user_id = block.user_id

        if user_id not in self.schedules:
            self.schedules[user_id] = []

        # Check for conflicts
        conflicts = self.find_conflicts(block, user_id)
        if conflicts and block.is_fixed:
            return False, f"Conflicts with {len(conflicts)} existing blocks"

        self.schedules[user_id].append(block)
        return True, None

    def remove_block(self, user_id: str, block_id: str) -> bool:
        """Remove a schedule block"""
        if user_id not in self.schedules:
            return False

        original_len = len(self.schedules[user_id])
        self.schedules[user_id] = [b for b in self.schedules[user_id] if b.id != block_id]

        return len(self.schedules[user_id]) < original_len

    def update_block(self, user_id: str, block_id: str, updates: Dict[str, Any]) -> bool:
        """Update properties of a schedule block"""
        if user_id not in self.schedules:
            return False

        for block in self.schedules[user_id]:
            if block.id == block_id:
                for key, value in updates.items():
                    if hasattr(block, key):
                        setattr(block, key, value)
                return True

        return False

    def find_conflicts(self, new_block: ScheduleBlock, user_id: str) -> List[ScheduleBlock]:
        """Find all blocks that conflict with the new block"""
        user_blocks = self.schedules.get(user_id, [])

        conflicts = []
        for block in user_blocks:
            if block.id != new_block.id and block.overlaps_with(new_block):
                conflicts.append(block)

        return conflicts

    def get_available_slots(
        self,
        user_id: str,
        date: datetime,
        duration_minutes: int,
        preferences: Optional[UserPreferences] = None
    ) -> List[Tuple[datetime, datetime]]:
        """
        Find available time slots for a task of given duration.
        Returns list of (start_time, end_time) tuples.
        """
        if preferences is None:
            preferences = self.preferences.get(user_id, UserPreferences())

        # Define work day boundaries
        day_start = date.replace(
            hour=int(preferences.work_start_time.split(':')[0]),
            minute=int(preferences.work_start_time.split(':')[1]),
            second=0,
            microsecond=0
        )
        day_end = date.replace(
            hour=int(preferences.work_end_time.split(':')[0]),
            minute=int(preferences.work_end_time.split(':')[1]),
            second=0,
            microsecond=0
        )

        # Get all blocks for the day
        day_blocks = self.get_schedule(user_id, day_start, day_end)
        day_blocks.sort(key=lambda b: b.start_time)

        available_slots = []
        current_time = day_start

        # Find gaps between blocks
        for block in day_blocks:
            if block.start_time > current_time:
                # There's a gap
                gap_duration = (block.start_time - current_time).total_seconds() / 60
                if gap_duration >= duration_minutes:
                    available_slots.append((current_time, block.start_time))

            current_time = max(current_time, block.end_time)

        # Check time after last block
        if current_time < day_end:
            gap_duration = (day_end - current_time).total_seconds() / 60
            if gap_duration >= duration_minutes:
                available_slots.append((current_time, day_end))

        return available_slots

    def find_optimal_slot(
        self,
        user_id: str,
        task: Task,
        start_date: datetime,
        end_date: datetime,
        preferences: Optional[UserPreferences] = None
    ) -> Optional[Tuple[datetime, datetime]]:
        """
        Find the best time slot for a task within date range.
        Considers user preferences, energy patterns, and existing schedule.
        """
        if preferences is None:
            preferences = self.preferences.get(user_id, UserPreferences())

        best_slot = None
        best_score = -1

        # Check each day in range
        current_date = start_date
        while current_date <= end_date:
            # Check if this is a working day
            if current_date.weekday() in preferences.working_days:
                slots = self.get_available_slots(user_id, current_date, task.estimated_duration, preferences)

                for slot_start, slot_end in slots:
                    score = self._score_time_slot(task, slot_start, preferences)

                    if score > best_score:
                        best_score = score
                        # Create slot with exact duration needed
                        best_slot = (slot_start, slot_start + timedelta(minutes=task.estimated_duration))

            current_date += timedelta(days=1)

        return best_slot

    def _score_time_slot(self, task: Task, slot_start: datetime, preferences: UserPreferences) -> float:
        """
        Score how good a time slot is for this task.
        Higher score = better fit.
        """
        score = 50.0  # Base score

        hour_str = slot_start.strftime("%H:%M")

        # Match energy level to time of day
        if task.energy_level_required.value == 'high':
            # High-energy tasks prefer peak hours
            if any(self._time_in_range(hour_str, time_range) for time_range in preferences.peak_hours):
                score += 30
        elif task.energy_level_required.value == 'low':
            # Low-energy tasks OK during low-energy hours
            if any(self._time_in_range(hour_str, time_range) for time_range in preferences.low_energy_hours):
                score += 20

        # Prefer user's preferred time of day for this task
        if task.preferred_time_of_day:
            if task.preferred_time_of_day == 'morning' and slot_start.hour < 12:
                score += 20
            elif task.preferred_time_of_day == 'afternoon' and 12 <= slot_start.hour < 17:
                score += 20
            elif task.preferred_time_of_day == 'evening' and slot_start.hour >= 17:
                score += 20

        # Earlier in the week is slightly better (less procrastination)
        weekday_bonus = (5 - slot_start.weekday()) * 2
        score += weekday_bonus

        # Deadline urgency
        if task.deadline:
            time_until_deadline = (task.deadline - slot_start).total_seconds() / 3600
            if time_until_deadline < 24:
                score += 40  # Very urgent
            elif time_until_deadline < 72:
                score += 20  # Somewhat urgent

        return score

    def _time_in_range(self, time_str: str, time_range: str) -> bool:
        """Check if time_str falls within time_range (e.g., '09:00-12:00')"""
        try:
            start_str, end_str = time_range.split('-')
            return start_str <= time_str <= end_str
        except:
            return False

    def calculate_schedule_metrics(self, user_id: str, date: datetime) -> Dict[str, Any]:
        """
        Calculate metrics about the schedule for a given day.
        Used for analytics and optimization.
        """
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)

        blocks = self.get_schedule(user_id, day_start, day_end)

        total_scheduled_minutes = sum(block.duration_minutes() for block in blocks)
        task_blocks = [b for b in blocks if b.block_type == BlockType.TASK]
        meeting_blocks = [b for b in blocks if b.block_type == BlockType.MEETING]
        break_blocks = [b for b in blocks if b.block_type == BlockType.BREAK]

        # Calculate fragmentation (how many gaps)
        sorted_blocks = sorted(blocks, key=lambda b: b.start_time)
        gaps = 0
        for i in range(len(sorted_blocks) - 1):
            if sorted_blocks[i].end_time < sorted_blocks[i + 1].start_time:
                gaps += 1

        # Calculate average productivity (if tracked)
        productivity_scores = [b.actual_productivity for b in blocks if b.actual_productivity is not None]
        avg_productivity = sum(productivity_scores) / len(productivity_scores) if productivity_scores else None

        return {
            'total_scheduled_minutes': total_scheduled_minutes,
            'task_count': len(task_blocks),
            'meeting_count': len(meeting_blocks),
            'break_count': len(break_blocks),
            'schedule_fragmentation': gaps,
            'average_productivity': avg_productivity,
            'utilization_rate': total_scheduled_minutes / (8 * 60),  # Assuming 8-hour day
        }

    def detect_overcommitment(self, user_id: str, date: datetime, preferences: Optional[UserPreferences] = None) -> Dict[str, Any]:
        """
        Detect if user is overcommitted on a given day.
        Returns warnings and recommendations.
        """
        if preferences is None:
            preferences = self.preferences.get(user_id, UserPreferences())

        metrics = self.calculate_schedule_metrics(user_id, date)
        warnings = []
        recommendations = []

        # Check total working hours
        work_hours = int(preferences.work_end_time.split(':')[0]) - int(preferences.work_start_time.split(':')[0])
        max_work_minutes = work_hours * 60

        if metrics['total_scheduled_minutes'] > max_work_minutes:
            warnings.append(f"Overcommitted by {metrics['total_scheduled_minutes'] - max_work_minutes} minutes")
            recommendations.append("Consider moving some tasks to another day")

        # Check meeting count
        if metrics['meeting_count'] > preferences.max_meetings_per_day:
            warnings.append(f"Too many meetings ({metrics['meeting_count']} > {preferences.max_meetings_per_day})")
            recommendations.append("Try to consolidate or reschedule some meetings")

        # Check for breaks
        if metrics['task_count'] > 3 and metrics['break_count'] == 0:
            warnings.append("No breaks scheduled")
            recommendations.append("Add short breaks between tasks to maintain energy")

        # Check fragmentation
        if metrics['schedule_fragmentation'] > 5:
            warnings.append("Schedule is highly fragmented")
            recommendations.append("Try batching similar tasks together")

        return {
            'is_overcommitted': len(warnings) > 0,
            'warnings': warnings,
            'recommendations': recommendations,
            'metrics': metrics,
        }

    def rebalance_schedule(self, user_id: str, date: datetime) -> List[ScheduleBlock]:
        """
        Attempt to rebalance an overcommitted schedule.
        Move flexible tasks, add breaks, consolidate meetings.
        """
        blocks = self.get_schedule(user_id, date.replace(hour=0, minute=0, second=0, microsecond=0),
                                    date.replace(hour=23, minute=59, second=59, microsecond=0))

        # Separate fixed vs flexible blocks
        fixed_blocks = [b for b in blocks if b.is_fixed]
        flexible_blocks = [b for b in blocks if not b.is_fixed]

        # TODO: Implement rebalancing logic
        # For MVP, just return current schedule
        # In production, this would use OptimizationEngine

        return blocks

    def export_to_ical(self, user_id: str, start_date: datetime, end_date: datetime) -> str:
        """
        Export schedule to iCalendar format.
        For syncing with external calendar apps.
        """
        blocks = self.get_schedule(user_id, start_date, end_date)

        ical_lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//KirachTime//EN",
        ]

        for block in blocks:
            ical_lines.extend([
                "BEGIN:VEVENT",
                f"UID:{block.id}",
                f"DTSTAMP:{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}",
                f"DTSTART:{block.start_time.strftime('%Y%m%dT%H%M%SZ')}",
                f"DTEND:{block.end_time.strftime('%Y%m%dT%H%M%SZ')}",
                f"SUMMARY:{block.task_title}",
                f"DESCRIPTION:{block.notes}",
                "END:VEVENT",
            ])

        ical_lines.append("END:VCALENDAR")

        return "\n".join(ical_lines)


# Example usage
if __name__ == "__main__":
    manager = ScheduleManager()

    # Create a user and preferences
    user_id = "user_123"
    prefs = UserPreferences(user_id=user_id)
    manager.preferences[user_id] = prefs

    # Add some blocks
    now = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)

    block1 = ScheduleBlock(
        user_id=user_id,
        start_time=now,
        end_time=now + timedelta(hours=1),
        task_title="Team Meeting",
        block_type=BlockType.MEETING,
        is_fixed=True
    )

    block2 = ScheduleBlock(
        user_id=user_id,
        start_time=now + timedelta(hours=2),
        end_time=now + timedelta(hours=4),
        task_title="Deep Work: Code Review",
        block_type=BlockType.FOCUS
    )

    manager.add_block(block1)
    manager.add_block(block2)

    # Find available slots
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    available = manager.get_available_slots(user_id, today, duration_minutes=60)

    print(f"Available 60-minute slots today: {len(available)}")
    for start, end in available[:3]:
        print(f"  {start.strftime('%H:%M')} - {end.strftime('%H:%M')}")

    # Check schedule metrics
    metrics = manager.calculate_schedule_metrics(user_id, today)
    print(f"\nSchedule metrics:")
    print(f"  Total scheduled: {metrics['total_scheduled_minutes']} minutes")
    print(f"  Tasks: {metrics['task_count']}, Meetings: {metrics['meeting_count']}")
    print(f"  Utilization: {metrics['utilization_rate']:.1%}")
