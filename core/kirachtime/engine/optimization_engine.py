"""
OptimizationEngine: AI-powered scheduling optimization
Generates optimal schedules using LLMs and learned patterns
"""

import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from ..models.task import Task, ScheduleBlock, BlockType, TaskPriority, EnergyLevel
from ..models.task import SchedulingStrategy, UserPreferences
from .schedule_manager import ScheduleManager
from .task_processor import TaskProcessor


class OptimizationEngine:
    """
    Generate and optimize schedules using AI.
    Learns from user patterns and applies scheduling strategies.
    """

    def __init__(self, schedule_manager: ScheduleManager, task_processor: TaskProcessor):
        self.schedule_manager = schedule_manager
        self.task_processor = task_processor

        # For MVP, we'll use rule-based optimization
        # In production, this would integrate with OpenAI GPT-4
        self.use_ai = False  # Toggle AI integration

    def generate_schedule(
        self,
        user_id: str,
        tasks: List[Task],
        date: datetime,
        strategy: Optional[SchedulingStrategy] = None,
        preferences: Optional[UserPreferences] = None
    ) -> List[ScheduleBlock]:
        """
        Generate an optimal schedule for given tasks and date.

        This is the main entry point for schedule generation.
        """
        if preferences is None:
            preferences = self.schedule_manager.preferences.get(user_id, UserPreferences())

        if strategy is None:
            strategy = self._get_default_strategy()

        # Get existing fixed blocks (meetings, appointments)
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        existing_blocks = self.schedule_manager.get_schedule(user_id, day_start, day_end)
        fixed_blocks = [b for b in existing_blocks if b.is_fixed]

        # Apply the scheduling strategy
        if self.use_ai:
            schedule = self._generate_with_ai(user_id, tasks, date, strategy, preferences, fixed_blocks)
        else:
            schedule = self._generate_with_rules(user_id, tasks, date, strategy, preferences, fixed_blocks)

        return schedule

    def _generate_with_rules(
        self,
        user_id: str,
        tasks: List[Task],
        date: datetime,
        strategy: SchedulingStrategy,
        preferences: UserPreferences,
        fixed_blocks: List[ScheduleBlock]
    ) -> List[ScheduleBlock]:
        """
        Rule-based schedule generation.
        Good baseline without requiring API calls.
        """
        schedule = []

        # Sort tasks by priority and urgency
        sorted_tasks = self.task_processor.prioritize_tasks(tasks)

        # Apply strategy-specific parameters
        focus_duration = strategy.parameters.get('focus_block_duration', 90)
        buffer_minutes = strategy.parameters.get('buffer_minutes', 15)
        deep_work_hours = strategy.parameters.get('deep_work_hours', ['09:00-12:00'])

        # Start scheduling from work start time
        current_time = date.replace(
            hour=int(preferences.work_start_time.split(':')[0]),
            minute=int(preferences.work_start_time.split(':')[1]),
            second=0,
            microsecond=0
        )

        work_end = date.replace(
            hour=int(preferences.work_end_time.split(':')[0]),
            minute=int(preferences.work_end_time.split(':')[1]),
            second=0,
            microsecond=0
        )

        # Track which tasks have been scheduled
        scheduled_task_ids = set()

        for task in sorted_tasks:
            if task.id in scheduled_task_ids:
                continue

            # Check if task duration fits in remaining time
            if current_time >= work_end:
                break

            # Check dependencies
            if task.dependencies:
                unmet_deps = [dep for dep in task.dependencies if dep not in scheduled_task_ids]
                if unmet_deps:
                    continue  # Skip for now, will try later

            # Find next available slot
            duration = self.task_processor.estimate_duration(task)
            slot = self._find_next_slot(current_time, work_end, duration, fixed_blocks, schedule)

            if not slot:
                continue  # Can't fit this task today

            slot_start, slot_end = slot

            # Determine block type based on task and strategy
            block_type = self._determine_block_type(task, strategy)

            # Create schedule block
            block = ScheduleBlock(
                user_id=user_id,
                task_id=task.id,
                task_title=task.title,
                start_time=slot_start,
                end_time=slot_end,
                block_type=block_type,
                is_fixed=False,
                notes=f"Priority: {task.priority.value}, Energy: {task.energy_level_required.value}"
            )

            schedule.append(block)
            scheduled_task_ids.add(task.id)

            # Add buffer time after task
            current_time = slot_end + timedelta(minutes=buffer_minutes)

            # Add breaks according to strategy
            if len(schedule) % 2 == 0:  # Every 2 tasks
                break_duration = preferences.break_frequency
                if current_time + timedelta(minutes=break_duration) <= work_end:
                    break_block = ScheduleBlock(
                        user_id=user_id,
                        start_time=current_time,
                        end_time=current_time + timedelta(minutes=break_duration),
                        block_type=BlockType.BREAK,
                        task_title="Break",
                        is_fixed=False
                    )
                    schedule.append(break_block)
                    current_time = break_block.end_time

        return schedule

    def _generate_with_ai(
        self,
        user_id: str,
        tasks: List[Task],
        date: datetime,
        strategy: SchedulingStrategy,
        preferences: UserPreferences,
        fixed_blocks: List[ScheduleBlock]
    ) -> List[ScheduleBlock]:
        """
        AI-powered schedule generation using LLM.
        Requires OpenAI API integration.
        """
        # Prepare prompt for LLM
        prompt = self._build_scheduling_prompt(tasks, date, strategy, preferences, fixed_blocks)

        # TODO: Call OpenAI API
        # response = openai.ChatCompletion.create(
        #     model="gpt-4",
        #     messages=[{"role": "user", "content": prompt}],
        #     temperature=0.7
        # )

        # For MVP without API, fall back to rules
        return self._generate_with_rules(user_id, tasks, date, strategy, preferences, fixed_blocks)

    def _build_scheduling_prompt(
        self,
        tasks: List[Task],
        date: datetime,
        strategy: SchedulingStrategy,
        preferences: UserPreferences,
        fixed_blocks: List[ScheduleBlock]
    ) -> str:
        """
        Build prompt for LLM to generate schedule.
        This is where prompt engineering happens.
        """
        tasks_json = [task.to_dict() for task in tasks]
        fixed_json = [block.to_dict() for block in fixed_blocks]

        prompt = f"""You are KirachTime, an expert AI scheduling assistant.

Current Date: {date.strftime('%Y-%m-%d (%A)')}

User Preferences:
- Working hours: {preferences.work_start_time} to {preferences.work_end_time}
- Energy pattern: {preferences.energy_pattern}
- Peak hours: {', '.join(preferences.peak_hours)}
- Preferred focus duration: {preferences.preferred_focus_duration} minutes
- Break frequency: {preferences.break_frequency} minutes

Scheduling Strategy: {strategy.name}
Strategy Type: {strategy.strategy_type}
Strategy Parameters: {json.dumps(strategy.parameters, indent=2)}

Fixed Commitments (cannot be moved):
{json.dumps(fixed_json, indent=2)}

Tasks to Schedule:
{json.dumps(tasks_json, indent=2)}

Your goal: Create an optimal schedule that:
1. Respects all fixed commitments
2. Matches high-energy tasks to user's peak hours
3. Includes appropriate breaks to maintain productivity
4. Groups similar tasks when beneficial
5. Accounts for buffer time between activities
6. Maximizes both productivity and well-being
7. Follows the specified scheduling strategy

Output format: JSON array of schedule blocks
[{{
    "task_id": "uuid or null for breaks",
    "task_title": "Task name",
    "start_time": "ISO datetime",
    "end_time": "ISO datetime",
    "block_type": "task|focus|break|buffer",
    "reasoning": "Brief explanation for this placement"
}}]

Generate the optimal schedule now:
"""
        return prompt

    def _find_next_slot(
        self,
        start_time: datetime,
        end_time: datetime,
        duration_minutes: int,
        fixed_blocks: List[ScheduleBlock],
        scheduled_blocks: List[ScheduleBlock]
    ) -> Optional[tuple[datetime, datetime]]:
        """
        Find the next available time slot of given duration.
        Avoids conflicts with fixed and already scheduled blocks.
        """
        all_blocks = fixed_blocks + scheduled_blocks
        all_blocks.sort(key=lambda b: b.start_time)

        current = start_time

        for block in all_blocks:
            # Check if there's space before this block
            if block.start_time > current:
                available_minutes = (block.start_time - current).total_seconds() / 60
                if available_minutes >= duration_minutes:
                    return (current, current + timedelta(minutes=duration_minutes))

            # Move past this block
            current = max(current, block.end_time)

        # Check remaining time at end
        remaining_minutes = (end_time - current).total_seconds() / 60
        if remaining_minutes >= duration_minutes:
            return (current, current + timedelta(minutes=duration_minutes))

        return None

    def _determine_block_type(self, task: Task, strategy: SchedulingStrategy) -> BlockType:
        """
        Determine what type of schedule block this should be.
        Based on task properties and strategy.
        """
        if task.category == 'meeting':
            return BlockType.MEETING

        if task.energy_level_required == EnergyLevel.HIGH:
            return BlockType.FOCUS  # Deep work block

        return BlockType.TASK

    def _get_default_strategy(self) -> SchedulingStrategy:
        """Get default scheduling strategy"""
        return SchedulingStrategy(
            name="Balanced Productivity",
            description="Balances deep work, meetings, and breaks for sustainable productivity",
            strategy_type="balanced",
            parameters={
                'focus_block_duration': 90,
                'break_frequency': 25,
                'buffer_minutes': 10,
                'deep_work_hours': ['09:00-12:00'],
                'max_meetings_per_day': 4,
            }
        )

    def optimize_existing_schedule(
        self,
        user_id: str,
        date: datetime,
        strategy: Optional[SchedulingStrategy] = None
    ) -> List[ScheduleBlock]:
        """
        Re-optimize an existing schedule.
        Useful when new tasks are added or priorities change.
        """
        # Get current schedule
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        current_schedule = self.schedule_manager.get_schedule(user_id, day_start, day_end)

        # Separate fixed vs flexible blocks
        fixed_blocks = [b for b in current_schedule if b.is_fixed]
        flexible_blocks = [b for b in current_schedule if not b.is_fixed]

        # Extract tasks from flexible blocks
        tasks = []
        for block in flexible_blocks:
            if block.task_id:
                # Reconstruct task from block
                # In production, would fetch from database
                task = Task(
                    id=block.task_id,
                    user_id=user_id,
                    title=block.task_title,
                    estimated_duration=block.duration_minutes()
                )
                tasks.append(task)

        # Regenerate schedule
        preferences = self.schedule_manager.preferences.get(user_id, UserPreferences())
        new_schedule = self.generate_schedule(user_id, tasks, date, strategy, preferences)

        # Combine with fixed blocks
        final_schedule = fixed_blocks + new_schedule
        final_schedule.sort(key=lambda b: b.start_time)

        return final_schedule

    def suggest_improvements(
        self,
        user_id: str,
        date: datetime,
        schedule: List[ScheduleBlock]
    ) -> List[Dict[str, str]]:
        """
        Analyze a schedule and suggest improvements.
        Returns list of suggestions with reasoning.
        """
        suggestions = []

        # Check for too many meetings
        meetings = [b for b in schedule if b.block_type == BlockType.MEETING]
        if len(meetings) > 5:
            suggestions.append({
                'type': 'too_many_meetings',
                'message': f"You have {len(meetings)} meetings scheduled. Consider consolidating or rescheduling some.",
                'severity': 'medium'
            })

        # Check for lack of breaks
        breaks = [b for b in schedule if b.block_type == BlockType.BREAK]
        focus_blocks = [b for b in schedule if b.block_type == BlockType.FOCUS]
        if len(focus_blocks) > 2 and len(breaks) == 0:
            suggestions.append({
                'type': 'no_breaks',
                'message': "No breaks scheduled. Add short breaks to maintain energy and focus.",
                'severity': 'high'
            })

        # Check for back-to-back meetings
        sorted_schedule = sorted(schedule, key=lambda b: b.start_time)
        for i in range(len(sorted_schedule) - 1):
            if (sorted_schedule[i].block_type == BlockType.MEETING and
                sorted_schedule[i + 1].block_type == BlockType.MEETING and
                sorted_schedule[i].end_time == sorted_schedule[i + 1].start_time):
                suggestions.append({
                    'type': 'back_to_back_meetings',
                    'message': f"Back-to-back meetings at {sorted_schedule[i].start_time.strftime('%H:%M')}. Add 5-10 minute buffer.",
                    'severity': 'medium'
                })
                break  # Only report once

        # Check for schedule density
        total_minutes = sum(b.duration_minutes() for b in schedule)
        if total_minutes > 450:  # More than 7.5 hours
            suggestions.append({
                'type': 'overcommitted',
                'message': f"Schedule is very full ({total_minutes // 60}h {total_minutes % 60}m). Consider moving some tasks to another day.",
                'severity': 'high'
            })

        return suggestions

    def calculate_schedule_effectiveness(
        self,
        schedule: List[ScheduleBlock],
        completed_tasks: List[Task]
    ) -> Dict[str, float]:
        """
        Calculate how effective a schedule was.
        Uses actual completion data and user feedback.
        """
        if not schedule:
            return {'effectiveness': 0.5}

        # Completion rate
        scheduled_task_ids = {b.task_id for b in schedule if b.task_id}
        completed_task_ids = {t.id for t in completed_tasks}
        completion_rate = len(scheduled_task_ids & completed_task_ids) / len(scheduled_task_ids) if scheduled_task_ids else 0

        # Adherence rate (did user follow the schedule?)
        adherence_blocks = [b for b in schedule if hasattr(b, 'adherence')]
        adherence_rate = sum(1 for b in adherence_blocks if b.adherence) / len(adherence_blocks) if adherence_blocks else 0.5

        # Productivity scores
        productivity_blocks = [b for b in schedule if b.actual_productivity is not None]
        avg_productivity = sum(b.actual_productivity for b in productivity_blocks) / len(productivity_blocks) if productivity_blocks else 0.5

        # Overall effectiveness (weighted combination)
        effectiveness = (
            0.4 * completion_rate +
            0.3 * adherence_rate +
            0.3 * avg_productivity
        )

        return {
            'effectiveness': effectiveness,
            'completion_rate': completion_rate,
            'adherence_rate': adherence_rate,
            'average_productivity': avg_productivity,
        }

    def learn_from_feedback(
        self,
        strategy: SchedulingStrategy,
        schedule: List[ScheduleBlock],
        completed_tasks: List[Task],
        user_feedback: Dict[str, Any]
    ):
        """
        Update strategy effectiveness based on actual results.
        Enables continuous improvement.
        """
        effectiveness_metrics = self.calculate_schedule_effectiveness(schedule, completed_tasks)

        # Update strategy metrics (exponential moving average)
        alpha = 0.2  # Learning rate
        for metric_name, new_value in effectiveness_metrics.items():
            if metric_name in strategy.effectiveness_metrics:
                old_value = strategy.effectiveness_metrics[metric_name]
                strategy.effectiveness_metrics[metric_name] = alpha * new_value + (1 - alpha) * old_value
            else:
                strategy.effectiveness_metrics[metric_name] = new_value

        # Increment usage count
        strategy.usage_count += 1

        # Update success rate
        if effectiveness_metrics['effectiveness'] > 0.7:
            strategy.success_rate = (strategy.success_rate * (strategy.usage_count - 1) + 1) / strategy.usage_count
        else:
            strategy.success_rate = (strategy.success_rate * (strategy.usage_count - 1)) / strategy.usage_count

        strategy.updated_at = datetime.utcnow()


# Example usage
if __name__ == "__main__":
    # Setup
    schedule_manager = ScheduleManager()
    task_processor = TaskProcessor()
    optimizer = OptimizationEngine(schedule_manager, task_processor)

    # Create test data
    user_id = "test_user"
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # Add user preferences
    prefs = UserPreferences(user_id=user_id)
    schedule_manager.preferences[user_id] = prefs

    # Create some tasks
    tasks = [
        Task(
            user_id=user_id,
            title="Write quarterly report",
            estimated_duration=120,
            priority=TaskPriority.HIGH,
            energy_level_required=EnergyLevel.HIGH,
            category="writing"
        ),
        Task(
            user_id=user_id,
            title="Review team PRs",
            estimated_duration=45,
            priority=TaskPriority.MEDIUM,
            energy_level_required=EnergyLevel.MEDIUM,
            category="review"
        ),
        Task(
            user_id=user_id,
            title="Respond to emails",
            estimated_duration=30,
            priority=TaskPriority.LOW,
            energy_level_required=EnergyLevel.LOW,
            category="admin"
        ),
    ]

    # Generate schedule
    print("Generating optimal schedule...\n")
    schedule = optimizer.generate_schedule(user_id, tasks, today)

    print(f"Generated {len(schedule)} schedule blocks:\n")
    for block in schedule:
        print(f"{block.start_time.strftime('%H:%M')} - {block.end_time.strftime('%H:%M')}: "
              f"{block.task_title} [{block.block_type.value}]")

    # Get suggestions
    print("\nSchedule suggestions:")
    suggestions = optimizer.suggest_improvements(user_id, today, schedule)
    for suggestion in suggestions:
        print(f"  [{suggestion['severity']}] {suggestion['message']}")
