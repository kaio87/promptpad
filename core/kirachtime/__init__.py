"""
KirachTime - AI-Powered Time Management & Scheduling
Integrated with PromptPad's viral prompt mechanics
"""

from .models.task import Task, ScheduleBlock, SchedulingStrategy, UserPreferences
from .engine.schedule_manager import ScheduleManager
from .engine.task_processor import TaskProcessor
from .engine.optimization_engine import OptimizationEngine
from .integration.promptpad_bridge import KirachTimePromptShell

__version__ = "1.0.0"
__author__ = "KirachTime Team"

__all__ = [
    "Task",
    "ScheduleBlock",
    "SchedulingStrategy",
    "UserPreferences",
    "ScheduleManager",
    "TaskProcessor",
    "OptimizationEngine",
    "KirachTimePromptShell",
]
