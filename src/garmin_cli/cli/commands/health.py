"""Health commands: sleep, status, weight, blood-pressure, spo2, heart-rate, age, stress, body-battery, ecg, report."""

import argparse
from datetime import date
from typing import Any

from ...cli.utils import (
    add_date_json_args,
    get_target_date,
    get_total_sleep_seconds,
    handle_command_errors,
    print_json,
    print_no_data,
    print_output,
)
from ...client import GarminClient
from .base import Command


def _weight_grams_to_kg(weight: Any) -> float | None:  # noqa: ANN401
    """Convert Garmin weight values from grams to kilograms."""
    if weight is None:
        return None
    return round(float(weight) / 1000, 2)


def _resolve_weight_measurement(client: GarminClient, target_date: date) -> tuple[dict[str, Any], bool]:
    """Return a date-specific weight record or the latest fallback record."""
    data = client.get_weight(target_date)
    if data:
        return data, False

    latest = client.get_latest_weight()
    return (latest or {}), bool(latest)


def _resolve_blood_pressure_measurement(client: GarminClient, target_date: date) -> tuple[dict[str, Any], bool]:
    """Return a date-specific blood pressure record or the latest fallback record."""
    measurements = client.get_blood_pressure(target_date)
    if measurements:
        return measurements[-1], False

    latest = client.get_latest_blood_pressure()
    return (latest or {}), bool(latest)


def _measurement_date(data: dict[str, Any]) -> str | None:
    """Extract a human-readable measurement date from Garmin payloads."""
    for key in ("calendar_date", "measurement_time_local", "timestamp_local", "measurement_time_gmt", "timestamp_gmt"):
        value = data.get(key)
        if value is None:
            continue
        text = str(value)
        return text.split("T")[0].split(" ")[0]
    return None


class HealthCommand(Command):
    """Health statistics commands."""

    @property
    def name(self) -> str:
        """Return the command name."""
        return "health"

    @property
    def help(self) -> str:
        """Return the command help text."""
        return "Health statistics"

    def register_subcommands(self, parser: argparse._SubParsersAction) -> None:
        """Register health subcommands."""
        # sleep command
        sleep_parser = parser.add_parser("sleep", help="Sleep data")
        add_date_json_args(sleep_parser).set_defaults(func=self._sleep)

        # status command
        status_parser = parser.add_parser("status", help="Health status")
        add_date_json_args(status_parser).set_defaults(func=self._status)

        # weight command
        weight_parser = parser.add_parser("weight", help="Weight data")
        add_date_json_args(weight_parser).set_defaults(func=self._weight)

        # blood-pressure command
        bp_parser = parser.add_parser("blood-pressure", help="Blood pressure data")
        add_date_json_args(bp_parser).set_defaults(func=self._blood_pressure)

        # spo2 command
        spo2_parser = parser.add_parser("spo2", help="Blood oxygen (SpO2) data")
        add_date_json_args(spo2_parser).set_defaults(func=self._spo2)

        # heart-rate command
        hr_parser = parser.add_parser("heart-rate", help="Heart rate data")
        add_date_json_args(hr_parser).set_defaults(func=self._heart_rate)

        # age command
        age_parser = parser.add_parser("age", help="Body age")
        add_date_json_args(age_parser).set_defaults(func=self._age)

        # stress command
        stress_parser = parser.add_parser("stress", help="Stress data")
        add_date_json_args(stress_parser).set_defaults(func=self._stress)

        # body-battery command
        battery_parser = parser.add_parser("body-battery", help="Body Battery energy monitoring")
        add_date_json_args(battery_parser).set_defaults(func=self._body_battery)

        # ecg command
        ecg_parser = parser.add_parser("ecg", help="ECG (electrocardiogram) data")
        add_date_json_args(ecg_parser).set_defaults(func=self._ecg)

        # report command
        report_parser = parser.add_parser("report", help="Health report summary")
        add_date_json_args(report_parser).set_defaults(func=self._report)

    @handle_command_errors
    def _sleep(self, args: argparse.Namespace) -> None:
        """Handle sleep command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data = client.get_sleep(target_date)

        if args.json:
            print_json(data)
        else:
            # Build clean output dict
            sleep_dto = data.get("daily_sleep_dto", data)
            total_sleep = get_total_sleep_seconds(data)

            output = {
                "date": str(target_date),
                "total_sleep_hours": round(total_sleep / 3600, 2) if total_sleep else 0,
                "deep_sleep_sec": sleep_dto.get("deep_sleep_seconds"),
                "light_sleep_sec": sleep_dto.get("light_sleep_seconds"),
                "rem_sleep_sec": sleep_dto.get("rem_sleep_seconds"),
            }

            # Sleep score from nested structure
            sleep_scores = sleep_dto.get("sleep_scores", {})
            overall_score = sleep_scores.get("overall", {})
            if overall_score.get("value") is not None:
                output["sleep_score"] = overall_score["value"]

            # Optional fields
            if sleep_dto.get("avg_sleep_heart_rate") is not None:
                output["avg_sleep_hr"] = sleep_dto["avg_sleep_heart_rate"]
            if sleep_dto.get("avg_hrv") is not None:
                output["avg_hrv_ms"] = sleep_dto["avg_hrv"]

            print_output(output)

    @handle_command_errors
    def _status(self, args: argparse.Namespace) -> None:
        """Handle health status command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data = client.get_daily_summary(target_date)

        if args.json:
            print_json(data)
        else:
            output = {
                "date": str(target_date),
                "steps": data.get("total_steps"),
                "distance_meters": data.get("total_distance_meters"),
                "calories": data.get("total_kilocalories"),
                "resting_hr": data.get("resting_heart_rate"),
                "avg_stress": data.get("average_stress_level"),
            }

            # Body battery
            if data.get("body_battery_at_wake_time") is not None:
                output["body_battery_wake"] = data["body_battery_at_wake_time"]
            if data.get("body_battery_highest_value") is not None:
                output["body_battery_high"] = data["body_battery_highest_value"]
            if data.get("body_battery_lowest_value") is not None:
                output["body_battery_low"] = data["body_battery_lowest_value"]

            print_output(output)

    @handle_command_errors
    def _weight(self, args: argparse.Namespace) -> None:
        """Handle weight command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data, used_fallback = _resolve_weight_measurement(client, target_date)

        if args.json:
            if used_fallback:
                print_json(
                    {
                        "requested_date": str(target_date),
                        "measurement_date": _measurement_date(data),
                        "source": "latest_fallback",
                        "data": data,
                    }
                )
            else:
                print_json(data)
        else:
            if data:
                output: dict[str, Any] = {"date": str(target_date)}
                measurement_date = _measurement_date(data)
                if used_fallback and measurement_date:
                    output["measurement_date"] = measurement_date
                    output["source"] = "latest_fallback"
                if data.get("weight") is not None:
                    output["weight_kg"] = _weight_grams_to_kg(data["weight"])
                if data.get("bmi") is not None:
                    output["bmi"] = data["bmi"]
                if data.get("body_fat") is not None:
                    output["body_fat_percent"] = data["body_fat"]
                if data.get("muscle_mass") is not None:
                    output["muscle_mass_kg"] = data["muscle_mass"]
                print_output(output)
            else:
                print_no_data("weight")

    @handle_command_errors
    def _blood_pressure(self, args: argparse.Namespace) -> None:
        """Handle blood pressure command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data, used_fallback = _resolve_blood_pressure_measurement(client, target_date)

        if args.json:
            if used_fallback:
                print_json(
                    {
                        "requested_date": str(target_date),
                        "measurement_date": _measurement_date(data),
                        "source": "latest_fallback",
                        "data": data,
                    }
                )
            else:
                print_json(data)
        else:
            output: dict[str, Any] = {"date": str(target_date)}
            has_data = False
            measurement_date = _measurement_date(data)

            if used_fallback and measurement_date:
                output["measurement_date"] = measurement_date
                output["source"] = "latest_fallback"

            if data.get("systolic") is not None:
                output["systolic_mmhg"] = data["systolic"]
                has_data = True
            if data.get("diastolic") is not None:
                output["diastolic_mmhg"] = data["diastolic"]
                has_data = True
            if data.get("pulse") is not None:
                output["pulse_bpm"] = data["pulse"]
                has_data = True

            if has_data:
                print_output(output)
            else:
                print_no_data("blood pressure", "compatible blood pressure monitoring device")

    @handle_command_errors
    def _spo2(self, args: argparse.Namespace) -> None:
        """Handle SpO2 command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        # SpO2 is typically part of sleep data or daily summary
        data = client.get_sleep(target_date)

        if args.json:
            print_json(data)
        else:
            sleep_dto = data.get("daily_sleep_dto", data)
            output = {"date": str(target_date)}
            has_data = False

            if sleep_dto.get("average_sp_o2_value") is not None:
                output["avg_spo2_percent"] = sleep_dto["average_sp_o2_value"]
                has_data = True
            if sleep_dto.get("lowest_sp_o2_value") is not None:
                output["min_spo2_percent"] = sleep_dto["lowest_sp_o2_value"]
                has_data = True
            if sleep_dto.get("highest_sp_o2_value") is not None:
                output["max_spo2_percent"] = sleep_dto["highest_sp_o2_value"]
                has_data = True

            if has_data:
                print_output(output)
            else:
                print_no_data("SpO2", "compatible pulse ox sensor")

    @handle_command_errors
    def _heart_rate(self, args: argparse.Namespace) -> None:
        """Handle heart rate command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data = client.get_heart_rate(target_date)

        if args.json:
            print_json(data)
        else:
            output = {"date": str(target_date)}
            if data.get("resting_heart_rate") is not None:
                output["resting_hr"] = data["resting_heart_rate"]
            if data.get("max_heart_rate") is not None:
                output["max_hr"] = data["max_heart_rate"]
            if data.get("min_heart_rate") is not None:
                output["min_hr"] = data["min_heart_rate"]
            print_output(output)

    @handle_command_errors
    def _age(self, args: argparse.Namespace) -> None:
        """Handle body age command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data, used_fallback = _resolve_weight_measurement(client, target_date)

        if args.json:
            if used_fallback:
                print_json(
                    {
                        "requested_date": str(target_date),
                        "measurement_date": _measurement_date(data),
                        "source": "latest_fallback",
                        "data": data,
                    }
                )
            else:
                print_json(data)
        else:
            if data and data.get("metabolic_age") is not None:
                output: dict[str, Any] = {
                    "date": str(target_date),
                    "body_age_years": data["metabolic_age"],
                }
                measurement_date = _measurement_date(data)
                if used_fallback and measurement_date:
                    output["measurement_date"] = measurement_date
                    output["source"] = "latest_fallback"
                print_output(output)
            else:
                print_no_data("body age", "compatible body composition device")

    @handle_command_errors
    def _stress(self, args: argparse.Namespace) -> None:
        """Handle stress command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data = client.get_stress(target_date)

        if args.json:
            print_json(data)
        else:
            output = {"date": str(target_date)}

            if data.get("overall_stress_level") is not None:
                output["avg_stress"] = data["overall_stress_level"]
            if data.get("rest_stress_duration") is not None:
                output["rest_stress_min"] = round(data["rest_stress_duration"] / 60)
            if data.get("low_stress_duration") is not None:
                output["low_stress_min"] = round(data["low_stress_duration"] / 60)
            if data.get("medium_stress_duration") is not None:
                output["medium_stress_min"] = round(data["medium_stress_duration"] / 60)
            if data.get("high_stress_duration") is not None:
                output["high_stress_min"] = round(data["high_stress_duration"] / 60)

            print_output(output)

    @handle_command_errors
    def _body_battery(self, args: argparse.Namespace) -> None:
        """Handle body-battery command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data = client.get_body_battery(target_date)

        if args.json:
            print_json(data)
        else:
            if not data:
                print_no_data("body battery")
                return

            output = {"date": str(target_date)}

            for i, event in enumerate(data):
                event_data = event.get("event", {})
                prefix = f"event[{i}]"

                if event_data.get("event_type") is not None:
                    output[f"{prefix}.type"] = event_data["event_type"]
                if event_data.get("event_start_time_gmt") is not None:
                    output[f"{prefix}.start_time"] = event_data["event_start_time_gmt"]
                if event_data.get("body_battery_impact") is not None:
                    output[f"{prefix}.impact"] = event_data["body_battery_impact"]
                if event_data.get("short_feedback") is not None:
                    output[f"{prefix}.feedback"] = event_data["short_feedback"]
                if event.get("current_level") is not None:
                    output[f"{prefix}.current_level"] = event["current_level"]

            print_output(output)

    @handle_command_errors
    def _ecg(self, args: argparse.Namespace) -> None:
        """Handle ECG command."""
        # ECG data would need a specific API call if available
        # For now, check if it's available in activity data
        print("ECG data retrieval requires specific device support.")
        print("This feature may require additional API implementation.")

        if args.json:
            print_json({})

    @handle_command_errors
    def _report(self, args: argparse.Namespace) -> None:
        """Handle health report command."""
        client = GarminClient()
        target_date = get_target_date(args.date)
        data = client.get_health_snapshot(target_date)

        if args.json:
            print_json(data)
        else:
            output: dict[str, Any] = {"date": str(target_date)}

            # Daily summary
            summary = data.get("daily_summary", {})
            if summary.get("total_steps") is not None:
                output["steps"] = summary["total_steps"]
            if summary.get("total_kilocalories") is not None:
                output["calories"] = summary["total_kilocalories"]
            if summary.get("total_distance_meters") is not None:
                output["distance_meters"] = summary["total_distance_meters"]

            # Sleep
            sleep = data.get("sleep", {})
            total_sleep = get_total_sleep_seconds(sleep)
            if total_sleep:
                output["total_sleep_sec"] = total_sleep

            # HRV
            hrv = data.get("hrv", {})
            hrv_summary = hrv.get("hrv_summary", {})
            if hrv_summary.get("status") is not None:
                output["hrv_status"] = hrv_summary["status"]

            # Body Battery
            bb = data.get("body_battery", [])
            if bb:
                output["body_battery_events"] = len(bb)

            print_output(output)
