"""Main entry point for Garmin CLI."""

import argparse
import sys

from .commands import (
    ActivityCommand,
    HealthCommand,
    PerformanceCommand,
    SystemCommand,
    TrainingCommand,
)


def main() -> None:
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        prog="garmin-cli",
        description="Garmin Connect data extraction tool",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Register command groups
    commands = [
        ActivityCommand(),
        HealthCommand(),
        PerformanceCommand(),
        TrainingCommand(),
    ]

    for cmd in commands:
        cmd_parser = subparsers.add_parser(cmd.name, help=cmd.help)
        cmd_subparsers = cmd_parser.add_subparsers(dest="subcommand")
        cmd.register_subcommands(cmd_subparsers)

    # Register system commands at top level (login, status, export, version)
    system_cmd = SystemCommand()
    system_cmd.register_subcommands(subparsers)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Handle system commands directly
    if hasattr(args, "func"):
        args.func(args)
    else:
        # For command groups without subcommand
        if args.command in ["activity", "health", "performance", "training"]:
            parser.parse_args([args.command, "--help"])
        else:
            parser.print_help()
            sys.exit(1)


if __name__ == "__main__":
    main()
