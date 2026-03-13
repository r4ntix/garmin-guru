"""Health commands: sleep, status, weight, blood-pressure, spo2, heart-rate, age, stress, body-battery, ecg, report."""

import argparse
import logging
import math
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any, TypeVar

from ...cli.utils import (
    add_date_json_args,
    get_target_date,
    get_total_sleep_seconds,
    handle_command_errors,
    parse_date,
    print_json,
    print_no_data,
    print_output,
)
from ...client import GarminClient
from ...sleep_views import SLEEP_VIEWS, select_sleep_view
from .base import Command

logger = logging.getLogger(__name__)
_T = TypeVar("_T")

_HEALTH_STATUS_TYPE_TO_KEY = {
    "HR": "heart_rate",
    "HRV": "hrv",
    "RESPIRATION": "respiration",
    "SKIN_TEMP_C": "skin_temp",
    "SPO2": "spo2",
}
_HEALTH_STATUS_METRIC_ALIASES = {
    "heart-rate": "heart_rate",
    "heart_rate": "heart_rate",
    "hrv": "hrv",
    "respiration": "respiration",
    "skin-temp": "skin_temp",
    "skin_temp": "skin_temp",
    "spo2": "spo2",
}
_HEALTH_STATUS_METRIC_UNITS = {
    "heart_rate": "bpm",
    "hrv": "ms",
    "respiration": "brpm",
    "skin_temp": "celsius",
    "spo2": "percent",
}


def _load_optional_enrichment(loader: Callable[[], _T], *, context: str) -> _T | None:
    """Return optional enrichment data without failing the parent command."""
    try:
        return loader()
    except Exception as err:
        logger.warning("Optional Garmin enrichment failed for %s: %s", context, err)
        return None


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


def _normalize_health_status_metric_name(metric: str | None) -> str | None:
    """Normalize supported health status metric selectors."""
    if metric is None:
        return None
    return _HEALTH_STATUS_METRIC_ALIASES.get(metric)


def _coerce_integral_int(value: Any) -> int | None:  # noqa: ANN401
    """Safely coerce Garmin values that must carry integer semantics."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value

    try:
        coerced = float(str(value))
    except (TypeError, ValueError):
        return None

    if not math.isfinite(coerced) or not coerced.is_integer():
        return None
    return int(coerced)


def _normalize_health_status_metrics(metrics: Any) -> dict[str, dict[str, Any]]:  # noqa: ANN401
    """Normalize Garmin health status metrics into stable CLI keys."""
    normalized: dict[str, dict[str, Any]] = {}
    if not isinstance(metrics, list):
        return normalized

    for item in metrics:
        if not isinstance(item, dict):
            continue
        metric_key = _HEALTH_STATUS_TYPE_TO_KEY.get(str(item.get("type")))
        if metric_key is None:
            continue
        normalized[metric_key] = {
            "type": item.get("type"),
            "value": item.get("value"),
            "status": item.get("status"),
            "baseline_lower_limit": item.get("baseline_lower_limit"),
            "baseline_upper_limit": item.get("baseline_upper_limit"),
            "percentage": item.get("percentage"),
            "feedback_key": item.get("feedback_key"),
            "unit": _HEALTH_STATUS_METRIC_UNITS.get(metric_key),
        }
    return normalized


def _derive_health_status(outliers_count: Any) -> str | None:  # noqa: ANN401
    """Derive aggregate health status from Garmin outlier count."""
    normalized_outliers = _coerce_integral_int(outliers_count)
    if normalized_outliers is None:
        return None
    return "IN_RANGE" if normalized_outliers == 0 else "HAS_OUTLIERS"


def _parse_health_status_payload_date(value: Any) -> date | None:  # noqa: ANN401
    """Parse Garmin calendar dates while rejecting malformed values."""
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    return None


def _health_status_payload_date_text(payload: dict[str, Any]) -> str | None:
    """Return a normalized ISO date string for Garmin payload dates."""
    payload_date = _parse_health_status_payload_date(payload.get("calendar_date"))
    if payload_date is None:
        return None
    return payload_date.isoformat()


def _health_status_output_date(target_date: date, payload: dict[str, Any]) -> str:
    """Prefer Garmin payload dates while preserving a request-date fallback."""
    payload_date = _health_status_payload_date_text(payload)
    if payload_date is not None:
        return payload_date
    return target_date.isoformat()


def _health_status_enrichment_date(target_date: date, payload: dict[str, Any]) -> date:
    """Resolve the Garmin payload date used for single-day enrichment fetches."""
    payload_date = _parse_health_status_payload_date(payload.get("calendar_date"))
    if payload_date is not None:
        return payload_date
    return target_date


def _build_health_status_summary_entry(
    payload: dict[str, Any],
    *,
    include_metrics: bool = True,
    fallback_date: date | None = None,
) -> dict[str, Any]:
    """Build a summary entry for a single health status payload."""
    output: dict[str, Any] = {
        "date": _health_status_payload_date_text(payload) if fallback_date is None else _health_status_output_date(fallback_date, payload),
        "overall_status": _derive_health_status(payload.get("outliers_count")),
        "outliers_count": payload.get("outliers_count"),
    }
    if include_metrics:
        output["metrics"] = _normalize_health_status_metrics(payload.get("metrics"))
    return output


def _apply_hrv_detail_fields(target: dict[str, Any], hrv_data: dict[str, Any]) -> None:
    """Merge HRV status/baseline fields into a normalized metric payload."""
    hrv_summary = hrv_data.get("hrv_summary", {})
    if not isinstance(hrv_summary, dict):
        return

    baseline = hrv_summary.get("baseline", {})
    if hrv_summary.get("status") is not None:
        target["hrv_status"] = hrv_summary["status"]
    if hrv_summary.get("weekly_avg") is not None:
        target["hrv_weekly_avg_ms"] = hrv_summary["weekly_avg"]
    if hrv_summary.get("last_night_avg") is not None:
        target["hrv_last_night_avg_ms"] = hrv_summary["last_night_avg"]
    if isinstance(baseline, dict):
        if baseline.get("balanced_low") is not None:
            target["hrv_status_baseline_low_ms"] = baseline["balanced_low"]
        if baseline.get("balanced_upper") is not None:
            target["hrv_status_baseline_upper_ms"] = baseline["balanced_upper"]
    if hrv_summary.get("feedback_phrase") is not None:
        target["hrv_feedback_phrase"] = hrv_summary["feedback_phrase"]


def _build_health_status_summary_output(target_date: date, payload: dict[str, Any]) -> dict[str, Any]:
    """Build the default health status summary view."""
    return _build_health_status_summary_entry(payload, fallback_date=target_date)


def _build_health_status_detail_output(
    target_date: date,
    payload: dict[str, Any],
    hrv_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the detailed health status view."""
    output = _build_health_status_summary_output(target_date, payload)
    metrics = output.get("metrics", {})
    if isinstance(metrics, dict) and isinstance(metrics.get("hrv"), dict) and hrv_data:
        _apply_hrv_detail_fields(metrics["hrv"], hrv_data)
    return output


def _build_health_status_metric_output(
    target_date: date,
    payload: dict[str, Any],
    metric_name: str,
    *,
    detail: bool = False,
    hrv_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a single-metric health status view."""
    metrics = _normalize_health_status_metrics(payload.get("metrics"))
    metric_data = dict(metrics.get(metric_name, {}))
    if detail and metric_name == "hrv" and metric_data and hrv_data:
        _apply_hrv_detail_fields(metric_data, hrv_data)
    return {
        "date": _health_status_output_date(target_date, payload),
        "metric": metric_name,
        "data": metric_data,
    }


def _build_health_status_range_summary_output(
    start_date: date,
    end_date: date,
    payloads: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build the range summary view for health status."""
    return {
        "start_date": str(start_date),
        "end_date": str(end_date),
        "days": (end_date - start_date).days + 1,
        "entries": [_build_health_status_summary_entry(payload) for payload in payloads],
    }


def _build_health_status_range_metric_output(
    start_date: date,
    end_date: date,
    payloads: list[dict[str, Any]],
    metric_name: str,
    hrv_range: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a metric-specific range view for health status."""
    hrv_by_date: dict[str, dict[str, Any]] = {}
    if metric_name == "hrv" and isinstance(hrv_range, list):
        for item in hrv_range:
            calendar_date = _health_status_payload_date_text(item)
            if calendar_date is not None:
                hrv_by_date[calendar_date] = item

    series: list[dict[str, Any]] = []
    for payload in payloads:
        metric_data = _normalize_health_status_metrics(payload.get("metrics")).get(metric_name)
        if not isinstance(metric_data, dict):
            continue
        payload_date = _health_status_payload_date_text(payload)
        entry = {"date": payload_date, **metric_data}
        if metric_name == "hrv":
            hrv_detail = hrv_by_date.get(payload_date) if payload_date is not None else None
            if hrv_detail:
                _apply_hrv_detail_fields(entry, {"hrv_summary": hrv_detail})
        series.append(entry)

    return {
        "start_date": str(start_date),
        "end_date": str(end_date),
        "metric": metric_name,
        "series": series,
    }


def _resolve_health_status_range_args(args: argparse.Namespace) -> tuple[date, date, bool]:
    """Resolve single-day or range status arguments and validate combinations."""
    has_explicit_range = args.start_date is not None or args.end_date is not None
    if args.days is not None and args.days <= 0:
        raise ValueError("--days must be a positive integer.")
    if args.date is not None and (has_explicit_range or args.days is not None):
        raise ValueError("--date cannot be combined with --start-date/--end-date or --days.")
    if args.days is not None and has_explicit_range:
        raise ValueError("--days cannot be combined with --start-date/--end-date.")
    if args.start_date is None and args.end_date is not None:
        raise ValueError("--start-date is required when --end-date is provided.")
    if args.start_date is not None and args.end_date is None:
        raise ValueError("--end-date is required when --start-date is provided.")

    if args.days is not None:
        end_date = date.today()
        start_date = end_date - timedelta(days=args.days - 1)
        return start_date, end_date, True

    if args.start_date is not None and args.end_date is not None:
        if args.start_date > args.end_date:
            raise ValueError("--start-date must be on or before --end-date.")
        return args.start_date, args.end_date, True

    target_date = get_target_date(args.date)
    return target_date, target_date, False


def _select_health_status_single_view(
    target_date: date,
    payload: dict[str, Any],
    args: argparse.Namespace,
    *,
    hrv_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Select the single-day health status view."""
    metric_name = _normalize_health_status_metric_name(args.metric)
    detail = args.view == "detail"
    if metric_name is not None:
        return _build_health_status_metric_output(
            target_date,
            payload,
            metric_name,
            detail=detail,
            hrv_data=hrv_data,
        )
    if detail:
        return _build_health_status_detail_output(target_date, payload, hrv_data)
    return _build_health_status_summary_output(target_date, payload)


def _select_health_status_range_view(
    start_date: date,
    end_date: date,
    payloads: list[dict[str, Any]],
    args: argparse.Namespace,
    *,
    hrv_range: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Select the range health status view."""
    if args.view == "detail":
        raise ValueError("--view detail is not supported for date ranges.")

    metric_name = _normalize_health_status_metric_name(args.metric)
    if metric_name is not None:
        return _build_health_status_range_metric_output(start_date, end_date, payloads, metric_name, hrv_range)
    return _build_health_status_range_summary_output(start_date, end_date, payloads)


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
        add_date_json_args(sleep_parser)
        sleep_parser.add_argument("--view", choices=SLEEP_VIEWS, default="summary", help="Structured sleep view")
        sleep_parser.add_argument("--raw-json", action="store_true", help="Output the raw normalized sleep payload")
        sleep_parser.set_defaults(func=self._sleep)

        # status command
        status_parser = parser.add_parser("status", help="Health status")
        add_date_json_args(status_parser)
        status_parser.add_argument("--start-date", type=parse_date, help="Start date (YYYY-MM-DD)")
        status_parser.add_argument("--end-date", type=parse_date, help="End date (YYYY-MM-DD)")
        status_parser.add_argument("--days", type=int, help="Number of recent days")
        status_parser.add_argument("--view", choices=["summary", "detail"], default="summary", help="Structured view")
        status_parser.add_argument(
            "--metric",
            choices=["heart-rate", "hrv", "respiration", "skin-temp", "spo2"],
            help="Select a single health metric",
        )
        status_parser.add_argument("--raw-json", action="store_true", help="Output the raw normalized health status payload")
        status_parser.set_defaults(func=self._status)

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

        if not data:
            print_no_data("sleep")
            return

        if args.raw_json:
            print_json(data)
            return

        output = select_sleep_view(target_date, data, args.view)
        if args.json:
            print_json(output)
        else:
            print_output(output)

    @handle_command_errors
    def _status(self, args: argparse.Namespace) -> None:
        """Handle health status command."""
        client = GarminClient()
        start_date, end_date, is_range = _resolve_health_status_range_args(args)

        if is_range:
            data = client.get_health_status_range(start_date, end_date)
            if not data:
                print_no_data("health status")
                return

            if args.raw_json:
                print_json(data)
                return

            hrv_range = None
            metric_name = _normalize_health_status_metric_name(args.metric)
            if metric_name == "hrv":
                hrv_range = _load_optional_enrichment(
                    lambda: client.get_hrv_range(start_date, end_date),
                    context=f"health status HRV range {start_date}..{end_date}",
                )

            output = _select_health_status_range_view(
                start_date,
                end_date,
                data,
                args,
                hrv_range=hrv_range,
            )
            if args.metric and not output.get("series"):
                print_no_data("health status")
                return
            if args.json:
                print_json(output)
            else:
                print_output(output)
            return

        target_date = start_date
        data = client.get_health_status_summary(target_date)
        if not data:
            print_no_data("health status")
            return

        if args.raw_json:
            print_json(data)
            return

        hrv_data = None
        hrv_target_date = _health_status_enrichment_date(target_date, data)
        metric_name = _normalize_health_status_metric_name(args.metric)
        if args.view == "detail" or metric_name == "hrv":
            hrv_data = _load_optional_enrichment(
                lambda: client.get_hrv(hrv_target_date),
                context=f"health status HRV {hrv_target_date}",
            )

        output = _select_health_status_single_view(target_date, data, args, hrv_data=hrv_data)
        if args.metric and not output.get("data"):
            print_no_data("health status")
            return

        if args.json:
            print_json(output)
        else:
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

            if sleep_dto.get("average_sp_o_2_value") is not None:
                output["avg_spo2_percent"] = sleep_dto["average_sp_o_2_value"]
                has_data = True
            if sleep_dto.get("lowest_sp_o_2_value") is not None:
                output["min_spo2_percent"] = sleep_dto["lowest_sp_o_2_value"]
                has_data = True
            if sleep_dto.get("highest_sp_o_2_value") is not None:
                output["max_spo2_percent"] = sleep_dto["highest_sp_o_2_value"]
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
