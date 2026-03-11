"""Training commands: courses, coaches, events, routes, pace-pro, power, segments, jetlag."""

import argparse

from ...cli.utils import handle_command_errors, print_json
from .base import Command

# Feature definitions for stub commands
STUB_FEATURES = {
    "courses": (
        "Training Courses",
        "Training courses retrieval requires additional API implementation.",
        "This feature connects to Garmin's course library.",
    ),
    "coaches": (
        "Garmin Coaches",
        "Garmin Coaches integration requires additional API implementation.",
        "This feature connects to Garmin's coaching platform.",
    ),
    "events": (
        "Races and Events",
        "Events retrieval requires additional API implementation.",
        "This feature connects to Garmin's events platform.",
    ),
    "routes": (
        "Routes",
        "Routes retrieval requires additional API implementation.",
        "This feature connects to Garmin's route library.",
    ),
    "pace-pro": (
        "PacePro Pacing Strategies",
        "PacePro strategies require additional API implementation.",
        "This feature provides adaptive pacing guidance.",
    ),
    "power": (
        "Power Guidance",
        "Power guidance requires additional API implementation.",
        "This feature provides training power zone recommendations.",
    ),
    "segments": (
        "Segments",
        "Segments retrieval requires additional API implementation.",
        "This feature connects to Garmin's segments library.",
    ),
    "jetlag": (
        "Jetlag Advisor",
        "Jetlag Advisor requires additional API implementation.",
        "This feature provides travel and sleep adjustment recommendations.",
    ),
}


class TrainingCommand(Command):
    """Training and planning commands."""

    @property
    def name(self) -> str:
        """Return the command name."""
        return "training"

    @property
    def help(self) -> str:
        """Return the command help text."""
        return "Training and planning"

    def register_subcommands(self, parser: argparse._SubParsersAction) -> None:
        """Register training subcommands."""
        # courses command
        courses_parser = parser.add_parser("courses", help="Training courses")
        courses_parser.add_argument("--limit", type=int, default=10, help="Number of courses")
        courses_parser.add_argument("--json", action="store_true", help="Output as JSON")
        courses_parser.set_defaults(func=self._courses)

        # coaches command
        coaches_parser = parser.add_parser("coaches", help="Garmin coaches")
        coaches_parser.add_argument("--json", action="store_true", help="Output as JSON")
        coaches_parser.set_defaults(func=self._coaches)

        # events command
        events_parser = parser.add_parser("events", help="Races and events")
        events_parser.add_argument("--json", action="store_true", help="Output as JSON")
        events_parser.set_defaults(func=self._events)

        # routes command
        routes_parser = parser.add_parser("routes", help="Routes")
        routes_parser.add_argument("--limit", type=int, default=10, help="Number of routes")
        routes_parser.add_argument("--json", action="store_true", help="Output as JSON")
        routes_parser.set_defaults(func=self._routes)

        # pace-pro command
        pace_pro_parser = parser.add_parser("pace-pro", help="PacePro pacing strategies")
        pace_pro_parser.add_argument("--json", action="store_true", help="Output as JSON")
        pace_pro_parser.set_defaults(func=self._pace_pro)

        # power command
        power_parser = parser.add_parser("power", help="Power guidance")
        power_parser.add_argument("--json", action="store_true", help="Output as JSON")
        power_parser.set_defaults(func=self._power)

        # segments command
        segments_parser = parser.add_parser("segments", help="Segments")
        segments_parser.add_argument("--limit", type=int, default=10, help="Number of segments")
        segments_parser.add_argument("--json", action="store_true", help="Output as JSON")
        segments_parser.set_defaults(func=self._segments)

        # jetlag command
        jetlag_parser = parser.add_parser("jetlag", help="Jetlag advisor")
        jetlag_parser.add_argument("--json", action="store_true", help="Output as JSON")
        jetlag_parser.set_defaults(func=self._jetlag)

    def _print_stub(self, feature_key: str, as_json: bool) -> None:
        """Print stub message for unimplemented features."""
        title, line1, line2 = STUB_FEATURES[feature_key]
        print(f"\n=== {title} ===\n")
        print(line1)
        print(line2)
        if as_json:
            print_json({})

    @handle_command_errors
    def _courses(self, args: argparse.Namespace) -> None:
        """Handle courses command."""
        self._print_stub("courses", args.json)

    @handle_command_errors
    def _coaches(self, args: argparse.Namespace) -> None:
        """Handle coaches command."""
        self._print_stub("coaches", args.json)

    @handle_command_errors
    def _events(self, args: argparse.Namespace) -> None:
        """Handle events command."""
        self._print_stub("events", args.json)

    @handle_command_errors
    def _routes(self, args: argparse.Namespace) -> None:
        """Handle routes command."""
        self._print_stub("routes", args.json)

    @handle_command_errors
    def _pace_pro(self, args: argparse.Namespace) -> None:
        """Handle PacePro command."""
        self._print_stub("pace-pro", args.json)

    @handle_command_errors
    def _power(self, args: argparse.Namespace) -> None:
        """Handle power guidance command."""
        self._print_stub("power", args.json)

    @handle_command_errors
    def _segments(self, args: argparse.Namespace) -> None:
        """Handle segments command."""
        self._print_stub("segments", args.json)

    @handle_command_errors
    def _jetlag(self, args: argparse.Namespace) -> None:
        """Handle jetlag command."""
        self._print_stub("jetlag", args.json)
