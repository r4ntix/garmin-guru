"""Performance commands: status, readiness, hrv, race-predict, vo2max, running-economy, training-effect, power-curve, ftp, css, running-tolerance, lactate-threshold, endurance-score, climb-score, hrv-stress."""

import argparse
import sys
from datetime import date

from ...cli.utils import parse_date, print_json, print_output
from ...client import GarminClient
from .base import Command


def _get_user_data(settings: dict) -> dict:
    """Extract normalized user data from user settings."""
    user_data = settings.get("user_data")
    return user_data if isinstance(user_data, dict) else {}


class PerformanceCommand(Command):
    """Performance statistics commands."""

    @property
    def name(self) -> str:
        """Return the command name."""
        return "performance"

    @property
    def help(self) -> str:
        """Return the command help text."""
        return "Performance statistics"

    def register_subcommands(self, parser: argparse._SubParsersAction) -> None:
        """Register performance subcommands."""
        # status command
        status_parser = parser.add_parser("status", help="Training status")
        status_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        status_parser.add_argument("--json", action="store_true", help="Output as JSON")
        status_parser.set_defaults(func=self._status)

        # readiness command
        readiness_parser = parser.add_parser("readiness", help="Training readiness")
        readiness_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        readiness_parser.add_argument("--json", action="store_true", help="Output as JSON")
        readiness_parser.set_defaults(func=self._readiness)

        # hrv command
        hrv_parser = parser.add_parser("hrv", help="HRV status")
        hrv_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        hrv_parser.add_argument("--json", action="store_true", help="Output as JSON")
        hrv_parser.add_argument("--readings", action="store_true", help="Show individual readings")
        hrv_parser.set_defaults(func=self._hrv)

        # race-predict command
        race_predict_parser = parser.add_parser("race-predict", help="Race predictions")
        race_predict_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        race_predict_parser.add_argument("--json", action="store_true", help="Output as JSON")
        race_predict_parser.set_defaults(func=self._race_predict)

        # vo2max command
        vo2max_parser = parser.add_parser("vo2max", help="VO2 Max (maximum oxygen uptake)")
        vo2max_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        vo2max_parser.add_argument("--json", action="store_true", help="Output as JSON")
        vo2max_parser.set_defaults(func=self._vo2max)

        # running-economy command
        economy_parser = parser.add_parser("running-economy", help="Running economy metrics")
        economy_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        economy_parser.add_argument("--json", action="store_true", help="Output as JSON")
        economy_parser.set_defaults(func=self._running_economy)

        # training-effect command
        effect_parser = parser.add_parser("training-effect", help="Training effect analysis")
        effect_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        effect_parser.add_argument("--json", action="store_true", help="Output as JSON")
        effect_parser.set_defaults(func=self._training_effect)

        # power-curve command
        power_parser = parser.add_parser("power-curve", help="Power curve analysis")
        power_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        power_parser.add_argument("--json", action="store_true", help="Output as JSON")
        power_parser.set_defaults(func=self._power_curve)

        # ftp command
        ftp_parser = parser.add_parser("ftp", help="Functional Threshold Power")
        ftp_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        ftp_parser.add_argument("--json", action="store_true", help="Output as JSON")
        ftp_parser.set_defaults(func=self._ftp)

        # css command
        css_parser = parser.add_parser("css", help="Critical Swim Speed")
        css_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        css_parser.add_argument("--json", action="store_true", help="Output as JSON")
        css_parser.set_defaults(func=self._css)

        # running-tolerance command
        tolerance_parser = parser.add_parser("running-tolerance", help="Running tolerance")
        tolerance_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        tolerance_parser.add_argument("--json", action="store_true", help="Output as JSON")
        tolerance_parser.set_defaults(func=self._running_tolerance)

        # lactate-threshold command
        threshold_parser = parser.add_parser("lactate-threshold", help="Lactate threshold")
        threshold_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        threshold_parser.add_argument("--json", action="store_true", help="Output as JSON")
        threshold_parser.set_defaults(func=self._lactate_threshold)

        # endurance-score command
        endurance_parser = parser.add_parser("endurance-score", help="Endurance score")
        endurance_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        endurance_parser.add_argument("--json", action="store_true", help="Output as JSON")
        endurance_parser.set_defaults(func=self._endurance_score)

        # climb-score command
        climb_parser = parser.add_parser("climb-score", help="Climb score")
        climb_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        climb_parser.add_argument("--json", action="store_true", help="Output as JSON")
        climb_parser.set_defaults(func=self._climb_score)

        # hrv-stress command
        hrv_stress_parser = parser.add_parser("hrv-stress", help="HRV stress analysis")
        hrv_stress_parser.add_argument("--date", type=parse_date, help="Date (YYYY-MM-DD)")
        hrv_stress_parser.add_argument("--json", action="store_true", help="Output as JSON")
        hrv_stress_parser.set_defaults(func=self._hrv_stress)

    def _status(self, args: argparse.Namespace) -> None:
        """Handle training status command."""
        client = GarminClient()

        target_date = args.date if args.date else date.today()

        try:
            # Training status can be derived from training readiness or activity data
            data = client.get_training_readiness(target_date)

            if args.json:
                print_json({"training_status": data, "date": target_date.isoformat()})
            else:
                output = {"date": str(target_date)}

                if data:
                    for i, entry in enumerate(data):
                        prefix = f"entry[{i}]"
                        if entry.get("score") is not None:
                            output[f"{prefix}.score"] = entry["score"]
                        if entry.get("level") is not None:
                            output[f"{prefix}.level"] = entry["level"]
                        if entry.get("feedback_long") is not None:
                            output[f"{prefix}.feedback"] = entry["feedback_long"]
                else:
                    print("No training status data available.")
                    print("(May require compatible Garmin device with training status feature)")
                    return

                print_output(output)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _readiness(self, args: argparse.Namespace) -> None:
        """Handle training readiness command."""
        client = GarminClient()

        target_date = args.date if args.date else date.today()

        try:
            data = client.get_training_readiness(target_date)

            if args.json:
                print_json(data)
            else:
                if not data:
                    print("No training readiness data available for this date.")
                    print("(May require compatible Garmin device)")
                    return

                output = {"date": str(target_date)}

                for i, entry in enumerate(data):
                    prefix = f"entry[{i}]"

                    if entry.get("score") is not None:
                        output[f"{prefix}.score"] = entry["score"]
                    if entry.get("level") is not None:
                        output[f"{prefix}.level"] = entry["level"]
                    if entry.get("sleep_score") is not None:
                        output[f"{prefix}.sleep_score"] = entry["sleep_score"]
                    if entry.get("recovery_time") is not None:
                        output[f"{prefix}.recovery_time_min"] = entry["recovery_time"]
                    if entry.get("hrv_weekly_average") is not None:
                        output[f"{prefix}.hrv_weekly_avg_ms"] = entry["hrv_weekly_average"]

                    # Factors
                    if entry.get("acwr_factor_percent") is not None:
                        output[f"{prefix}.factor[0].name"] = "ACWR"
                        output[f"{prefix}.factor[0].value"] = entry["acwr_factor_percent"]
                    if entry.get("hrv_factor_percent") is not None:
                        output[f"{prefix}.factor[1].name"] = "HRV"
                        output[f"{prefix}.factor[1].value"] = entry["hrv_factor_percent"]
                    if entry.get("stress_history_factor_percent") is not None:
                        output[f"{prefix}.factor[2].name"] = "StressHistory"
                        output[f"{prefix}.factor[2].value"] = entry["stress_history_factor_percent"]
                    if entry.get("sleep_history_factor_percent") is not None:
                        output[f"{prefix}.factor[3].name"] = "SleepHistory"
                        output[f"{prefix}.factor[3].value"] = entry["sleep_history_factor_percent"]

                    if entry.get("feedback_long") is not None:
                        output[f"{prefix}.feedback"] = entry["feedback_long"]

                print_output(output)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _hrv(self, args: argparse.Namespace) -> None:
        """Handle HRV command."""
        client = GarminClient()

        target_date = args.date if args.date else date.today()

        try:
            data = client.get_hrv(target_date)

            if args.json:
                print_json(data)
            else:
                output = {"date": str(target_date)}

                hrv_summary = data.get("hrv_summary", {})
                if hrv_summary.get("status") is not None:
                    output["status"] = hrv_summary["status"]
                if hrv_summary.get("weekly_avg") is not None:
                    output["weekly_avg_ms"] = hrv_summary["weekly_avg"]
                if hrv_summary.get("last_night_avg") is not None:
                    output["last_night_avg_ms"] = hrv_summary["last_night_avg"]

                baseline = hrv_summary.get("baseline", {})
                if baseline.get("balanced_low") is not None:
                    output["baseline_low_ms"] = baseline["balanced_low"]
                if baseline.get("balanced_upper") is not None:
                    output["baseline_upper_ms"] = baseline["balanced_upper"]

                if hrv_summary.get("feedback_phrase") is not None:
                    output["feedback"] = hrv_summary["feedback_phrase"]

                # Individual readings
                if args.readings:
                    readings = data.get("hrv_readings", [])[:10]
                    for i, r in enumerate(readings):
                        prefix = f"reading[{i}]"
                        if r.get("reading_time_local") is not None:
                            output[f"{prefix}.time"] = r["reading_time_local"]
                        if r.get("hrv_value") is not None:
                            output[f"{prefix}.value_ms"] = r["hrv_value"]

                print_output(output)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _race_predict(self, args: argparse.Namespace) -> None:
        """Handle race prediction command."""
        try:
            # Race predictions are typically based on VO2 Max and activity history
            # This would need a specific API call if available
            print("Race predictions require VO2 Max data and activity history.")
            print("This feature may require additional API implementation.")

            if args.json:
                print_json({})
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _vo2max(self, args: argparse.Namespace) -> None:
        """Handle VO2 Max command."""
        client = GarminClient()

        target_date = args.date if args.date else date.today()

        try:
            # VO2 Max is typically available in user settings or activity data
            settings = client.get_user_settings()
            user_data = _get_user_data(settings)

            if args.json:
                print_json({"vo2max": settings, "date": target_date.isoformat()})
            else:
                output = {"date": str(target_date)}
                has_data = False

                if user_data.get("vo_2_max_running") is not None:
                    output["vo2max_running_ml_kg_min"] = user_data["vo_2_max_running"]
                    has_data = True
                if user_data.get("vo_2_max_cycling") is not None:
                    output["vo2max_cycling_ml_kg_min"] = user_data["vo_2_max_cycling"]
                    has_data = True

                if has_data:
                    print_output(output)
                else:
                    print("VO2 Max data not found in user settings.")
                    print("(Requires compatible Garmin device with VO2 Max feature)")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _running_economy(self, args: argparse.Namespace) -> None:
        """Handle running economy command."""
        try:
            print("Running economy data requires compatible Garmin device.")
            print("This feature may require additional API implementation.")

            if args.json:
                print_json({})
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _training_effect(self, args: argparse.Namespace) -> None:
        """Handle training effect command."""
        client = GarminClient()

        target_date = args.date if args.date else date.today()

        try:
            # Training effect is typically in activity data
            activities = client.get_recent_activities(limit=5)

            if args.json:
                print_json({"activities": activities, "date": target_date.isoformat()})
            else:
                output = {"date": str(target_date)}
                has_data = False

                for i, activity in enumerate(activities):
                    activity_id = activity.get("activity_id")
                    if activity_id is None:
                        continue

                    detail = client.get_activity(activity_id)
                    summary = detail.get("summary", {})

                    aerobic = summary.get("training_effect")
                    anaerobic = summary.get("anaerobic_training_effect")
                    if aerobic is not None or anaerobic is not None:
                        has_data = True
                        prefix = f"activity[{i}]"
                        if detail.get("activity_name") is not None:
                            output[f"{prefix}.name"] = detail["activity_name"]
                        if aerobic is not None:
                            output[f"{prefix}.aerobic_effect"] = aerobic
                        if anaerobic is not None:
                            output[f"{prefix}.anaerobic_effect"] = anaerobic

                if has_data:
                    print_output(output)
                else:
                    print("No training effect data found in recent activities.")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _power_curve(self, args: argparse.Namespace) -> None:
        """Handle power curve command."""
        try:
            print("Power curve data requires cycling activities with power meter.")
            print("This feature may require additional API implementation.")

            if args.json:
                print_json({})
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _ftp(self, args: argparse.Namespace) -> None:
        """Handle FTP command."""
        client = GarminClient()

        target_date = args.date if args.date else date.today()

        try:
            # FTP is typically in user settings or from cycling activities
            settings = client.get_user_settings()
            user_data = _get_user_data(settings)

            if args.json:
                print_json({"ftp": settings, "date": target_date.isoformat()})
            else:
                output = {"date": str(target_date)}

                if user_data.get("ftp_auto_detected") is not None:
                    output["ftp_auto_detected"] = user_data["ftp_auto_detected"]
                    print_output(output)
                else:
                    print("FTP value is not exposed by the current user settings payload.")
                    print("(Additional API implementation is required for a reliable FTP command)")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _css(self, args: argparse.Namespace) -> None:
        """Handle Critical Swim Speed command."""
        try:
            print("CSS data requires swimming activities with pool swim tracking.")
            print("This feature may require additional API implementation.")

            if args.json:
                print_json({})
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _running_tolerance(self, args: argparse.Namespace) -> None:
        """Handle running tolerance command."""
        try:
            print("Running tolerance data requires advanced running dynamics.")
            print("This feature may require additional API implementation.")

            if args.json:
                print_json({})
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _lactate_threshold(self, args: argparse.Namespace) -> None:
        """Handle lactate threshold command."""
        client = GarminClient()

        target_date = args.date if args.date else date.today()

        try:
            # Lactate threshold may be in user settings or activity data
            settings = client.get_user_settings()
            user_data = _get_user_data(settings)

            if args.json:
                print_json({"lactate_threshold": settings, "date": target_date.isoformat()})
            else:
                output = {"date": str(target_date)}
                has_data = False

                if user_data.get("lactate_threshold_heart_rate") is not None:
                    output["lactate_threshold_hr"] = user_data["lactate_threshold_heart_rate"]
                    has_data = True
                if user_data.get("lactate_threshold_speed") is not None:
                    output["lactate_threshold_speed_m_s"] = user_data["lactate_threshold_speed"]
                    has_data = True

                if has_data:
                    print_output(output)
                else:
                    print("Lactate threshold data not found.")
                    print("(Requires lactate threshold test with compatible device)")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _endurance_score(self, args: argparse.Namespace) -> None:
        """Handle endurance score command."""
        try:
            print("Endurance score is part of advanced performance metrics.")
            print("This feature may require additional API implementation.")

            if args.json:
                print_json({})
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _climb_score(self, args: argparse.Namespace) -> None:
        """Handle climb score command."""
        try:
            print("Climb score requires elevation data from activities.")
            print("This feature may require additional API implementation.")

            if args.json:
                print_json({})
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _hrv_stress(self, args: argparse.Namespace) -> None:
        """Handle HRV stress command."""
        client = GarminClient()

        target_date = args.date if args.date else date.today()

        try:
            data = client.get_hrv(target_date)

            if args.json:
                print_json(data)
            else:
                output = {"date": str(target_date)}

                hrv_summary = data.get("hrv_summary", {})
                if hrv_summary.get("status") is not None:
                    output["status"] = hrv_summary["status"]
                if hrv_summary.get("weekly_avg") is not None:
                    output["weekly_avg_ms"] = hrv_summary["weekly_avg"]

                baseline = hrv_summary.get("baseline", {})
                if baseline.get("balanced_low") is not None:
                    output["baseline_low_ms"] = baseline["balanced_low"]
                if baseline.get("balanced_upper") is not None:
                    output["baseline_upper_ms"] = baseline["balanced_upper"]

                if hrv_summary.get("feedback_phrase") is not None:
                    output["feedback"] = hrv_summary["feedback_phrase"]

                print_output(output)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
