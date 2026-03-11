"""Utility functions for Garmin CLI."""

import argparse
import json
import sys
from collections.abc import Callable
from datetime import date
from functools import wraps
from typing import Any, TypeVar

T = TypeVar("T")


def parse_date(date_str: str) -> date:
    """Parse date string in YYYY-MM-DD format."""
    try:
        return date.fromisoformat(date_str)
    except ValueError as err:
        raise argparse.ArgumentTypeError(f"Invalid date format: {date_str}. Use YYYY-MM-DD.") from err


def get_target_date(args_date: date | None) -> date:
    """Get target date from args, defaulting to today if not provided."""
    return args_date if args_date else date.today()


def add_date_json_args(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """
    Add common --date and --json arguments to a parser.

    Args:
        parser: Argument parser to add arguments to

    Returns:
        The same parser for chaining
    """
    parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    return parser


def print_no_data(data_type: str, device_hint: str | None = None) -> None:
    """
    Print a standardized "no data" message.

    Args:
        data_type: Type of data (e.g., "blood pressure", "SpO2")
        device_hint: Optional hint about required device
    """
    print(f"No {data_type} data available for this date.")
    if device_hint:
        print(f"({device_hint})")


def handle_command_errors(func: Callable[..., T]) -> Callable[..., T]:
    """Decorator to handle command errors consistently."""

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> T:  # noqa: ANN401
        try:
            return func(*args, **kwargs)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    return wrapper


def print_json(data: Any, pretty: bool = True) -> None:  # noqa: ANN401
    """Print data as JSON."""
    if pretty:
        print(json.dumps(data, indent=2, default=str))
    else:
        print(json.dumps(data, default=str))


def format_duration(seconds: int | None) -> str:
    """Format duration in seconds to human readable string."""
    if seconds is None:
        return "N/A"
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    if hours > 0:
        return f"{hours}h {minutes}m"
    if minutes > 0:
        return f"{minutes}m"
    return "0m"


def format_distance(meters: int | float | None) -> str:
    """Format distance in meters to kilometers."""
    if meters is None:
        return "N/A"
    return f"{meters / 1000:.2f} km"


def format_temperature(celsius: float | None) -> str:
    """Format temperature in Celsius."""
    if celsius is None:
        return "N/A"
    return f"{celsius:.1f}°C"


def get_total_sleep_seconds(sleep_data: dict) -> int:
    """
    Calculate total sleep seconds from sleep data.

    Args:
        sleep_data: Sleep data dictionary

    Returns:
        Total sleep seconds
    """
    sleep_dto = sleep_data.get("daily_sleep_dto", sleep_data)
    return (
        sleep_dto.get("deep_sleep_seconds", 0)
        + sleep_dto.get("light_sleep_seconds", 0)
        + sleep_dto.get("rem_sleep_seconds", 0)
    )


def flatten_dict(data: dict, prefix: str = "") -> dict:
    """
    Flatten nested dictionary to key.subkey format.

    Args:
        data: Dictionary to flatten
        prefix: Key prefix for nested keys

    Returns:
        Flattened dictionary with dot-notation keys
    """
    result = {}
    for key, value in data.items():
        full_key = f"{prefix}.{key}" if prefix else key
        if value is None:
            continue
        elif isinstance(value, dict):
            result.update(flatten_dict(value, full_key))
        elif isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, dict):
                    result.update(flatten_dict(item, f"{full_key}[{i}]"))
                elif item is not None:
                    result[f"{full_key}[{i}]"] = item
        else:
            result[full_key] = value
    return result


def print_output(data: dict) -> None:
    """
    Print data in agent-friendly key: value format.

    Args:
        data: Dictionary to print
    """
    flat = flatten_dict(data)
    for key, value in sorted(flat.items()):
        print(f"{key}: {value}")
