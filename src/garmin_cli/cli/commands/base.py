"""Base class for CLI commands."""

import argparse
from abc import ABC, abstractmethod


class Command(ABC):
    """Base class for command groups."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Command group name (e.g., 'activity', 'health')."""

    @property
    def help(self) -> str:
        """Help text for the command group."""
        return ""

    @abstractmethod
    def register_subcommands(self, parser: argparse._SubParsersAction) -> None:
        """Register subcommands for this command group."""
