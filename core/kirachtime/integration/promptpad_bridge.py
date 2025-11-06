"""
Integration between KirachTime and PromptPad's viral mechanics.
Enables sharing and remixing of scheduling strategies.
"""

import sys
import os
from typing import Dict, Any, List, Optional

# Add parent directory to path to import PromptShell
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../'))

from core.engine.prompt_shell import PromptShell, ExecutionMetrics
from ..models.task import SchedulingStrategy, Task, ScheduleBlock
from ..engine.optimization_engine import OptimizationEngine


class SchedulingPromptTemplate:
    """
    Pre-built prompt templates for common scheduling strategies.
    These can be shared and remixed in PromptPad.
    """

    @staticmethod
    def deep_work_optimizer() -> str:
        """Strategy that protects focus time and batches shallow tasks"""
        return """You are scheduling {num_tasks} tasks for {user_name}.

Scheduling Rules:
- Morning (9am-12pm): Deep work only, {deep_work_duration} minute blocks
- Afternoon: Meetings and collaborative work allowed
- No back-to-back meetings, include {buffer_minutes} minute buffers
- Batch similar tasks together to reduce context switching
- Reserve last hour of day for admin/email

Deep work tasks: {deep_work_tasks}
Other tasks: {other_tasks}
Fixed commitments: {fixed_blocks}

Energy pattern: {energy_pattern}

Create an optimal schedule that maximizes deep work quality.
Output as JSON array of schedule blocks."""

    @staticmethod
    def energy_based_planner() -> str:
        """Match tasks to natural energy rhythms"""
        return """Schedule tasks based on user's energy pattern: {energy_pattern}

High-energy hours: {high_energy_hours}
Medium-energy hours: {medium_energy_hours}
Low-energy hours: {low_energy_hours}

Tasks requiring high focus: {high_focus_tasks}
Tasks requiring medium focus: {medium_focus_tasks}
Tasks requiring low focus: {low_focus_tasks}

Fixed commitments: {fixed_blocks}

Match each task to the appropriate energy level time slot.
Include breaks at natural energy dips.
Explain your reasoning for each placement.

Output as JSON schedule."""

    @staticmethod
    def deadline_defender() -> str:
        """Prioritize based on deadlines and urgency"""
        return """You are scheduling {num_tasks} tasks with various deadlines.

Urgent (due today): {urgent_tasks}
High priority (due this week): {high_priority_tasks}
Medium priority (due next week): {medium_priority_tasks}
Low priority (no deadline): {low_priority_tasks}

Available time: {available_hours} hours
Fixed commitments: {fixed_blocks}

Create a schedule that:
1. Ensures all urgent tasks are completed today
2. Makes progress on high-priority items
3. Doesn't neglect important-but-not-urgent work
4. Includes buffer time for unexpected issues

Use time-blocking technique. Output as JSON."""

    @staticmethod
    def balanced_productivity() -> str:
        """Balanced approach for sustainable productivity"""
        return """Create a balanced schedule for {user_name} on {date}.

Tasks to schedule: {tasks}
Working hours: {work_start} to {work_end}
Fixed commitments: {fixed_blocks}

User preferences:
- Preferred focus duration: {focus_duration} minutes
- Break frequency: Every {break_frequency} minutes
- Energy pattern: {energy_pattern}

Create a schedule that balances:
- Focused work periods
- Collaborative time
- Regular breaks
- Task variety to prevent fatigue

Output as JSON schedule with reasoning."""

    @staticmethod
    def meeting_minimizer() -> str:
        """Consolidate and optimize meeting time"""
        return """Optimize {user_name}'s schedule with a focus on minimizing meeting overhead.

Meetings: {meetings}
Other tasks: {tasks}
Preferences: Max {max_meetings} meetings per day

Strategy:
1. Group meetings in afternoon (2pm-5pm) when possible
2. Leave mornings free for deep work
3. Add 10-minute buffers between meetings
4. Suggest meeting consolidation opportunities
5. Protect at least one meeting-free day per week

Output schedule as JSON with consolidation suggestions."""


class KirachTimePromptShell(PromptShell):
    """
    Extended PromptShell specifically for KirachTime scheduling strategies.
    Integrates scheduling logic with PromptPad's viral mechanics.
    """

    def __init__(
        self,
        creator_id: str,
        strategy: SchedulingStrategy,
        template: str = "",
        parent_id: Optional[str] = None
    ):
        super().__init__(creator_id, template, parent_id)

        self.strategy = strategy
        self.scheduling_metrics = {
            'schedules_generated': 0,
            'avg_completion_rate': 0.0,
            'avg_user_satisfaction': 0.0,
            'avg_schedule_adherence': 0.0,
        }

    def execute_scheduling(
        self,
        optimizer: OptimizationEngine,
        user_id: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute this scheduling strategy using the optimization engine.
        Tracks metrics for viral spread.
        """
        import time
        start_time = time.time()

        # Extract scheduling parameters from context
        tasks = context.get('tasks', [])
        date = context.get('date')
        preferences = context.get('preferences')

        # Generate schedule using this strategy
        schedule = optimizer.generate_schedule(
            user_id=user_id,
            tasks=tasks,
            date=date,
            strategy=self.strategy,
            preferences=preferences
        )

        execution_time = time.time() - start_time

        # Update metrics
        self.scheduling_metrics['schedules_generated'] += 1

        # Calculate execution metrics for PromptPad
        metrics = ExecutionMetrics(
            completion_time=execution_time,
            user_satisfaction=context.get('satisfaction', 0.8),  # Would come from user feedback
            objective_success=len(schedule) / len(tasks) if tasks else 1.0,
            cognitive_load=0.3,  # Scheduling should be low cognitive load
            interaction_depth=1
        )

        self.execution_history.append(metrics)
        self._update_effectiveness_score(metrics)
        self._update_viral_metrics(metrics)

        return {
            'schedule': [block.to_dict() for block in schedule],
            'strategy': self.strategy.to_dict(),
            'metrics': {
                'execution_time': execution_time,
                'blocks_created': len(schedule),
                'tasks_scheduled': len([b for b in schedule if b.task_id]),
                'effectiveness': self.effectiveness_score
            }
        }

    def fork_strategy(
        self,
        new_creator_id: str,
        strategy_modifications: Dict[str, Any]
    ) -> 'KirachTimePromptShell':
        """
        Create a remix of this scheduling strategy.
        Inherits effectiveness score and contributes to viral spread.
        """
        # Create new strategy based on this one
        new_strategy = SchedulingStrategy(
            name=strategy_modifications.get('name', f"{self.strategy.name} (Remix)"),
            description=strategy_modifications.get('description', self.strategy.description),
            strategy_type=self.strategy.strategy_type,
            parameters={**self.strategy.parameters, **strategy_modifications.get('parameters', {})},
            user_id=new_creator_id
        )

        # Create forked prompt shell
        child = KirachTimePromptShell(
            creator_id=new_creator_id,
            strategy=new_strategy,
            template=self._apply_modifications(strategy_modifications.get('template_mods')),
            parent_id=self.id
        )

        # Track fork in PromptPad
        self.children.append(child.id)
        self.remix_count += 1
        self.viral_coefficient = self.remix_count / max(self.usage_count, 1)

        # Inherit some reputation
        child.effectiveness_score = self.effectiveness_score * 0.9
        child.strategy.effectiveness_metrics = {
            k: v * 0.9 for k, v in self.strategy.effectiveness_metrics.items()
        }

        return child

    def update_from_feedback(
        self,
        schedule: List[ScheduleBlock],
        completed_tasks: List[Task],
        user_feedback: Dict[str, Any]
    ):
        """
        Update strategy effectiveness based on real-world results.
        This makes successful strategies trend higher.
        """
        # Calculate actual effectiveness
        scheduled_count = len([b for b in schedule if b.task_id])
        completed_count = len(completed_tasks)
        completion_rate = completed_count / scheduled_count if scheduled_count > 0 else 0

        # Update scheduling metrics
        alpha = 0.2  # Learning rate
        self.scheduling_metrics['avg_completion_rate'] = (
            alpha * completion_rate +
            (1 - alpha) * self.scheduling_metrics['avg_completion_rate']
        )

        user_satisfaction = user_feedback.get('satisfaction', 0.5)
        self.scheduling_metrics['avg_user_satisfaction'] = (
            alpha * user_satisfaction +
            (1 - alpha) * self.scheduling_metrics['avg_user_satisfaction']
        )

        adherence_rate = user_feedback.get('adherence', 0.5)
        self.scheduling_metrics['avg_schedule_adherence'] = (
            alpha * adherence_rate +
            (1 - alpha) * self.scheduling_metrics['avg_schedule_adherence']
        )

        # Update strategy effectiveness
        self.strategy.effectiveness_metrics = {
            'completion_rate': self.scheduling_metrics['avg_completion_rate'],
            'user_satisfaction': self.scheduling_metrics['avg_user_satisfaction'],
            'schedule_adherence': self.scheduling_metrics['avg_schedule_adherence'],
        }

        # Update trending score if performing well
        overall_effectiveness = self.strategy.calculate_effectiveness()
        if overall_effectiveness > 0.75:
            self.trending_score += 0.15
        elif overall_effectiveness < 0.5:
            self.trending_score -= 0.1

    def to_dict(self) -> Dict[str, Any]:
        """Serialize including scheduling-specific data"""
        base_dict = super().to_dict()
        base_dict['strategy'] = self.strategy.to_dict()
        base_dict['scheduling_metrics'] = self.scheduling_metrics
        return base_dict

    @classmethod
    def create_from_template(
        cls,
        creator_id: str,
        template_name: str,
        custom_params: Optional[Dict[str, Any]] = None
    ) -> 'KirachTimePromptShell':
        """
        Create a new scheduling strategy from a predefined template.
        Convenient way to start with proven strategies.
        """
        templates = {
            'deep_work': {
                'name': 'Deep Work Optimizer',
                'type': 'time_blocking',
                'template': SchedulingPromptTemplate.deep_work_optimizer(),
                'params': {
                    'deep_work_duration': 90,
                    'buffer_minutes': 15,
                    'deep_work_hours': ['09:00-12:00'],
                }
            },
            'energy_based': {
                'name': 'Energy-Based Planner',
                'type': 'energy_based',
                'template': SchedulingPromptTemplate.energy_based_planner(),
                'params': {
                    'focus_duration': 90,
                    'break_frequency': 25,
                }
            },
            'deadline_driven': {
                'name': 'Deadline Defender',
                'type': 'deadline_driven',
                'template': SchedulingPromptTemplate.deadline_defender(),
                'params': {
                    'buffer_percentage': 0.2,
                }
            },
            'balanced': {
                'name': 'Balanced Productivity',
                'type': 'balanced',
                'template': SchedulingPromptTemplate.balanced_productivity(),
                'params': {
                    'focus_duration': 60,
                    'break_frequency': 30,
                    'max_meetings_per_day': 4,
                }
            },
            'meeting_minimizer': {
                'name': 'Meeting Minimizer',
                'type': 'time_blocking',
                'template': SchedulingPromptTemplate.meeting_minimizer(),
                'params': {
                    'max_meetings': 3,
                    'meeting_block_start': '14:00',
                }
            }
        }

        if template_name not in templates:
            raise ValueError(f"Unknown template: {template_name}")

        tmpl = templates[template_name]

        # Merge custom params with template defaults
        params = {**tmpl['params'], **(custom_params or {})}

        strategy = SchedulingStrategy(
            name=tmpl['name'],
            description=f"Automatically created from {template_name} template",
            strategy_type=tmpl['type'],
            parameters=params,
            user_id=creator_id
        )

        return cls(
            creator_id=creator_id,
            strategy=strategy,
            template=tmpl['template']
        )


# Example usage demonstrating viral mechanics
if __name__ == "__main__":
    print("KirachTime + PromptPad Integration Demo\n")
    print("=" * 50)

    # Creator makes original scheduling strategy
    original = KirachTimePromptShell.create_from_template(
        creator_id="creator_alice",
        template_name="deep_work"
    )

    print(f"\n1. Original Strategy Created:")
    print(f"   Name: {original.strategy.name}")
    print(f"   Type: {original.strategy.strategy_type}")
    print(f"   Effectiveness: {original.effectiveness_score:.2f}")

    # Simulate usage and feedback
    print(f"\n2. Strategy Being Used...")
    original.usage_count = 50
    original.scheduling_metrics['avg_completion_rate'] = 0.85
    original.scheduling_metrics['avg_user_satisfaction'] = 0.92
    original.effectiveness_score = 0.88

    print(f"   After 50 uses:")
    print(f"   - Completion rate: {original.scheduling_metrics['avg_completion_rate']:.2%}")
    print(f"   - Satisfaction: {original.scheduling_metrics['avg_user_satisfaction']:.2%}")
    print(f"   - Effectiveness: {original.effectiveness_score:.2f}")

    # Another user discovers and remixes it
    print(f"\n3. User Remixes Strategy...")
    remix = original.fork_strategy(
        new_creator_id="user_bob",
        strategy_modifications={
            'name': 'Deep Work + Exercise',
            'description': 'Deep work with mandatory exercise breaks',
            'parameters': {
                'exercise_break_duration': 15,
                'exercise_frequency': 120,  # Every 2 hours
            }
        }
    )

    print(f"   Remix created: {remix.strategy.name}")
    print(f"   Inherited effectiveness: {remix.effectiveness_score:.2f}")
    print(f"   Original now has {original.remix_count} remix(es)")

    # Remix goes viral
    print(f"\n4. Remix Goes Viral...")
    remix.usage_count = 150
    remix.remix_count = 45
    remix.viral_coefficient = remix.remix_count / remix.usage_count
    remix.effectiveness_score = 0.94  # Even better than original!

    print(f"   Remix statistics:")
    print(f"   - Usage: {remix.usage_count}")
    print(f"   - Further remixes: {remix.remix_count}")
    print(f"   - Viral coefficient: {remix.viral_coefficient:.3f}")
    print(f"   - Effectiveness: {remix.effectiveness_score:.2f}")

    # Original creator benefits
    print(f"\n5. Original Creator Earns Royalties...")
    royalty_rate = 0.1  # 10% of remix earnings
    remix_revenue = remix.usage_count * 0.10  # $0.10 per use
    creator_earnings = remix_revenue * royalty_rate

    print(f"   Remix generated: ${remix_revenue:.2f}")
    print(f"   Original creator receives: ${creator_earnings:.2f} (10% royalty)")

    print(f"\n6. Network Effect in Action:")
    print(f"   Total strategies in lineage: 2")
    print(f"   Total usage: {original.usage_count + remix.usage_count}")
    print(f"   Total remixes: {original.remix_count + remix.remix_count}")
    print(f"   Community learning from collective experience! 🚀")

    print("\n" + "=" * 50)
    print("This demonstrates how KirachTime leverages")
    print("PromptPad's viral mechanics for scheduling strategies!")
