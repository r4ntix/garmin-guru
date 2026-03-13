"""Normalized sleep views built from Garmin dailySleepData payloads."""

import math
from datetime import date, datetime, timezone
from typing import Any

SLEEP_VIEWS = ("summary", "coach", "timeline")


def _coerce_float(value: Any) -> float | None:  # noqa: ANN401
    """Safely coerce Garmin numeric payload values to float."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _coerce_int(value: Any) -> int | None:  # noqa: ANN401
    """Safely coerce Garmin numeric payload values to int."""
    coerced = _coerce_float(value)
    if coerced is None:
        return None
    return int(coerced)


def _coerce_integral_int(value: Any) -> int | None:  # noqa: ANN401
    """Safely coerce Garmin values that represent discrete enum codes."""
    coerced = _coerce_float(value)
    if coerced is None or not math.isfinite(coerced) or not coerced.is_integer():
        return None
    return int(coerced)


def _format_clock_minutes(minutes: Any) -> str | None:  # noqa: ANN401
    """Convert Garmin minute-of-day values to HH:MM, supporting negative offsets."""
    total_minutes = _coerce_integral_int(minutes)
    if total_minutes is None:
        return None
    total_minutes %= 24 * 60
    hours, mins = divmod(total_minutes, 60)
    return f"{hours:02d}:{mins:02d}"


def _format_local_timestamp(timestamp: Any) -> str | None:  # noqa: ANN401
    """Convert Garmin local timestamps to a readable local wall-clock string."""
    value = _coerce_float(timestamp)
    if value is None:
        return None
    if abs(value) > 10**12:
        value /= 1000
    return datetime.fromtimestamp(value, timezone.utc).strftime("%Y-%m-%d %H:%M")


def _coerce_gmt_datetime(timestamp: Any) -> datetime | None:  # noqa: ANN401
    """Parse Garmin GMT timestamps into UTC-aware datetime objects."""
    if timestamp is None:
        return None

    if isinstance(timestamp, datetime):
        dt = timestamp
    elif isinstance(timestamp, int | float):
        value = float(timestamp)
        if abs(value) > 10**12:
            value /= 1000
        dt = datetime.fromtimestamp(value, timezone.utc)
    elif isinstance(timestamp, str):
        text = timestamp.strip()
        if not text:
            return None
        value = _coerce_float(text)
        if value is None:
            normalized = text.replace("Z", "+00:00")
            try:
                dt = datetime.fromisoformat(normalized)
            except ValueError:
                return None
        else:
            if abs(value) > 10**12:
                value /= 1000
            dt = datetime.fromtimestamp(value, timezone.utc)
    else:
        return None

    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _format_gmt_timestamp(timestamp: Any) -> str | None:  # noqa: ANN401
    """Convert Garmin GMT timestamps to ISO-8601 UTC strings."""
    if timestamp is None:
        return None
    dt = _coerce_gmt_datetime(timestamp)
    if dt is None:
        return None
    return dt.isoformat().replace("+00:00", "Z")


def _sleep_stage_name(activity_level: Any) -> str:  # noqa: ANN401
    """Map Garmin sleep level codes to stable stage names."""
    mapping = {
        0: "deep",
        1: "light",
        2: "rem",
        3: "awake",
    }
    stage_code = _coerce_integral_int(activity_level)
    if stage_code is None:
        return f"unknown_{activity_level}"
    return mapping.get(stage_code, f"unknown_{activity_level}")


def _breathing_disruption_level(value: Any) -> str:  # noqa: ANN401
    """Map Garmin breathing disruption codes to readable labels."""
    mapping = {
        0: "normal",
        1: "mild",
        2: "moderate",
        3: "severe",
        255: "unavailable",
    }
    severity_code = _coerce_integral_int(value)
    if severity_code is None:
        return f"unknown_{value}"
    return mapping.get(severity_code, f"unknown_{value}")


def _duration_between(start: Any, end: Any) -> int | None:  # noqa: ANN401
    """Return the number of seconds between two Garmin timestamps."""
    if start is None or end is None:
        return None
    start_dt = _coerce_gmt_datetime(start)
    end_dt = _coerce_gmt_datetime(end)
    if start_dt is None or end_dt is None:
        return None
    return int((end_dt - start_dt).total_seconds())


def _build_stage_segments(levels: Any) -> list[dict[str, Any]]:  # noqa: ANN401
    """Normalize raw sleep level segments for the timeline view."""
    if not isinstance(levels, list):
        return []

    segments: list[dict[str, Any]] = []
    for item in levels:
        if not isinstance(item, dict):
            continue
        start = item.get("start_gmt")
        end = item.get("end_gmt")
        segments.append(
            {
                "stage": _sleep_stage_name(item.get("activity_level")),
                "start_gmt": _format_gmt_timestamp(start),
                "end_gmt": _format_gmt_timestamp(end),
                "duration_seconds": _duration_between(start, end),
            }
        )
    return segments


def _build_breathing_segments(items: Any) -> list[dict[str, Any]]:  # noqa: ANN401
    """Normalize breathing disruption segments for the timeline view."""
    if not isinstance(items, list):
        return []

    segments: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        segments.append(
            {
                "level": _breathing_disruption_level(item.get("value")),
                "severity_code": item.get("value"),
                "start_gmt": _format_gmt_timestamp(item.get("start_gmt")),
                "end_gmt": _format_gmt_timestamp(item.get("end_gmt")),
            }
        )
    return segments


def _build_numeric_series(items: Any, value_key: str, timestamp_key: str) -> list[dict[str, Any]]:  # noqa: ANN401
    """Normalize Garmin time-series points into timestamp/value objects."""
    if not isinstance(items, list):
        return []

    series: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        series.append(
            {
                "timestamp_gmt": _format_gmt_timestamp(item.get(timestamp_key)),
                "value": item.get(value_key),
            }
        )
    return series


def _build_restless_events(items: Any) -> list[dict[str, Any]]:  # noqa: ANN401
    """Normalize sleep restless moment events."""
    if not isinstance(items, list):
        return []

    events: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        events.append(
            {
                "timestamp_gmt": _format_gmt_timestamp(item.get("start_gmt")),
                "value": item.get("value"),
            }
        )
    return events


def _build_movement_events(items: Any) -> list[dict[str, Any]]:  # noqa: ANN401
    """Normalize sleep movement intervals."""
    if not isinstance(items, list):
        return []

    events: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        start = item.get("start_gmt")
        end = item.get("end_gmt")
        events.append(
            {
                "start_gmt": _format_gmt_timestamp(start),
                "end_gmt": _format_gmt_timestamp(end),
                "activity_level": item.get("activity_level"),
                "duration_seconds": _duration_between(start, end),
            }
        )
    return events


def _build_respiration_averages(items: Any) -> list[dict[str, Any]]:  # noqa: ANN401
    """Normalize respiration aggregate buckets."""
    if not isinstance(items, list):
        return []

    averages: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        averages.append(
            {
                "epoch_end_timestamp_gmt": _format_gmt_timestamp(item.get("epoch_end_timestamp_gmt")),
                "average_value": item.get("respiration_average_value"),
                "high_value": item.get("respiration_high_value"),
                "low_value": item.get("respiration_low_value"),
            }
        )
    return averages


def _build_spo2_summary(summary: Any) -> dict[str, Any]:  # noqa: ANN401
    """Normalize Garmin sleep SpO2 summary fields."""
    if not isinstance(summary, dict):
        return {
            "sleep_measurement_start_gmt": None,
            "sleep_measurement_end_gmt": None,
            "average_spo2": None,
            "average_spo2_hr": None,
            "lowest_spo2": None,
            "alert_threshold_value": None,
            "number_of_events_below_threshold": None,
            "duration_of_events_below_threshold": None,
        }

    return {
        "sleep_measurement_start_gmt": _format_gmt_timestamp(summary.get("sleep_measurement_start_gmt")),
        "sleep_measurement_end_gmt": _format_gmt_timestamp(summary.get("sleep_measurement_end_gmt")),
        "average_spo2": summary.get("average_spo_2", summary.get("average_sp_o_2")),
        "average_spo2_hr": summary.get("average_spo2_hr", summary.get("average_sp_o_2_hr")),
        "lowest_spo2": summary.get("lowest_spo2", summary.get("lowest_sp_o_2")),
        "alert_threshold_value": summary.get("alert_threshold_value"),
        "number_of_events_below_threshold": summary.get("number_of_events_below_threshold"),
        "duration_of_events_below_threshold": summary.get("duration_of_events_below_threshold"),
    }


def _duration_seconds(data: dict[str, Any]) -> int:
    """Calculate total sleep duration from stage seconds."""
    sleep_dto = data.get("daily_sleep_dto", {})
    if not isinstance(sleep_dto, dict):
        return 0
    return (
        int(sleep_dto.get("deep_sleep_seconds") or 0)
        + int(sleep_dto.get("light_sleep_seconds") or 0)
        + int(sleep_dto.get("rem_sleep_seconds") or 0)
    )


def build_sleep_summary_view(target_date: date, data: dict[str, Any]) -> dict[str, Any]:
    """Build the normalized summary sleep view."""
    sleep_dto = data.get("daily_sleep_dto", {})
    sleep_scores = sleep_dto.get("sleep_scores", {}) if isinstance(sleep_dto, dict) else {}
    overall = sleep_scores.get("overall", {}) if isinstance(sleep_scores, dict) else {}
    total_duration = sleep_scores.get("total_duration", {}) if isinstance(sleep_scores, dict) else {}
    stress = sleep_scores.get("stress", {}) if isinstance(sleep_scores, dict) else {}
    deep = sleep_scores.get("deep_percentage", {}) if isinstance(sleep_scores, dict) else {}
    light = sleep_scores.get("light_percentage", {}) if isinstance(sleep_scores, dict) else {}
    rem = sleep_scores.get("rem_percentage", {}) if isinstance(sleep_scores, dict) else {}
    awake_count = sleep_scores.get("awake_count", {}) if isinstance(sleep_scores, dict) else {}
    restlessness = sleep_scores.get("restlessness", {}) if isinstance(sleep_scores, dict) else {}
    duration_seconds = _duration_seconds(data)

    return {
        "date": str(target_date),
        "sleep_score": overall.get("value"),
        "quality": overall.get("qualifier_key"),
        "duration_seconds": duration_seconds,
        "total_sleep_hours": round(duration_seconds / 3600, 2) if duration_seconds else 0,
        "stages": {
            "deep_sleep_sec": sleep_dto.get("deep_sleep_seconds"),
            "light_sleep_sec": sleep_dto.get("light_sleep_seconds"),
            "rem_sleep_sec": sleep_dto.get("rem_sleep_seconds"),
            "awake_sleep_sec": sleep_dto.get("awake_sleep_seconds"),
        },
        "score_factors": {
            "overall": {
                "value": overall.get("value"),
                "qualifier_key": overall.get("qualifier_key"),
            },
            "duration": {
                "value_seconds": duration_seconds,
                "qualifier_key": total_duration.get("qualifier_key"),
                "optimal_start_seconds": total_duration.get("optimal_start"),
                "optimal_end_seconds": total_duration.get("optimal_end"),
            },
            "stress": {
                "value": sleep_dto.get("avg_sleep_stress"),
                "qualifier_key": stress.get("qualifier_key"),
                "optimal_start": stress.get("optimal_start"),
                "optimal_end": stress.get("optimal_end"),
            },
            "deep_sleep": {
                "value_seconds": sleep_dto.get("deep_sleep_seconds"),
                "percentage": deep.get("value"),
                "qualifier_key": deep.get("qualifier_key"),
                "optimal_start_percent": deep.get("optimal_start"),
                "optimal_end_percent": deep.get("optimal_end"),
                "ideal_start_seconds": deep.get("ideal_start_in_seconds"),
                "ideal_end_seconds": deep.get("ideal_end_in_seconds"),
            },
            "light_sleep": {
                "value_seconds": sleep_dto.get("light_sleep_seconds"),
                "percentage": light.get("value"),
                "qualifier_key": light.get("qualifier_key"),
                "optimal_start_percent": light.get("optimal_start"),
                "optimal_end_percent": light.get("optimal_end"),
                "ideal_start_seconds": light.get("ideal_start_in_seconds"),
                "ideal_end_seconds": light.get("ideal_end_in_seconds"),
            },
            "rem_sleep": {
                "value_seconds": sleep_dto.get("rem_sleep_seconds"),
                "percentage": rem.get("value"),
                "qualifier_key": rem.get("qualifier_key"),
                "optimal_start_percent": rem.get("optimal_start"),
                "optimal_end_percent": rem.get("optimal_end"),
                "ideal_start_seconds": rem.get("ideal_start_in_seconds"),
                "ideal_end_seconds": rem.get("ideal_end_in_seconds"),
            },
            "awake_restlessness": {
                "awake_count": sleep_dto.get("awake_count"),
                "awake_count_qualifier_key": awake_count.get("qualifier_key"),
                "awake_count_optimal_start": awake_count.get("optimal_start"),
                "awake_count_optimal_end": awake_count.get("optimal_end"),
                "restless_moments_count": data.get("restless_moments_count"),
                "restlessness_qualifier_key": restlessness.get("qualifier_key"),
                "restlessness_optimal_start": restlessness.get("optimal_start"),
                "restlessness_optimal_end": restlessness.get("optimal_end"),
            },
        },
        "recovery_metrics": {
            "avg_sleep_hr": sleep_dto.get("avg_heart_rate"),
            "resting_hr": data.get("resting_heart_rate"),
            "avg_overnight_hrv_ms": data.get("avg_overnight_hrv"),
            "hrv_status": data.get("hrv_status"),
            "body_battery_change": data.get("body_battery_change"),
            "avg_spo2_percent": sleep_dto.get("average_sp_o_2_value"),
            "min_spo2_percent": sleep_dto.get("lowest_sp_o_2_value"),
            "avg_respiration_brpm": sleep_dto.get("average_respiration_value"),
            "min_respiration_brpm": sleep_dto.get("lowest_respiration_value"),
            "avg_skin_temp_deviation_c": data.get("avg_skin_temp_deviation_c"),
        },
    }


def build_sleep_coach_view(target_date: date, data: dict[str, Any]) -> dict[str, Any]:
    """Build the normalized coach sleep view."""
    sleep_dto = data.get("daily_sleep_dto", {})
    sleep_need = sleep_dto.get("sleep_need", {}) if isinstance(sleep_dto, dict) else {}
    next_sleep_need = sleep_dto.get("next_sleep_need", {}) if isinstance(sleep_dto, dict) else {}
    sleep_alignment = sleep_dto.get("sleep_alignment", {}) if isinstance(sleep_dto, dict) else {}
    actual = sleep_need.get("actual") if isinstance(sleep_need, dict) else None
    baseline = sleep_need.get("baseline") if isinstance(sleep_need, dict) else None

    return {
        "date": str(target_date),
        "recommended_duration_min": actual,
        "baseline_duration_min": baseline,
        "change_from_baseline_min": actual - baseline if actual is not None and baseline is not None else None,
        "recommended_bedtime_range": {
            "start": _format_clock_minutes(sleep_need.get("recommended_bedtime_start_mins")),
            "end": _format_clock_minutes(sleep_need.get("recommended_bedtime_end_mins")),
        },
        "next_sleep_need": {
            "date": next_sleep_need.get("calendar_date"),
            "recommended_duration_min": next_sleep_need.get("actual"),
        },
        "circadian_status": sleep_alignment.get("status") if isinstance(sleep_alignment, dict) else None,
        "optimal_sleep_window": {
            "start": _format_clock_minutes(sleep_alignment.get("optimal_sleep_window_start_mins")),
            "end": _format_clock_minutes(sleep_alignment.get("optimal_sleep_window_end_mins")),
            "midpoint": _format_clock_minutes(sleep_alignment.get("optimal_sleep_window_midpoint_mins")),
        },
        "last_sleep_midpoint": _format_clock_minutes(sleep_alignment.get("last_sleep_midpoint_mins")),
        "sleep_need_baseline_mins": sleep_alignment.get("sleep_need_baseline_mins"),
        "actual_bedtime": _format_local_timestamp(sleep_dto.get("sleep_start_timestamp_local")),
        "actual_wake_time": _format_local_timestamp(sleep_dto.get("sleep_end_timestamp_local")),
        "insights": {
            "sleep_need_feedback": sleep_need.get("feedback"),
            "training_feedback": sleep_need.get("training_feedback"),
            "sleep_history_adjustment": sleep_need.get("sleep_history_adjustment"),
            "hrv_adjustment": sleep_need.get("hrv_adjustment"),
            "nap_adjustment": sleep_need.get("nap_adjustment"),
            "sleep_score_feedback": sleep_dto.get("sleep_score_feedback"),
            "sleep_score_insight": sleep_dto.get("sleep_score_insight"),
            "sleep_score_personalized_insight": sleep_dto.get("sleep_score_personalized_insight"),
        },
    }


def build_sleep_timeline_view(target_date: date, data: dict[str, Any]) -> dict[str, Any]:
    """Build the normalized full-detail timeline sleep view."""
    sleep_dto = data.get("daily_sleep_dto", {})
    return {
        "date": str(target_date),
        "sleep_window": {
            "sleep_start": _format_local_timestamp(sleep_dto.get("sleep_start_timestamp_local")),
            "sleep_end": _format_local_timestamp(sleep_dto.get("sleep_end_timestamp_local")),
        },
        "summary_metrics": {
            "avg_sleep_hr": sleep_dto.get("avg_heart_rate"),
            "resting_hr": data.get("resting_heart_rate"),
            "body_battery_change": data.get("body_battery_change"),
            "avg_spo2_percent": sleep_dto.get("average_sp_o_2_value"),
            "min_spo2_percent": sleep_dto.get("lowest_sp_o_2_value"),
            "avg_respiration_brpm": sleep_dto.get("average_respiration_value"),
            "min_respiration_brpm": sleep_dto.get("lowest_respiration_value"),
            "avg_overnight_hrv_ms": data.get("avg_overnight_hrv"),
            "hrv_status": data.get("hrv_status"),
            "restless_moments_count": data.get("restless_moments_count"),
            "breathing_disruption_severity": sleep_dto.get("breathing_disruption_severity"),
            "avg_skin_temp_deviation_c": data.get("avg_skin_temp_deviation_c"),
        },
        "segments": {
            "stage_segments": _build_stage_segments(data.get("sleep_levels")),
            "breathing_disruption_segments": _build_breathing_segments(data.get("breathing_disruption_data")),
        },
        "events": {
            "restless_moments": _build_restless_events(data.get("sleep_restless_moments")),
            "movement": _build_movement_events(data.get("sleep_movement")),
        },
        "series": {
            "heart_rate": _build_numeric_series(data.get("sleep_heart_rate"), "value", "start_gmt"),
            "body_battery": _build_numeric_series(data.get("sleep_body_battery"), "value", "start_gmt"),
            "stress": _build_numeric_series(data.get("sleep_stress"), "value", "start_gmt"),
            "hrv": _build_numeric_series(data.get("hrv_data"), "value", "start_gmt"),
            "respiration": _build_numeric_series(
                data.get("wellness_epoch_respiration_data_dto_list"),
                "respiration_value",
                "start_time_gmt",
            ),
            "respiration_averages": _build_respiration_averages(data.get("wellness_epoch_respiration_averages_list")),
            "spo2": _build_numeric_series(
                data.get("wellness_epoch_sp_o_2_data_dto_list"),
                "spo_2_value",
                "start_time_gmt",
            ),
        },
        "summaries": {
            "spo2": _build_spo2_summary(data.get("wellness_sp_o_2_sleep_summary_dto")),
        },
    }


def select_sleep_view(target_date: date, data: dict[str, Any], view: str) -> dict[str, Any]:
    """Select one of the supported normalized sleep views."""
    if view == "coach":
        return build_sleep_coach_view(target_date, data)
    if view == "timeline":
        return build_sleep_timeline_view(target_date, data)
    return build_sleep_summary_view(target_date, data)
