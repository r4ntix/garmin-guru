"""Tests for normalized sleep views."""

from datetime import date

from garmin_cli.sleep_views import select_sleep_view


class TestSleepViews:
    """Tests for sleep view normalization helpers."""

    def test_coach_view_degrades_on_invalid_time_fields(self) -> None:
        """Invalid coach timing fields should not crash view selection."""
        payload = {
            "daily_sleep_dto": {
                "sleep_need": {
                    "actual": 460,
                    "baseline": 480,
                    "recommended_bedtime_start_mins": "",
                    "recommended_bedtime_end_mins": "bad",
                },
                "sleep_alignment": {
                    "status": "ALIGNED",
                    "optimal_sleep_window_start_mins": "oops",
                    "optimal_sleep_window_end_mins": None,
                    "optimal_sleep_window_midpoint_mins": "210",
                    "last_sleep_midpoint_mins": "bad",
                },
                "sleep_start_timestamp_local": "bad",
                "sleep_end_timestamp_local": None,
            }
        }

        result = select_sleep_view(date(2026, 3, 11), payload, "coach")

        assert result["recommended_duration_min"] == 460
        assert result["change_from_baseline_min"] == -20
        assert result["recommended_bedtime_range"]["start"] is None
        assert result["recommended_bedtime_range"]["end"] is None
        assert result["optimal_sleep_window"]["start"] is None
        assert result["optimal_sleep_window"]["end"] is None
        assert result["optimal_sleep_window"]["midpoint"] == "03:30"
        assert result["last_sleep_midpoint"] is None
        assert result["actual_bedtime"] is None
        assert result["actual_wake_time"] is None

    def test_coach_view_rejects_fractional_minute_offsets(self) -> None:
        """Fractional minute offsets should degrade to null instead of truncating."""
        payload = {
            "daily_sleep_dto": {
                "sleep_need": {
                    "recommended_bedtime_start_mins": "210.7",
                    "recommended_bedtime_end_mins": 450.5,
                },
                "sleep_alignment": {
                    "optimal_sleep_window_start_mins": -30.2,
                    "optimal_sleep_window_end_mins": "450.0",
                    "optimal_sleep_window_midpoint_mins": "210.7",
                    "last_sleep_midpoint_mins": 206.1,
                },
            }
        }

        result = select_sleep_view(date(2026, 3, 11), payload, "coach")

        assert result["recommended_bedtime_range"]["start"] is None
        assert result["recommended_bedtime_range"]["end"] is None
        assert result["optimal_sleep_window"]["start"] is None
        assert result["optimal_sleep_window"]["end"] == "07:30"
        assert result["optimal_sleep_window"]["midpoint"] is None
        assert result["last_sleep_midpoint"] is None

    def test_timeline_view_degrades_on_invalid_stage_and_timestamp_fields(self) -> None:
        """Invalid timeline fields should keep structure without crashing."""
        payload = {
            "daily_sleep_dto": {
                "sleep_start_timestamp_local": "bad",
                "sleep_end_timestamp_local": "also-bad",
            },
            "sleep_levels": [
                {
                    "activity_level": "oops",
                    "start_gmt": "not-a-timestamp",
                    "end_gmt": "2026-03-10T15:10:00",
                }
            ],
            "breathing_disruption_data": [
                {
                    "value": "bad",
                    "start_gmt": "2026-03-10T16:00:00",
                    "end_gmt": "not-a-timestamp",
                }
            ],
            "sleep_restless_moments": [{"value": 1, "start_gmt": "not-a-timestamp"}],
            "sleep_movement": [
                {
                    "start_gmt": "2026-03-10T14:01:00.0",
                    "end_gmt": "not-a-timestamp",
                    "activity_level": 6.52,
                }
            ],
            "sleep_heart_rate": [{"value": 61, "start_gmt": "not-a-timestamp"}],
            "wellness_epoch_respiration_data_dto_list": [
                {"start_time_gmt": "1773154920000", "respiration_value": 18.0}
            ],
            "wellness_epoch_sp_o_2_data_dto_list": [{"start_time_gmt": "bad", "spo_2_value": 96.0}],
            "wellness_sp_o_2_sleep_summary_dto": {
                "sleep_measurement_start_gmt": "bad",
                "sleep_measurement_end_gmt": "2026-03-10T23:50:00.0",
                "average_sp_o_2": 96.0,
            },
        }

        result = select_sleep_view(date(2026, 3, 11), payload, "timeline")

        assert result["sleep_window"]["sleep_start"] is None
        assert result["sleep_window"]["sleep_end"] is None
        assert result["segments"]["stage_segments"][0]["stage"] == "unknown_oops"
        assert result["segments"]["stage_segments"][0]["start_gmt"] is None
        assert result["segments"]["stage_segments"][0]["end_gmt"] == "2026-03-10T15:10:00Z"
        assert result["segments"]["stage_segments"][0]["duration_seconds"] is None
        assert result["segments"]["breathing_disruption_segments"][0]["level"] == "unknown_bad"
        assert result["segments"]["breathing_disruption_segments"][0]["end_gmt"] is None
        assert result["events"]["restless_moments"][0]["timestamp_gmt"] is None
        assert result["events"]["movement"][0]["start_gmt"] == "2026-03-10T14:01:00Z"
        assert result["events"]["movement"][0]["end_gmt"] is None
        assert result["events"]["movement"][0]["duration_seconds"] is None
        assert result["series"]["heart_rate"][0]["timestamp_gmt"] is None
        assert result["series"]["respiration"][0]["timestamp_gmt"] == "2026-03-10T15:02:00Z"
        assert result["series"]["spo2"][0]["timestamp_gmt"] is None
        assert result["summaries"]["spo2"]["sleep_measurement_start_gmt"] is None
        assert result["summaries"]["spo2"]["sleep_measurement_end_gmt"] == "2026-03-10T23:50:00Z"

    def test_timeline_view_preserves_unknown_fractional_enum_codes(self) -> None:
        """Fractional enum codes should degrade to unknown labels instead of truncating."""
        payload = {
            "sleep_levels": [
                {
                    "activity_level": 3.7,
                    "start_gmt": "2026-03-10T15:00:00",
                    "end_gmt": "2026-03-10T15:10:00",
                },
                {
                    "activity_level": "3.0",
                    "start_gmt": "2026-03-10T15:10:00",
                    "end_gmt": "2026-03-10T15:20:00",
                },
            ],
            "breathing_disruption_data": [
                {
                    "value": "2.2",
                    "start_gmt": "2026-03-10T16:00:00",
                    "end_gmt": "2026-03-10T16:10:00",
                },
                {
                    "value": 255.0,
                    "start_gmt": "2026-03-10T16:10:00",
                    "end_gmt": "2026-03-10T16:20:00",
                },
            ],
        }

        result = select_sleep_view(date(2026, 3, 11), payload, "timeline")

        assert result["segments"]["stage_segments"][0]["stage"] == "unknown_3.7"
        assert result["segments"]["stage_segments"][1]["stage"] == "awake"
        assert result["segments"]["breathing_disruption_segments"][0]["level"] == "unknown_2.2"
        assert result["segments"]["breathing_disruption_segments"][1]["level"] == "unavailable"

    def test_summary_view_degrades_on_missing_nested_objects(self) -> None:
        """Missing nested summary objects should still produce a stable payload."""
        payload = {
            "daily_sleep_dto": {
                "deep_sleep_seconds": 1200,
                "light_sleep_seconds": 2400,
                "rem_sleep_seconds": 600,
                "sleep_scores": None,
            }
        }

        result = select_sleep_view(date(2026, 3, 11), payload, "summary")

        assert result["sleep_score"] is None
        assert result["quality"] is None
        assert result["duration_seconds"] == 4200
        assert result["stages"]["deep_sleep_sec"] == 1200
        assert result["score_factors"]["overall"]["value"] is None
