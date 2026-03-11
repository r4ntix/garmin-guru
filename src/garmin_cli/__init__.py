"""Garmin CLI - Professional Garmin Connect data extraction."""

from garmin_cli.auth import AuthenticationError, GarminAuth, SessionExpiredError
from garmin_cli.cli.main import main
from garmin_cli.client import GarminClient

__version__ = "0.1.0"
__all__ = [
    "AuthenticationError",
    "GarminAuth",
    "GarminClient",
    "SessionExpiredError",
    "main",
]
