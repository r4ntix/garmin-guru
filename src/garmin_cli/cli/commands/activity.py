"""Activity commands: list, detail, steps, floors, intensity."""

import argparse
from typing import Any

from ...cli.utils import (
    add_date_json_args,
    get_target_date,
    handle_command_errors,
    parse_date,
    print_json,
    print_output,
)
from ...client import GarminClient
from .base import Command


class ActivityCommand(Command):
    """Activity management commands."""

    @property
    def name(self) -> str:
        """Return the command name."""
        return "activity"

    @property
    def help(self) -> str:
        """Return the command help text."""
        return "Activity management"

    def register_subcommands(self, parser: argparse._SubParsersAction) -> None:
        """Register activity subcommands."""
        # list command
        list_parser = parser.add_parser("list", help="List recent activities")
        list_parser.add_argument("--limit", type=int, default=10, help="Number of activities")
        list_parser.add_argument("--date", type=parse_date, help="Filter by date")
        list_parser.add_argument("--json", action="store_true", help="Output as JSON")
        list_parser.set_defaults(func=self._list)

        # detail command
        detail_parser = parser.add_parser("detail", help="Get activity detail")
        detail_parser.add_argument("activity_id", nargs="?", type=int, help="Activity ID")
        detail_parser.add_argument("--laps", action="store_true", help="Include lap data")
        detail_parser.add_argument("--json", action="store_true", help="Output as JSON")
        detail_parser.set_defaults(func=self._detail)

        # steps command
        steps_parser = parser.add_parser("steps", help="Step statistics")
        add_date_json_args(steps_parser).set_defaults(func=self._steps)

        # floors command
        floors_parser = parser.add_parser("floors", help="Floor climbing records")
        add_date_json_args(floors_parser).set_defaults(func=self._floors)

        # intensity command
        intensity_parser = parser.add_parser("intensity", help="Intensity minutes tracking")
        add_date_json_args(intensity_parser).set_defaults(func=self._intensity)

    @handle_command_errors
    def _list(self, args: argparse.Namespace) -> None:
        """Handle activity list command."""
        client = GarminClient()

        if args.date:
            activities = client.get_activities(
                start_date=args.date,
                end_date=args.date,
                limit=args.limit,
            )
        else:
            activities = client.get_recent_activities(limit=args.limit)

        if args.json:
            print_json(activities)
        else:
            if not activities:
                print("No activities found.")
                return

            output: dict[str, Any] = {}
            for i, activity in enumerate(activities):
                prefix = f"activity[{i}]"

                if activity.get("activity_id") is not None:
                    output[f"{prefix}.id"] = activity["activity_id"]
                if activity.get("activity_name") is not None:
                    output[f"{prefix}.name"] = activity["activity_name"]

                # Activity type
                activity_type = _get_activity_type(activity)
                if activity_type != "Unknown":
                    output[f"{prefix}.type"] = activity_type

                if activity.get("start_time_gmt") is not None:
                    output[f"{prefix}.start_time"] = activity["start_time_gmt"]
                if activity.get("distance") is not None:
                    output[f"{prefix}.distance_meters"] = activity["distance"]
                if activity.get("duration") is not None:
                    output[f"{prefix}.duration_sec"] = activity["duration"]
                if activity.get("calories") is not None:
                    output[f"{prefix}.calories"] = activity["calories"]
                if activity.get("average_hr") is not None:
                    output[f"{prefix}.avg_hr"] = activity["average_hr"]

            print_output(output)

    @handle_command_errors
    def _detail(self, args: argparse.Namespace) -> None:
        """Handle activity detail command."""
        client = GarminClient()

        if args.activity_id:
            activity_id = args.activity_id
        else:
            recent = client.get_recent_activities(limit=1)
            if not recent:
                print("No activities found.")
                return
            activity_id = int(recent[0].get("activity_id", 0))
            print(f"Getting latest activity (ID: {activity_id})...\n")

        data = client.get_activity(activity_id)

        laps_data = client.get_activity_splits(activity_id) if args.laps else {}

        if args.json:
            if args.laps:
                data["laps"] = laps_data.get("lap_dtos", [])
                data["events"] = laps_data.get("event_dtos", [])
            print_json(data)
        else:
            # Get values from summary if top-level values are None
            summary = data.get("summary", {})
            output: dict[str, Any] = {"activity_id": activity_id}

            if data.get("activity_name") is not None:
                output["name"] = data["activity_name"]

            # Activity type
            activity_type = _get_activity_type(data)
            if activity_type != "Unknown":
                output["type"] = activity_type

            # Distance from summary
            distance = data.get("distance") or summary.get("distance")
            if distance is not None:
                output["distance_meters"] = distance

            # Duration from summary
            duration = data.get("duration") or summary.get("duration")
            if duration is not None:
                output["duration_sec"] = duration

            # Avg HR from summary
            avg_hr = data.get("average_hr") or summary.get("average_hr")
            if avg_hr is not None:
                output["avg_hr"] = avg_hr

            # Calories from summary
            calories = data.get("calories") or summary.get("calories")
            if calories is not None:
                output["calories"] = calories

            # Laps
            if args.laps:
                for i, lap in enumerate(laps_data.get("lap_dtos", [])[:5]):
                    prefix = f"lap[{i}]"
                    if lap.get("lap_index") is not None:
                        output[f"{prefix}.index"] = lap["lap_index"]
                    if lap.get("distance") is not None:
                        output[f"{prefix}.distance_meters"] = lap["distance"]
                    if lap.get("duration") is not None:
                        output[f"{prefix}.duration_sec"] = lap["duration"]

            print_output(output)

    @handle_command_errors
    def _steps(self, args: argparse.Namespace) -> None:
        """Handle steps command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data = client.get_steps(target_date)

        if args.json:
            print_json(data)
        else:
            output = {"date": str(target_date)}
            if data.get("total_steps") is not None:
                output["steps"] = data["total_steps"]
            if data.get("total_distance") is not None:
                output["distance_meters"] = data["total_distance"]
            if data.get("step_goal") is not None:
                output["step_goal"] = data["step_goal"]
            print_output(output)

    @handle_command_errors
    def _floors(self, args: argparse.Namespace) -> None:
        """Handle floors command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        # Get daily summary which includes floors data
        data = client.get_daily_summary(target_date)

        if args.json:
            print_json(data)
        else:
            output = {"date": str(target_date)}
            if data.get("floors_ascended") is not None:
                output["floors_climbed"] = data["floors_ascended"]
            if data.get("floors_descended") is not None:
                output["floors_descended"] = data["floors_descended"]
            print_output(output)

    @handle_command_errors
    def _intensity(self, args: argparse.Namespace) -> None:
        """Handle intensity command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data = client.get_intensity_minutes(target_date)

        if args.json:
            print_json(data)
        else:
            output = {"date": str(target_date)}
            if data.get("moderate_value") is not None:
                output["moderate_min"] = data["moderate_value"]
            if data.get("vigorous_value") is not None:
                output["vigorous_min"] = data["vigorous_value"]
            if data.get("weekly_goal") is not None:
                output["weekly_goal_min"] = data["weekly_goal"]
            print_output(output)


def _get_activity_type(activity: dict) -> str:
    """Extract activity type from activity data."""
    activity_type = activity.get("activity_type")
    if isinstance(activity_type, dict):
        return activity_type.get("type_key", "Unknown")
    return activity_type or "Unknown"
