"""Tests for health CLI commands."""

import json
from argparse import Namespace
from datetime import date

from garmin_cli.cli.commands.health import HealthCommand

SAMPLE_SLEEP_DATA = {
    "body_battery_change": 77,
    "resting_heart_rate": 47,
    "avg_overnight_hrv": 74.0,
    "avg_skin_temp_deviation_c": 0.6,
    "hrv_status": "UNBALANCED",
    "restless_moments_count": 39,
    "breathing_disruption_data": [
        {
            "value": 1,
            "start_gmt": 1773158400000,
            "end_gmt": 1773159000000,
        }
    ],
    "sleep_heart_rate": [
        {"value": 61, "start_gmt": 1773154800000},
        {"value": 58, "start_gmt": 1773154920000},
    ],
    "sleep_body_battery": [
        {"value": 13, "start_gmt": 1773154800000},
        {"value": 14, "start_gmt": 1773154980000},
    ],
    "sleep_stress": [
        {"value": 16, "start_gmt": 1773154800000},
        {"value": 20, "start_gmt": 1773154980000},
    ],
    "hrv_data": [
        {"value": 64.0, "start_gmt": 1773154917000},
        {"value": 72.0, "start_gmt": 1773155217000},
    ],
    "sleep_levels": [
        {
            "activity_level": 0,
            "start_gmt": "2026-03-10T15:00:00",
            "end_gmt": "2026-03-10T15:10:00",
        },
        {
            "activity_level": 3,
            "start_gmt": "2026-03-10T15:10:00",
            "end_gmt": "2026-03-10T15:15:00",
        },
    ],
    "sleep_movement": [
        {
            "start_gmt": "2026-03-10T14:01:00.0",
            "end_gmt": "2026-03-10T14:02:00.0",
            "activity_level": 6.52,
        }
    ],
    "sleep_restless_moments": [
        {"value": 1, "start_gmt": 1773156148000},
        {"value": 1, "start_gmt": 1773156508000},
    ],
    "wellness_epoch_respiration_averages_list": [
        {
            "epoch_end_timestamp_gmt": 1773158400000,
            "respiration_average_value": 13.66,
            "respiration_high_value": 18.0,
            "respiration_low_value": 7.0,
        }
    ],
    "wellness_epoch_respiration_data_dto_list": [
        {"start_time_gmt": 1773154888000, "respiration_value": 17.0},
        {"start_time_gmt": 1773154920000, "respiration_value": 18.0},
    ],
    "wellness_epoch_sp_o_2_data_dto_list": [
        {"start_time_gmt": 1773154920000, "spo_2_value": 96.0},
        {"start_time_gmt": 1773155040000, "spo_2_value": 95.0},
    ],
    "wellness_sp_o_2_sleep_summary_dto": {
        "sleep_measurement_start_gmt": "2026-03-10T15:02:00.0",
        "sleep_measurement_end_gmt": "2026-03-10T23:50:00.0",
        "alert_threshold_value": None,
        "number_of_events_below_threshold": None,
        "duration_of_events_below_threshold": None,
        "average_sp_o_2": 96.0,
        "average_sp_o_2_hr": 54.0,
        "lowest_sp_o_2": 76,
    },
    "daily_sleep_dto": {
        "id": 123,
        "deep_sleep_seconds": 4380,
        "light_sleep_seconds": 18900,
        "rem_sleep_seconds": 7860,
        "awake_sleep_seconds": 600,
        "awake_count": 1,
        "avg_heart_rate": 54,
        "avg_sleep_stress": 13.0,
        "average_sp_o_2_value": 96,
        "lowest_sp_o_2_value": 76,
        "highest_sp_o_2_value": 99,
        "average_respiration_value": 13,
        "lowest_respiration_value": 8,
        "highest_respiration_value": 17,
        "breathing_disruption_severity": "MILD",
        "sleep_start_timestamp_local": 1773183660000,
        "sleep_end_timestamp_local": 1773215400000,
        "sleep_scores": {
            "overall": {"value": 92, "qualifier_key": "EXCELLENT"},
            "total_duration": {"qualifier_key": "EXCELLENT", "optimal_start": 28800.0, "optimal_end": 28800.0},
            "stress": {"qualifier_key": "EXCELLENT", "optimal_start": 0.0, "optimal_end": 15.0},
            "awake_count": {"qualifier_key": "EXCELLENT", "optimal_start": 0.0, "optimal_end": 1.0},
            "rem_percentage": {
                "value": 25,
                "qualifier_key": "EXCELLENT",
                "optimal_start": 21.0,
                "optimal_end": 31.0,
                "ideal_start_in_seconds": 6539.4,
                "ideal_end_in_seconds": 9653.4,
            },
            "restlessness": {"qualifier_key": "EXCELLENT", "optimal_start": 0.0, "optimal_end": 5.0},
            "light_percentage": {
                "value": 61,
                "qualifier_key": "GOOD",
                "optimal_start": 30.0,
                "optimal_end": 64.0,
                "ideal_start_in_seconds": 9342.0,
                "ideal_end_in_seconds": 19929.6,
            },
            "deep_percentage": {
                "value": 14,
                "qualifier_key": "FAIR",
                "optimal_start": 16.0,
                "optimal_end": 33.0,
                "ideal_start_in_seconds": 4982.4,
                "ideal_end_in_seconds": 10276.2,
            },
        },
        "sleep_need": {
            "actual": 460,
            "baseline": 480,
            "feedback": "DECREASED",
            "training_feedback": "CHRONIC",
            "sleep_history_adjustment": "DECREASING",
            "hrv_adjustment": "NO_CHANGE",
            "nap_adjustment": "NO_CHANGE",
            "recommended_bedtime_start_mins": 1390,
            "recommended_bedtime_end_mins": 1410,
        },
        "next_sleep_need": {
            "calendar_date": "2026-03-12",
            "actual": 460,
        },
        "sleep_alignment": {
            "status": "ALIGNED",
            "sleep_need_baseline_mins": 480,
            "optimal_sleep_window_start_mins": -30,
            "optimal_sleep_window_end_mins": 450,
            "optimal_sleep_window_midpoint_mins": 210,
            "last_sleep_midpoint_mins": 206,
        },
        "sleep_score_feedback": "POSITIVE_OPTIMAL_STRUCTURE",
        "sleep_score_insight": "NONE",
        "sleep_score_personalized_insight": "STRESS_POS_EXCELLENT_OR_GOOD_SLEEP_VERY_STRESSFUL_DAY",
    },
}

SAMPLE_HEALTH_STATUS_DATA = {
    "calendar_date": "2026-03-11",
    "create_timestamp_utc": "REDACTED",
    "update_timestamp_utc": "REDACTED",
    "outliers_count": 0,
    "metrics": [
        {
            "type": "HRV",
            "value": 74.0,
            "baseline_lower_limit": 63.0,
            "baseline_upper_limit": 82.0,
            "status": "IN_RANGE",
            "percentage": 58.0,
            "feedback_key": "LHA_OFF_YOUR_BASELINE_FEEDBACK_HRV_IN_RANGE",
        },
        {
            "type": "HR",
            "value": 54.0,
            "baseline_lower_limit": 52.0,
            "baseline_upper_limit": 59.0,
            "status": "IN_RANGE",
            "percentage": 29.0,
            "feedback_key": "LHA_OFF_YOUR_BASELINE_FEEDBACK_HEART_RATE_IN_RANGE",
        },
        {
            "type": "SPO2",
            "value": 96.0,
            "baseline_lower_limit": 90.0,
            "baseline_upper_limit": 100.0,
            "status": "IN_RANGE",
            "percentage": 60.0,
            "feedback_key": "LHA_OFF_YOUR_BASELINE_FEEDBACK_BLOOD_OXYGEN_IN_RANGE",
        },
        {
            "type": "SKIN_TEMP_C",
            "value": 0.6,
            "baseline_lower_limit": -0.8,
            "baseline_upper_limit": 0.7,
            "status": "IN_RANGE",
            "percentage": 93.0,
            "feedback_key": "LHA_OFF_YOUR_BASELINE_FEEDBACK_SKIN_TEMPERATURE_IN_RANGE",
        },
        {
            "type": "RESPIRATION",
            "value": 13.8,
            "baseline_lower_limit": 12.9,
            "baseline_upper_limit": 14.6,
            "status": "IN_RANGE",
            "percentage": 53.0,
            "feedback_key": "LHA_OFF_YOUR_BASELINE_FEEDBACK_RESPIRATION_RATE_IN_RANGE",
        },
        {
            "type": "SKIN_TEMP_F",
            "value": 1.1,
            "baseline_lower_limit": -1.4,
            "baseline_upper_limit": 1.3,
            "status": "IN_RANGE",
            "percentage": 93.0,
            "feedback_key": "LHA_OFF_YOUR_BASELINE_FEEDBACK_SKIN_TEMPERATURE_IN_RANGE",
        },
    ],
}

SAMPLE_HEALTH_STATUS_RANGE = [
    {
        "calendar_date": "2026-03-10",
        "create_timestamp_utc": "REDACTED",
        "update_timestamp_utc": "REDACTED",
        "outliers_count": 1,
        "metrics": [
            {
                "type": "HRV",
                "value": 75.0,
                "baseline_lower_limit": 63.0,
                "baseline_upper_limit": 81.0,
                "status": "IN_RANGE",
                "percentage": 67.0,
                "feedback_key": "LHA_OFF_YOUR_BASELINE_FEEDBACK_HRV_IN_RANGE",
            }
        ],
    },
    {
        "calendar_date": "2026-03-11",
        "create_timestamp_utc": "REDACTED",
        "update_timestamp_utc": "REDACTED",
        "outliers_count": 0,
        "metrics": [
            {
                "type": "HRV",
                "value": 74.0,
                "baseline_lower_limit": 63.0,
                "baseline_upper_limit": 82.0,
                "status": "IN_RANGE",
                "percentage": 58.0,
                "feedback_key": "LHA_OFF_YOUR_BASELINE_FEEDBACK_HRV_IN_RANGE",
            }
        ],
    },
]

SAMPLE_HRV_DATA = {
    "hrv_summary": {
        "weekly_avg": 80,
        "last_night_avg": 74,
        "baseline": {
            "balanced_low": 68,
            "balanced_upper": 79,
        },
        "status": "UNBALANCED",
        "feedback_phrase": "HRV_UNBALANCED_5",
    }
}

SAMPLE_HRV_SHIFTED_DATA = {
    "hrv_summary": {
        "weekly_avg": 79,
        "last_night_avg": 75,
        "baseline": {
            "balanced_low": 67,
            "balanced_upper": 78,
        },
        "status": "BALANCED",
        "feedback_phrase": "HRV_BALANCED_6",
    }
}

SAMPLE_HRV_RANGE = [
    {
        "calendar_date": date(2026, 3, 10),
        "weekly_avg": 79,
        "last_night_avg": 75,
        "baseline": {"balanced_low": 68, "balanced_upper": 80},
        "status": "BALANCED",
        "feedback_phrase": "HRV_BALANCED_6",
    },
    {
        "calendar_date": date(2026, 3, 11),
        "weekly_avg": 80,
        "last_night_avg": 74,
        "baseline": {"balanced_low": 68, "balanced_upper": 79},
        "status": "UNBALANCED",
        "feedback_phrase": "HRV_UNBALANCED_5",
    },
]


class FakeGarminClient:
    """Minimal Garmin client stub for health command tests."""

    def get_sleep(self, target_date: date) -> dict:
        """Return deterministic sleep data."""
        assert target_date == date(2026, 3, 11)
        return SAMPLE_SLEEP_DATA

    def get_health_status_summary(self, target_date: date) -> dict:
        """Return deterministic health status data."""
        assert target_date == date(2026, 3, 11)
        return SAMPLE_HEALTH_STATUS_DATA

    def get_health_status_range(self, start_date: date, end_date: date) -> list[dict]:
        """Return deterministic health status range data."""
        assert start_date == date(2026, 3, 10)
        assert end_date == date(2026, 3, 11)
        return SAMPLE_HEALTH_STATUS_RANGE

    def get_hrv(self, target_date: date) -> dict:
        """Return deterministic HRV detail data."""
        assert target_date == date(2026, 3, 11)
        return SAMPLE_HRV_DATA

    def get_hrv_range(self, start_date: date, end_date: date) -> list[dict]:
        """Return deterministic HRV range data."""
        assert start_date == date(2026, 3, 10)
        assert end_date == date(2026, 3, 11)
        return SAMPLE_HRV_RANGE


class FakeGarminClientWithoutHrvEnrichment(FakeGarminClient):
    """Garmin client stub where optional HRV enrichment is unavailable."""

    def get_hrv(self, target_date: date) -> dict:
        """Simulate an auxiliary HRV fetch failure."""
        raise RuntimeError(f"HRV enrichment unavailable for {target_date}")

    def get_hrv_range(self, start_date: date, end_date: date) -> list[dict]:
        """Simulate an auxiliary HRV range fetch failure."""
        raise RuntimeError(f"HRV range enrichment unavailable for {start_date}..{end_date}")


class FakeGarminClientWithShiftedStatusDate(FakeGarminClient):
    """Garmin client stub where Garmin returns a different summary date."""

    def get_health_status_summary(self, target_date: date) -> dict:
        """Return deterministic health status data with a mismatched date."""
        payload = dict(SAMPLE_HEALTH_STATUS_DATA)
        payload["calendar_date"] = "2026-03-10"
        return payload

    def get_hrv(self, target_date: date) -> dict:
        """Return HRV detail data aligned with the shifted payload date."""
        assert target_date == date(2026, 3, 10)
        return SAMPLE_HRV_SHIFTED_DATA


class FakeGarminClientWithInvalidStatusDate(FakeGarminClient):
    """Garmin client stub where Garmin returns an invalid summary date."""

    def get_health_status_summary(self, target_date: date) -> dict:
        """Return deterministic health status data with an invalid date value."""
        payload = dict(SAMPLE_HEALTH_STATUS_DATA)
        payload["calendar_date"] = "not-a-date"
        return payload


class FakeGarminClientWithInvalidRangeStatusDate(FakeGarminClient):
    """Garmin client stub where one range entry carries an invalid date."""

    def get_health_status_range(self, start_date: date, end_date: date) -> list[dict]:
        """Return deterministic range data with a malformed first date."""
        payloads = [dict(item) for item in SAMPLE_HEALTH_STATUS_RANGE]
        payloads[0]["calendar_date"] = "not-a-date"
        return payloads


class FakeGarminClientWithInvalidOutliers(FakeGarminClient):
    """Garmin client stub where Garmin returns a non-numeric outlier count."""

    def get_health_status_summary(self, target_date: date) -> dict:
        """Return deterministic health status data with an invalid outlier count."""
        payload = dict(SAMPLE_HEALTH_STATUS_DATA)
        payload["outliers_count"] = "unknown"
        return payload


class FakeGarminClientWithFractionalOutliers(FakeGarminClient):
    """Garmin client stub where Garmin returns a fractional outlier count."""

    def get_health_status_summary(self, target_date: date) -> dict:
        """Return deterministic health status data with a fractional outlier count."""
        payload = dict(SAMPLE_HEALTH_STATUS_DATA)
        payload["outliers_count"] = "0.5"
        return payload


class FakeGarminClientWithIntegralStringOutliers(FakeGarminClient):
    """Garmin client stub where Garmin encodes outliers as an integral float string."""

    def get_health_status_summary(self, target_date: date) -> dict:
        """Return deterministic health status data with an integral float-string outlier count."""
        payload = dict(SAMPLE_HEALTH_STATUS_DATA)
        payload["outliers_count"] = "3.0"
        return payload


class FakeGarminClientWithoutStatusData(FakeGarminClient):
    """Garmin client stub where health status data is unavailable."""

    def get_health_status_summary(self, target_date: date) -> dict:
        """Return no single-day health status payload."""
        return {}

    def get_health_status_range(self, start_date: date, end_date: date) -> list[dict]:
        """Return no range health status payload."""
        return []


class TestHealthSleepCommand:
    """Tests for `garmin-cli health sleep`."""

    def test_sleep_default_output_includes_new_summary_fields(self, monkeypatch, capsys) -> None:
        """Test the default sleep view shows the normalized summary fields."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(date=date(2026, 3, 11), json=False, raw_json=False, view="summary")
        command._sleep(args)

        output = capsys.readouterr().out
        assert "sleep_score: 92" in output
        assert "quality: EXCELLENT" in output
        assert "stages.deep_sleep_sec: 4380" in output
        assert "score_factors.duration.qualifier_key: EXCELLENT" in output
        assert "score_factors.awake_restlessness.restless_moments_count: 39" in output
        assert "recovery_metrics.avg_overnight_hrv_ms: 74.0" in output
        assert "recovery_metrics.avg_skin_temp_deviation_c: 0.6" in output

    def test_sleep_coach_view_outputs_verified_coach_fields(self, monkeypatch, capsys) -> None:
        """Test the coach view uses real Garmin fields and explicit derivations."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(date=date(2026, 3, 11), json=False, raw_json=False, view="coach")
        command._sleep(args)

        output = capsys.readouterr().out
        assert "recommended_duration_min: 460" in output
        assert "baseline_duration_min: 480" in output
        assert "change_from_baseline_min: -20" in output
        assert "recommended_bedtime_range.start: 23:10" in output
        assert "next_sleep_need.recommended_duration_min: 460" in output
        assert "circadian_status: ALIGNED" in output
        assert "actual_bedtime: 2026-03-10 23:01" in output
        assert "insights.training_feedback: CHRONIC" in output

    def test_sleep_timeline_view_outputs_full_detail_timeline(self, monkeypatch, capsys) -> None:
        """Test the timeline view exposes segments, events, series, and summaries."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(date=date(2026, 3, 11), json=False, raw_json=False, view="timeline")
        command._sleep(args)

        output = capsys.readouterr().out
        assert "segments.stage_segments[0].stage: deep" in output
        assert "segments.stage_segments[0].duration_seconds: 600" in output
        assert "segments.breathing_disruption_segments[0].level: mild" in output
        assert "events.movement[0].duration_seconds: 60" in output
        assert "events.restless_moments[0].value: 1" in output
        assert "series.heart_rate[0].value: 61" in output
        assert "series.body_battery[1].value: 14" in output
        assert "series.respiration_averages[0].average_value: 13.66" in output
        assert "summaries.spo2.average_spo2: 96.0" in output

    def test_sleep_json_follows_selected_view(self, monkeypatch, capsys) -> None:
        """Test --json serializes the selected structured view, not the raw payload."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(date=date(2026, 3, 11), json=True, raw_json=False, view="coach")
        command._sleep(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["recommended_duration_min"] == 460
        assert payload["circadian_status"] == "ALIGNED"
        assert payload["recommended_bedtime_range"]["start"] == "23:10"
        assert "daily_sleep_dto" not in payload

    def test_sleep_timeline_json_includes_full_series(self, monkeypatch, capsys) -> None:
        """Test timeline JSON includes normalized full-detail series data."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(date=date(2026, 3, 11), json=True, raw_json=False, view="timeline")
        command._sleep(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["segments"]["stage_segments"][0]["stage"] == "deep"
        assert payload["segments"]["stage_segments"][0]["start_gmt"] == "2026-03-10T15:00:00Z"
        assert payload["segments"]["stage_segments"][0]["end_gmt"] == "2026-03-10T15:10:00Z"
        assert payload["events"]["restless_moments"][0]["value"] == 1
        assert payload["events"]["movement"][0]["start_gmt"] == "2026-03-10T14:01:00Z"
        assert payload["events"]["movement"][0]["end_gmt"] == "2026-03-10T14:02:00Z"
        assert payload["series"]["heart_rate"][0]["timestamp_gmt"].endswith("Z")
        assert payload["series"]["respiration"][1]["value"] == 18.0
        assert payload["series"]["spo2"][0]["value"] == 96.0
        assert payload["summaries"]["spo2"]["sleep_measurement_start_gmt"] == "2026-03-10T15:02:00Z"
        assert payload["summaries"]["spo2"]["sleep_measurement_end_gmt"] == "2026-03-10T23:50:00Z"
        assert payload["summaries"]["spo2"]["lowest_spo2"] == 76

    def test_sleep_raw_json_outputs_normalized_payload(self, monkeypatch, capsys) -> None:
        """Test --raw-json preserves the raw normalized Garmin payload."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(date=date(2026, 3, 11), json=False, raw_json=True, view="coach")
        command._sleep(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["daily_sleep_dto"]["sleep_need"]["actual"] == 460
        assert payload["body_battery_change"] == 77


class TestHealthSpo2Command:
    """Tests for `garmin-cli health spo2`."""

    def test_spo2_output_reads_normalized_sleep_spo2_keys(self, monkeypatch, capsys) -> None:
        """Test the SpO2 command reads normalized sleep payload keys."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(date=date(2026, 3, 11), json=False)
        command._spo2(args)

        output = capsys.readouterr().out
        assert "date: 2026-03-11" in output
        assert "avg_spo2_percent: 96" in output
        assert "min_spo2_percent: 76" in output
        assert "max_spo2_percent: 99" in output


class TestHealthStatusCommand:
    """Tests for `garmin-cli health status`."""

    def test_status_default_output_uses_health_status_summary(self, monkeypatch, capsys) -> None:
        """Test the default status view uses the new health status resource."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="summary",
            metric=None,
            json=False,
            raw_json=False,
        )
        command._status(args)

        output = capsys.readouterr().out
        assert "date: 2026-03-11" in output
        assert "overall_status: IN_RANGE" in output
        assert "metrics.hrv.value: 74.0" in output
        assert "metrics.heart_rate.value: 54.0" in output
        assert "metrics.skin_temp.unit: celsius" in output
        assert "SKIN_TEMP_F" not in output

    def test_status_detail_view_includes_hrv_detail_fields(self, monkeypatch, capsys) -> None:
        """Test detail view merges HRV status and baseline data."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="detail",
            metric=None,
            json=False,
            raw_json=False,
        )
        command._status(args)

        output = capsys.readouterr().out
        assert "metrics.hrv.hrv_status: UNBALANCED" in output
        assert "metrics.hrv.hrv_weekly_avg_ms: 80" in output
        assert "metrics.hrv.hrv_status_baseline_low_ms: 68" in output
        assert "metrics.hrv.hrv_feedback_phrase: HRV_UNBALANCED_5" in output

    def test_status_detail_view_degrades_when_hrv_enrichment_fails(self, monkeypatch, capsys) -> None:
        """Test detail view still returns base metrics when optional HRV enrichment fails."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithoutHrvEnrichment)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="detail",
            metric=None,
            json=False,
            raw_json=False,
        )
        command._status(args)

        output = capsys.readouterr().out
        assert "metrics.hrv.value: 74.0" in output
        assert "metrics.hrv.hrv_status:" not in output
        assert "metrics.hrv.hrv_feedback_phrase:" not in output

    def test_status_metric_json_returns_single_metric_view(self, monkeypatch, capsys) -> None:
        """Test --metric returns a single metric structure."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="summary",
            metric="heart-rate",
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["metric"] == "heart_rate"
        assert payload["data"]["type"] == "HR"
        assert payload["data"]["baseline_lower_limit"] == 52.0
        assert payload["data"]["unit"] == "bpm"

    def test_status_single_day_prefers_payload_date(self, monkeypatch, capsys) -> None:
        """Test single-day outputs preserve Garmin's payload date when present."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithShiftedStatusDate)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="summary",
            metric=None,
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["date"] == "2026-03-10"

    def test_status_detail_view_aligns_hrv_enrichment_with_payload_date(self, monkeypatch, capsys) -> None:
        """Test detail view enriches HRV using Garmin's shifted payload date."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithShiftedStatusDate)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="detail",
            metric=None,
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["date"] == "2026-03-10"
        assert payload["metrics"]["hrv"]["hrv_status"] == "BALANCED"
        assert payload["metrics"]["hrv"]["hrv_weekly_avg_ms"] == 79
        assert payload["metrics"]["hrv"]["hrv_feedback_phrase"] == "HRV_BALANCED_6"

    def test_status_metric_hrv_aligns_enrichment_with_payload_date(self, monkeypatch, capsys) -> None:
        """Test single-day HRV metric view enriches using Garmin's shifted payload date."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithShiftedStatusDate)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="detail",
            metric="hrv",
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["date"] == "2026-03-10"
        assert payload["metric"] == "hrv"
        assert payload["data"]["hrv_status"] == "BALANCED"
        assert payload["data"]["hrv_status_baseline_low_ms"] == 67
        assert payload["data"]["hrv_feedback_phrase"] == "HRV_BALANCED_6"

    def test_status_single_day_invalid_payload_date_falls_back_to_request_date(self, monkeypatch, capsys) -> None:
        """Test single-day enrichment falls back to the requested date when Garmin returns an invalid date."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithInvalidStatusDate)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="detail",
            metric=None,
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["date"] == "2026-03-11"
        assert payload["metrics"]["hrv"]["hrv_status"] == "UNBALANCED"
        assert payload["metrics"]["hrv"]["hrv_weekly_avg_ms"] == 80

    def test_status_invalid_outliers_count_degrades_to_null_overall_status(self, monkeypatch, capsys) -> None:
        """Test invalid outlier counts do not crash summary rendering."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithInvalidOutliers)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="summary",
            metric=None,
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["date"] == "2026-03-11"
        assert payload["overall_status"] is None
        assert payload["outliers_count"] == "unknown"

    def test_status_fractional_outliers_count_degrades_to_null_overall_status(self, monkeypatch, capsys) -> None:
        """Test fractional outlier counts do not get truncated into valid states."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithFractionalOutliers)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="summary",
            metric=None,
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["date"] == "2026-03-11"
        assert payload["overall_status"] is None
        assert payload["outliers_count"] == "0.5"

    def test_status_integral_float_string_outliers_count_still_derives_status(self, monkeypatch, capsys) -> None:
        """Test integral float strings remain accepted for Garmin count fields."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithIntegralStringOutliers)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="summary",
            metric=None,
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["date"] == "2026-03-11"
        assert payload["overall_status"] == "HAS_OUTLIERS"
        assert payload["outliers_count"] == "3.0"

    def test_status_metric_hrv_json_degrades_when_enrichment_fails(self, monkeypatch, capsys) -> None:
        """Test HRV metric view still returns base metric data when enrichment fails."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithoutHrvEnrichment)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="summary",
            metric="hrv",
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["metric"] == "hrv"
        assert payload["data"]["value"] == 74.0
        assert payload["data"]["status"] == "IN_RANGE"
        assert "hrv_status" not in payload["data"]

    def test_status_raw_json_outputs_normalized_payload(self, monkeypatch, capsys) -> None:
        """Test --raw-json preserves the raw normalized health status payload."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="summary",
            metric=None,
            json=False,
            raw_json=True,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["calendar_date"] == "2026-03-11"
        assert payload["metrics"][0]["type"] == "HRV"

    def test_status_range_default_outputs_daily_entries(self, monkeypatch, capsys) -> None:
        """Test range mode returns per-day summary entries."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=date(2026, 3, 10),
            end_date=date(2026, 3, 11),
            days=None,
            view="summary",
            metric=None,
            json=False,
            raw_json=False,
        )
        command._status(args)

        output = capsys.readouterr().out
        assert "start_date: 2026-03-10" in output
        assert "end_date: 2026-03-11" in output
        assert "entries[0].date: 2026-03-10" in output
        assert "entries[1].overall_status: IN_RANGE" in output

    def test_status_single_day_no_data_prints_standard_message(self, monkeypatch, capsys) -> None:
        """Test single-day mode prints a no-data message when Garmin returns nothing."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithoutStatusData)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=None,
            end_date=None,
            days=None,
            view="summary",
            metric=None,
            json=False,
            raw_json=False,
        )
        command._status(args)

        output = capsys.readouterr().out
        assert "No health status data available for this date." in output

    def test_status_range_no_data_prints_standard_message(self, monkeypatch, capsys) -> None:
        """Test range mode prints a no-data message when Garmin returns nothing."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithoutStatusData)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=date(2026, 3, 10),
            end_date=date(2026, 3, 11),
            days=None,
            view="summary",
            metric=None,
            json=False,
            raw_json=False,
        )
        command._status(args)

        output = capsys.readouterr().out
        assert "No health status data available for this date." in output

    def test_status_range_metric_json_outputs_series(self, monkeypatch, capsys) -> None:
        """Test range + metric returns a per-day metric series."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=date(2026, 3, 10),
            end_date=date(2026, 3, 11),
            days=None,
            view="summary",
            metric="hrv",
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["metric"] == "hrv"
        assert payload["series"][0]["date"] == "2026-03-10"
        assert payload["series"][0]["value"] == 75.0
        assert payload["series"][0]["hrv_status"] == "BALANCED"
        assert payload["series"][1]["hrv_status_baseline_upper_ms"] == 79

    def test_status_range_metric_json_degrades_when_hrv_enrichment_fails(self, monkeypatch, capsys) -> None:
        """Test range HRV metric output still returns the base series when enrichment fails."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithoutHrvEnrichment)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=date(2026, 3, 10),
            end_date=date(2026, 3, 11),
            days=None,
            view="summary",
            metric="hrv",
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["metric"] == "hrv"
        assert payload["series"][0]["date"] == "2026-03-10"
        assert payload["series"][0]["value"] == 75.0
        assert payload["series"][0]["status"] == "IN_RANGE"
        assert "hrv_status" not in payload["series"][0]

    def test_status_range_summary_invalid_payload_date_degrades_to_null(self, monkeypatch, capsys) -> None:
        """Test malformed range dates do not leak non-ISO strings into summary output."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithInvalidRangeStatusDate)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=date(2026, 3, 10),
            end_date=date(2026, 3, 11),
            days=None,
            view="summary",
            metric=None,
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["entries"][0]["date"] is None
        assert payload["entries"][1]["date"] == "2026-03-11"

    def test_status_range_metric_invalid_payload_date_degrades_to_null(self, monkeypatch, capsys) -> None:
        """Test malformed range dates do not leak non-ISO strings into metric series output."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClientWithInvalidRangeStatusDate)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=date(2026, 3, 10),
            end_date=date(2026, 3, 11),
            days=None,
            view="summary",
            metric="hrv",
            json=True,
            raw_json=False,
        )
        command._status(args)

        payload = json.loads(capsys.readouterr().out)
        assert payload["series"][0]["date"] is None
        assert payload["series"][1]["date"] == "2026-03-11"

    def test_status_range_detail_is_rejected(self, monkeypatch, capsys) -> None:
        """Test range mode rejects unsupported detail view."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=date(2026, 3, 10),
            end_date=date(2026, 3, 11),
            days=None,
            view="detail",
            metric=None,
            json=False,
            raw_json=False,
        )

        try:
            command._status(args)
        except SystemExit as exc:
            assert exc.code == 1
        else:
            raise AssertionError("Expected SystemExit for unsupported range detail view")

        output = capsys.readouterr().out
        assert "Error: --view detail is not supported for date ranges." in output

    def test_status_rejects_date_and_range_combination(self, monkeypatch, capsys) -> None:
        """Test single-day and range selectors are mutually exclusive."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=date(2026, 3, 11),
            start_date=date(2026, 3, 10),
            end_date=date(2026, 3, 11),
            days=None,
            view="summary",
            metric=None,
            json=False,
            raw_json=False,
        )

        try:
            command._status(args)
        except SystemExit as exc:
            assert exc.code == 1
        else:
            raise AssertionError("Expected SystemExit for invalid selector combination")

        output = capsys.readouterr().out
        assert "Error: --date cannot be combined with --start-date/--end-date or --days." in output

    def test_status_rejects_days_and_explicit_range_combination(self, monkeypatch, capsys) -> None:
        """Test relative and explicit range selectors are mutually exclusive."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=date(2026, 3, 10),
            end_date=date(2026, 3, 11),
            days=7,
            view="summary",
            metric=None,
            json=False,
            raw_json=False,
        )

        try:
            command._status(args)
        except SystemExit as exc:
            assert exc.code == 1
        else:
            raise AssertionError("Expected SystemExit for conflicting range selectors")

        output = capsys.readouterr().out
        assert "Error: --days cannot be combined with --start-date/--end-date." in output

    def test_status_rejects_non_positive_days(self, monkeypatch, capsys) -> None:
        """Test --days must be strictly positive."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=None,
            end_date=None,
            days=0,
            view="summary",
            metric=None,
            json=False,
            raw_json=False,
        )

        try:
            command._status(args)
        except SystemExit as exc:
            assert exc.code == 1
        else:
            raise AssertionError("Expected SystemExit for non-positive --days")

        output = capsys.readouterr().out
        assert "Error: --days must be a positive integer." in output

    def test_status_rejects_start_date_after_end_date(self, monkeypatch, capsys) -> None:
        """Test explicit date ranges must be ordered."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=date(2026, 3, 11),
            end_date=date(2026, 3, 10),
            days=None,
            view="summary",
            metric=None,
            json=False,
            raw_json=False,
        )

        try:
            command._status(args)
        except SystemExit as exc:
            assert exc.code == 1
        else:
            raise AssertionError("Expected SystemExit for reversed date range")

        output = capsys.readouterr().out
        assert "Error: --start-date must be on or before --end-date." in output

    def test_status_requires_end_date_when_start_date_is_present(self, monkeypatch, capsys) -> None:
        """Test explicit range selection requires both boundaries."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=date(2026, 3, 10),
            end_date=None,
            days=None,
            view="summary",
            metric=None,
            json=False,
            raw_json=False,
        )

        try:
            command._status(args)
        except SystemExit as exc:
            assert exc.code == 1
        else:
            raise AssertionError("Expected SystemExit for missing end date")

        output = capsys.readouterr().out
        assert "Error: --end-date is required when --start-date is provided." in output

    def test_status_requires_start_date_when_end_date_is_present(self, monkeypatch, capsys) -> None:
        """Test explicit range selection requires both boundaries."""
        monkeypatch.setattr("garmin_cli.cli.commands.health.GarminClient", FakeGarminClient)

        command = HealthCommand()
        args = Namespace(
            date=None,
            start_date=None,
            end_date=date(2026, 3, 11),
            days=None,
            view="summary",
            metric=None,
            json=False,
            raw_json=False,
        )

        try:
            command._status(args)
        except SystemExit as exc:
            assert exc.code == 1
        else:
            raise AssertionError("Expected SystemExit for missing start date")

        output = capsys.readouterr().out
        assert "Error: --start-date is required when --end-date is provided." in output
