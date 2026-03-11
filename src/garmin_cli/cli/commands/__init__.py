"""Command modules for Garmin CLI."""

from .activity import ActivityCommand
from .base import Command
from .health import HealthCommand
from .performance import PerformanceCommand
from .system import SystemCommand
from .training import TrainingCommand

__all__ = [
    "ActivityCommand",
    "Command",
    "HealthCommand",
    "PerformanceCommand",
    "SystemCommand",
    "TrainingCommand",
]
