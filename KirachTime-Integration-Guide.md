# KirachTime Integration Guide

Complete guide to integrating KirachTime into your workflow and applications.

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [Core Components](#core-components)
3. [Basic Usage](#basic-usage)
4. [Advanced Features](#advanced-features)
5. [PromptPad Integration](#promptpad-integration)
6. [API Examples](#api-examples)
7. [Best Practices](#best-practices)

---

## Quick Start

### Installation

```bash
# Clone repository
git clone https://github.com/promptpad/promptpad.git
cd promptpad

# Install dependencies (in production, would have requirements.txt)
pip install -r requirements.txt

# Run tests
python -m pytest tests/kirachtime/
```

### Your First Schedule

```python
from core.kirachtime import (
    TaskProcessor,
    ScheduleManager,
    OptimizationEngine,
    Task,
    UserPreferences
)
from datetime import datetime

# 1. Initialize components
processor = TaskProcessor()
manager = ScheduleManager()
optimizer = OptimizationEngine(manager, processor)

# 2. Set up user preferences
user_id = "your_user_id"
prefs = UserPreferences(
    user_id=user_id,
    work_start_time="09:00",
    work_end_time="17:00",
    energy_pattern="morning_person",
    peak_hours=["09:00-12:00"]
)
manager.preferences[user_id] = prefs

# 3. Add tasks
tasks = [
    processor.parse_natural_language("Write report, 2h, high priority", user_id),
    processor.parse_natural_language("Review PRs, 45min", user_id),
    processor.parse_natural_language("Team meeting, 1h, today at 2pm", user_id),
]

# 4. Generate schedule
today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
schedule = optimizer.generate_schedule(
    user_id=user_id,
    tasks=tasks,
    date=today
)

# 5. View your schedule
for block in schedule:
    print(f"{block.start_time.strftime('%H:%M')} - "
          f"{block.end_time.strftime('%H:%M')}: "
          f"{block.task_title}")
```

**Output:**
```
09:00 - 11:00: Write report
11:00 - 11:15: Break
11:15 - 12:00: Review PRs
12:00 - 13:00: Lunch Break
14:00 - 15:00: Team meeting
```

---

## Core Components

### 1. TaskProcessor

**Purpose:** Parse and analyze tasks

```python
from core.kirachtime import TaskProcessor

processor = TaskProcessor()

# Natural language parsing
task = processor.parse_natural_language(
    text="Fix authentication bug, urgent, 2 hours, due today",
    user_id="user123"
)

print(task.title)                    # "Fix authentication bug"
print(task.priority)                 # TaskPriority.URGENT
print(task.estimated_duration)       # 120 (minutes)
print(task.deadline)                 # datetime for today 5pm
print(task.category)                 # "development"

# Prioritize multiple tasks
tasks = [task1, task2, task3]
sorted_tasks = processor.prioritize_tasks(tasks)

# Estimate duration if missing
duration = processor.estimate_duration(task)

# Detect dependencies
dependencies = processor.detect_dependencies(tasks)

# Batch similar tasks
batches = processor.batch_similar_tasks(tasks)
```

### 2. ScheduleManager

**Purpose:** Manage calendars and time slots

```python
from core.kirachtime import ScheduleManager, ScheduleBlock, BlockType
from datetime import datetime, timedelta

manager = ScheduleManager()

# Add a schedule block
block = ScheduleBlock(
    user_id="user123",
    start_time=datetime.now(),
    end_time=datetime.now() + timedelta(hours=1),
    task_title="Important Meeting",
    block_type=BlockType.MEETING,
    is_fixed=True  # Cannot be moved
)

success, error = manager.add_block(block)

# Find available time slots
available = manager.get_available_slots(
    user_id="user123",
    date=datetime.today(),
    duration_minutes=60
)

for start, end in available:
    print(f"Available: {start.strftime('%H:%M')} - {end.strftime('%H:%M')}")

# Find optimal slot for a task
optimal = manager.find_optimal_slot(
    user_id="user123",
    task=task,
    start_date=today,
    end_date=tomorrow,
    preferences=prefs
)

# Check for conflicts
conflicts = manager.find_conflicts(new_block, "user123")

# Get schedule metrics
metrics = manager.calculate_schedule_metrics("user123", today)
print(f"Utilization: {metrics['utilization_rate']:.1%}")
print(f"Meetings: {metrics['meeting_count']}")

# Detect overcommitment
status = manager.detect_overcommitment("user123", today)
if status['is_overcommitted']:
    for warning in status['warnings']:
        print(f"⚠️ {warning}")
    for rec in status['recommendations']:
        print(f"💡 {rec}")

# Export to iCal
ical_data = manager.export_to_ical("user123", start_date, end_date)
```

### 3. OptimizationEngine

**Purpose:** AI-powered schedule generation

```python
from core.kirachtime import OptimizationEngine, SchedulingStrategy

optimizer = OptimizationEngine(manager, processor)

# Generate schedule with default strategy
schedule = optimizer.generate_schedule(
    user_id="user123",
    tasks=tasks,
    date=today
)

# Use custom strategy
custom_strategy = SchedulingStrategy(
    name="My Strategy",
    strategy_type="balanced",
    parameters={
        'focus_block_duration': 90,
        'break_frequency': 25,
        'buffer_minutes': 10,
    }
)

schedule = optimizer.generate_schedule(
    user_id="user123",
    tasks=tasks,
    date=today,
    strategy=custom_strategy,
    preferences=prefs
)

# Optimize existing schedule
optimized = optimizer.optimize_existing_schedule(
    user_id="user123",
    date=today,
    strategy=custom_strategy
)

# Get improvement suggestions
suggestions = optimizer.suggest_improvements(
    user_id="user123",
    date=today,
    schedule=schedule
)

for suggestion in suggestions:
    print(f"[{suggestion['severity']}] {suggestion['message']}")

# Learn from feedback
optimizer.learn_from_feedback(
    strategy=custom_strategy,
    schedule=schedule,
    completed_tasks=completed,
    user_feedback={
        'satisfaction': 0.9,
        'adherence': 0.85,
        'productivity': 0.88
    }
)
```

---

## PromptPad Integration

### Using KirachTimePromptShell

```python
from core.kirachtime.integration import KirachTimePromptShell, SchedulingPromptTemplate

# Create from template
prompt_shell = KirachTimePromptShell.create_from_template(
    creator_id="user123",
    template_name="deep_work",
    custom_params={'deep_work_duration': 60}
)

# Execute scheduling with PromptPad tracking
result = prompt_shell.execute_scheduling(
    optimizer=optimizer,
    user_id="user123",
    context={
        'tasks': tasks,
        'date': today,
        'preferences': prefs
    }
)

schedule = result['schedule']
metrics = result['metrics']

print(f"Effectiveness: {metrics['effectiveness']}")
print(f"Generated {metrics['blocks_created']} blocks")

# View PromptPad metrics
print(f"Strategy used {prompt_shell.usage_count} times")
print(f"Effectiveness score: {prompt_shell.effectiveness_score:.2f}")
print(f"Viral coefficient: {prompt_shell.viral_coefficient:.3f}")

# Provide feedback (updates PromptPad metrics)
prompt_shell.update_from_feedback(
    schedule=schedule_blocks,
    completed_tasks=completed,
    user_feedback={'satisfaction': 0.9, 'adherence': 0.88}
)

# Fork/Remix strategy
my_remix = prompt_shell.fork_strategy(
    new_creator_id="user456",
    strategy_modifications={
        'name': 'Deep Work + Gym',
        'parameters': {'include_exercise': True}
    }
)

# Share publicly
prompt_shell.strategy.is_public = True
```

### Creating Custom Strategy Templates

```python
# Define your own prompt template
class MyCustomTemplate:
    @staticmethod
    def productivity_sprint():
        return """You are scheduling a productivity sprint day.

        Goal: Maximum output in {sprint_hours} hours

        Tasks: {tasks}
        Rules:
        - No meetings during sprint
        - {work_minutes} work / {break_minutes} break cycles
        - Single focus area only

        Create intense but sustainable schedule."""

# Create strategy from your template
my_strategy = SchedulingStrategy(
    name="Productivity Sprint",
    strategy_type="time_blocking",
    parameters={
        'sprint_hours': 4,
        'work_minutes': 50,
        'break_minutes': 10
    }
)

prompt_shell = KirachTimePromptShell(
    creator_id="user123",
    strategy=my_strategy,
    template=MyCustomTemplate.productivity_sprint()
)

# Use it
schedule = prompt_shell.execute_scheduling(...)

# Share with community
prompt_shell.strategy.is_public = True
```

---

## API Examples

### REST API Endpoints (Future)

```python
# These would be implemented in a FastAPI application

from fastapi import FastAPI
from core.kirachtime import *

app = FastAPI()

@app.post("/api/v1/tasks")
async def create_task(text: str, user_id: str):
    """Parse natural language task"""
    processor = TaskProcessor()
    task = processor.parse_natural_language(text, user_id)
    return task.to_dict()

@app.post("/api/v1/schedule/generate")
async def generate_schedule(
    user_id: str,
    date: str,
    task_ids: List[str],
    strategy_id: Optional[str] = None
):
    """Generate optimized schedule"""
    # Fetch tasks, user preferences, strategy
    # ...

    optimizer = OptimizationEngine(manager, processor)
    schedule = optimizer.generate_schedule(
        user_id=user_id,
        tasks=tasks,
        date=parse_date(date),
        strategy=strategy,
        preferences=prefs
    )

    return {
        'schedule': [block.to_dict() for block in schedule],
        'metrics': {...}
    }

@app.get("/api/v1/strategies/trending")
async def get_trending_strategies():
    """Get trending scheduling strategies"""
    # Query database for top strategies by viral metrics
    strategies = query_trending_strategies(limit=10)
    return strategies

@app.post("/api/v1/strategies/{id}/fork")
async def fork_strategy(id: str, user_id: str, modifications: dict):
    """Remix a strategy"""
    original = load_strategy(id)
    prompt_shell = KirachTimePromptShell(...)

    remix = prompt_shell.fork_strategy(user_id, modifications)
    return remix.to_dict()
```

---

## Best Practices

### 1. Task Input

**Good:**
```python
# Provide all information upfront
task = processor.parse_natural_language(
    "Write Q4 investor update, 3 hours, high priority, due Friday by noon"
)
```

**Better:**
```python
# Use explicit Task objects for important tasks
task = Task(
    user_id=user_id,
    title="Write Q4 investor update",
    description="Include metrics, highlights, and future plans",
    estimated_duration=180,
    priority=TaskPriority.HIGH,
    deadline=datetime(2025, 11, 10, 12, 0),
    category="strategic",
    energy_level_required=EnergyLevel.HIGH,
    flexibility="fixed"  # Must be done by deadline
)
```

### 2. User Preferences

**Essential:**
```python
# Always set accurate preferences
prefs = UserPreferences(
    user_id=user_id,
    work_start_time="09:00",  # Your actual start time
    work_end_time="17:00",    # Your actual end time
    energy_pattern="morning_person",  # Be honest!
    peak_hours=["09:00-11:00"],       # When are YOU most focused?
    break_frequency=25                # Realistic break needs
)
```

**Why:** Accurate preferences = better schedules = higher completion rates

### 3. Feedback Loop

**Critical:**
```python
# Always provide feedback at end of day
optimizer.learn_from_feedback(
    strategy=today_strategy,
    schedule=today_schedule,
    completed_tasks=what_you_actually_completed,
    user_feedback={
        'satisfaction': 0.8,   # Be honest
        'adherence': 0.75,     # Did you follow the schedule?
        'productivity': 0.85   # How productive did you feel?
    }
)
```

**Why:** KirachTime learns from your feedback and gets better over time

### 4. Strategy Selection

**Start simple:**
```python
# Week 1: Try default "Balanced Productivity"
balanced = KirachTimePromptShell.create_from_template(
    creator_id=user_id,
    template_name="balanced"
)

# Week 2: Experiment with "Deep Work"
deep_work = KirachTimePromptShell.create_from_template(
    creator_id=user_id,
    template_name="deep_work"
)

# Week 3: Remix what works
my_strategy = deep_work.fork_strategy(
    new_creator_id=user_id,
    strategy_modifications={
        'name': 'My Perfect Flow',
        'parameters': {'deep_work_duration': 75}  # Found my sweet spot
    }
)
```

### 5. Handling Changes

**Real life happens:**
```python
# Morning schedule made, then urgent task appears
urgent = processor.parse_natural_language(
    "Emergency: Fix production bug, 1 hour, URGENT"
)

# Re-optimize on the fly
new_schedule = optimizer.optimize_existing_schedule(
    user_id=user_id,
    date=today,
    strategy=current_strategy
)

# KirachTime automatically reshuffles
```

### 6. Progressive Enhancement

**Start minimal, add complexity gradually:**

```python
# Phase 1: Basic scheduling
schedule = optimizer.generate_schedule(user_id, tasks, today)

# Phase 2: Add preferences
manager.preferences[user_id] = prefs
schedule = optimizer.generate_schedule(user_id, tasks, today)

# Phase 3: Use strategies
schedule = optimizer.generate_schedule(user_id, tasks, today, strategy=strategy)

# Phase 4: Track and learn
optimizer.learn_from_feedback(...)

# Phase 5: Create custom strategies
my_strategy = ...
```

---

## Troubleshooting

### Common Issues

**Issue:** Schedule has conflicts
```python
# Check for conflicts before adding
conflicts = manager.find_conflicts(new_block, user_id)
if conflicts:
    print(f"Conflicts with: {[c.task_title for c in conflicts]}")
    # Either move the conflicting blocks or find another slot
```

**Issue:** Tasks not fitting in day
```python
# Check overcommitment
status = manager.detect_overcommitment(user_id, today)
if status['is_overcommitted']:
    # Spread tasks across multiple days
    # or reduce scope
    # or delegate
```

**Issue:** Poor schedule quality
```python
# Ensure preferences are set accurately
prefs = manager.preferences.get(user_id)
if not prefs:
    print("⚠️ No preferences set! Using defaults.")
    # Set preferences for better results

# Try different strategies
for template_name in ['deep_work', 'energy_based', 'balanced']:
    strategy = KirachTimePromptShell.create_from_template(user_id, template_name)
    schedule = strategy.execute_scheduling(...)
    # Test which works best
```

---

## Next Steps

1. **Read the Architecture:** [KirachTime-Architecture.md](KirachTime-Architecture.md)
2. **Try the Demo:** [KirachTime-Demo.md](KirachTime-Demo.md)
3. **Explore Templates:** [promptpad/prompts/kirachtime/](promptpad/prompts/kirachtime/)
4. **Join Community:** [Discord](https://discord.gg/promptpad)
5. **Contribute:** [CONTRIBUTING.md](CONTRIBUTING.md)

---

## Support

- **Documentation:** This file + Architecture + Demo
- **Issues:** [GitHub Issues](https://github.com/promptpad/promptpad/issues)
- **Discord:** #kirachtime channel
- **Email:** support@kirachtime.ai

---

**Built with ❤️ on PromptPad | Making time management intelligent and viral**
