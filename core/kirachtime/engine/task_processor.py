"""
TaskProcessor: Handles task intake, parsing, and prioritization
Converts natural language into structured tasks
"""

import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from ..models.task import Task, TaskPriority, EnergyLevel, TaskStatus


class TaskProcessor:
    """
    Process and analyze tasks.
    Extract metadata from natural language, estimate durations, prioritize.
    """

    def __init__(self):
        # Patterns for extracting information
        self.duration_patterns = [
            (r'(\d+)\s*h(?:our)?s?', lambda x: int(x) * 60),
            (r'(\d+)\s*m(?:in)?(?:ute)?s?', lambda x: int(x)),
            (r'(\d+\.5)\s*h(?:our)?s?', lambda x: int(float(x) * 60)),
        ]

        self.priority_keywords = {
            'urgent': TaskPriority.URGENT,
            'asap': TaskPriority.URGENT,
            'critical': TaskPriority.URGENT,
            'important': TaskPriority.HIGH,
            'high priority': TaskPriority.HIGH,
            'low priority': TaskPriority.LOW,
            'when possible': TaskPriority.LOW,
        }

        self.deadline_patterns = {
            'today': lambda: datetime.now().replace(hour=17, minute=0, second=0, microsecond=0),
            'tomorrow': lambda: (datetime.now() + timedelta(days=1)).replace(hour=17, minute=0, second=0, microsecond=0),
            'eod': lambda: datetime.now().replace(hour=17, minute=0, second=0, microsecond=0),  # End of day
            'this week': lambda: datetime.now() + timedelta(days=(4 - datetime.now().weekday())),  # Friday
            'next week': lambda: datetime.now() + timedelta(days=(7 + (4 - datetime.now().weekday()))),
        }

    def parse_natural_language(self, text: str, user_id: str = "") -> Task:
        """
        Parse natural language task description into structured Task.

        Examples:
        - "Review contract, needs 1 hour, due Friday"
        - "Call client - 30 minutes - urgent"
        - "Write blog post about AI, 2 hours, low priority"
        """
        task = Task(user_id=user_id)

        # Extract and clean title (everything before first comma or dash)
        title_match = re.split(r'[,\-–]', text, 1)
        task.title = title_match[0].strip()

        remainder = text[len(title_match[0]):] if len(title_match) > 1 else ""

        # Extract duration
        duration = self._extract_duration(remainder)
        if duration:
            task.estimated_duration = duration

        # Extract priority
        priority = self._extract_priority(text.lower())
        if priority:
            task.priority = priority

        # Extract deadline
        deadline = self._extract_deadline(remainder.lower())
        if deadline:
            task.deadline = deadline

        # Extract category from keywords
        task.category = self._infer_category(text.lower())

        # Estimate energy level based on keywords and duration
        task.energy_level_required = self._estimate_energy_level(text, duration)

        # Description is the original text
        task.description = text

        return task

    def _extract_duration(self, text: str) -> Optional[int]:
        """Extract duration in minutes from text"""
        for pattern, converter in self.duration_patterns:
            match = re.search(pattern, text.lower())
            if match:
                return converter(match.group(1))
        return None

    def _extract_priority(self, text: str) -> Optional[TaskPriority]:
        """Extract priority from text"""
        for keyword, priority in self.priority_keywords.items():
            if keyword in text:
                return priority
        return None

    def _extract_deadline(self, text: str) -> Optional[datetime]:
        """Extract deadline from text"""
        # Check for relative dates
        for keyword, date_func in self.deadline_patterns.items():
            if keyword in text:
                return date_func()

        # Check for specific dates (basic pattern)
        # Format: "due Nov 10", "by Friday", "deadline: 2025-11-15"
        date_match = re.search(r'(?:due|by|deadline:?)\s*(\w+\s+\d+|\d{4}-\d{2}-\d{2})', text)
        if date_match:
            # Simplified - in production would use dateutil.parser
            try:
                date_str = date_match.group(1)
                # Try ISO format
                if '-' in date_str:
                    return datetime.fromisoformat(date_str)
            except:
                pass

        return None

    def _infer_category(self, text: str) -> str:
        """Infer task category from content"""
        categories = {
            'meeting': ['meeting', 'call', 'chat', 'discussion', 'standup'],
            'development': ['code', 'bug', 'develop', 'implement', 'fix', 'programming'],
            'writing': ['write', 'blog', 'article', 'documentation', 'email', 'report'],
            'review': ['review', 'feedback', 'check', 'approve'],
            'planning': ['plan', 'strategy', 'roadmap', 'brainstorm'],
            'admin': ['email', 'expense', 'invoice', 'administrative'],
            'learning': ['learn', 'study', 'research', 'read', 'course'],
        }

        for category, keywords in categories.items():
            if any(keyword in text for keyword in keywords):
                return category

        return 'general'

    def _estimate_energy_level(self, text: str, duration: Optional[int]) -> EnergyLevel:
        """
        Estimate required energy/focus level.
        Based on keywords and task duration.
        """
        text_lower = text.lower()

        # High energy indicators
        high_energy_keywords = ['design', 'architecture', 'complex', 'critical', 'strategic', 'create', 'write']
        if any(keyword in text_lower for keyword in high_energy_keywords):
            return EnergyLevel.HIGH

        # Low energy indicators
        low_energy_keywords = ['email', 'admin', 'simple', 'quick', 'check', 'schedule']
        if any(keyword in text_lower for keyword in low_energy_keywords):
            return EnergyLevel.LOW

        # Duration-based heuristic
        if duration:
            if duration > 90:
                return EnergyLevel.HIGH
            elif duration < 30:
                return EnergyLevel.LOW

        return EnergyLevel.MEDIUM

    def prioritize_tasks(self, tasks: List[Task]) -> List[Task]:
        """
        Sort tasks by priority considering multiple factors:
        - Urgency (deadline proximity)
        - Priority level
        - Dependencies
        - Energy requirements
        """
        def task_score(task: Task) -> Tuple[float, int, int]:
            # Calculate urgency score
            urgency = task.calculate_urgency_score()

            # Priority as numeric
            priority_map = {
                TaskPriority.LOW: 1,
                TaskPriority.MEDIUM: 2,
                TaskPriority.HIGH: 3,
                TaskPriority.URGENT: 4,
            }
            priority_num = priority_map[task.priority]

            # Prefer tasks without dependencies (or completed dependencies)
            dependency_penalty = len(task.dependencies) * 10

            # Combined score (higher is more important)
            return (-urgency - dependency_penalty, -priority_num, task.created_at.timestamp())

        return sorted(tasks, key=task_score)

    def estimate_duration(self, task: Task) -> int:
        """
        Estimate task duration if not provided.
        Uses heuristics based on category and keywords.
        """
        if task.estimated_duration > 0:
            return task.estimated_duration

        # Category-based defaults (minutes)
        category_durations = {
            'meeting': 30,
            'development': 120,
            'writing': 60,
            'review': 30,
            'planning': 60,
            'admin': 15,
            'learning': 90,
            'general': 30,
        }

        base_duration = category_durations.get(task.category, 30)

        # Adjust based on keywords
        text = (task.title + " " + task.description).lower()
        if 'quick' in text or 'simple' in text:
            base_duration = max(15, base_duration // 2)
        elif 'complex' in text or 'detailed' in text:
            base_duration = base_duration * 2

        return base_duration

    def detect_dependencies(self, tasks: List[Task]) -> Dict[str, List[str]]:
        """
        Detect implicit dependencies between tasks.
        Simple keyword-based approach for MVP.
        """
        dependencies = {}

        for i, task in enumerate(tasks):
            deps = []
            task_lower = task.title.lower()

            # Look for explicit dependency keywords
            if 'after' in task_lower or 'once' in task_lower:
                # Try to find referenced task
                for j, other_task in enumerate(tasks):
                    if i != j and other_task.title.lower() in task_lower:
                        deps.append(other_task.id)

            # Check for implicit dependencies (e.g., "Review X" depends on "Write X")
            if task.category == 'review':
                for other_task in tasks:
                    if other_task.category in ['writing', 'development']:
                        # Check if same subject
                        task_words = set(task.title.lower().split())
                        other_words = set(other_task.title.lower().split())
                        if len(task_words & other_words) >= 2:  # At least 2 common words
                            deps.append(other_task.id)

            if deps:
                dependencies[task.id] = deps

        return dependencies

    def batch_similar_tasks(self, tasks: List[Task]) -> List[List[Task]]:
        """
        Group similar tasks for batching.
        Tasks in same category, location, or requiring same tools.
        """
        batches = {}

        for task in tasks:
            # Create batch key from category and location
            key = f"{task.category}:{task.location or 'any'}"

            if key not in batches:
                batches[key] = []

            batches[key].append(task)

        # Return batches with 2+ tasks
        return [batch for batch in batches.values() if len(batch) >= 2]

    def analyze_task_patterns(self, completed_tasks: List[Task]) -> Dict[str, Any]:
        """
        Analyze historical task data to learn patterns.
        Used to improve future estimates and recommendations.
        """
        if not completed_tasks:
            return {}

        patterns = {
            'average_duration_by_category': {},
            'completion_rate_by_priority': {},
            'typical_overrun_percentage': 0.0,
            'most_productive_times': [],
        }

        # Duration analysis by category
        category_durations = {}
        for task in completed_tasks:
            if task.actual_duration and task.category:
                if task.category not in category_durations:
                    category_durations[task.category] = []
                category_durations[task.category].append(task.actual_duration)

        for category, durations in category_durations.items():
            patterns['average_duration_by_category'][category] = sum(durations) / len(durations)

        # Overrun analysis
        overruns = []
        for task in completed_tasks:
            if task.actual_duration and task.estimated_duration:
                overrun = (task.actual_duration - task.estimated_duration) / task.estimated_duration
                overruns.append(overrun)

        if overruns:
            patterns['typical_overrun_percentage'] = sum(overruns) / len(overruns)

        return patterns


# Example usage
if __name__ == "__main__":
    processor = TaskProcessor()

    # Test parsing
    test_inputs = [
        "Review contract, needs 1 hour, due Friday",
        "Call client - 30 minutes - urgent",
        "Write blog post about AI, 2 hours, low priority",
        "Quick email to team, 10 min, today",
        "Complex architecture design, 3 hours, high priority, due next week",
    ]

    print("Task Processing Examples:\n")
    for text in test_inputs:
        task = processor.parse_natural_language(text, user_id="test_user")
        print(f"Input: {text}")
        print(f"  → Title: {task.title}")
        print(f"  → Duration: {task.estimated_duration} min")
        print(f"  → Priority: {task.priority.value}")
        print(f"  → Category: {task.category}")
        print(f"  → Energy: {task.energy_level_required.value}")
        if task.deadline:
            print(f"  → Deadline: {task.deadline.strftime('%Y-%m-%d %H:%M')}")
        print()
