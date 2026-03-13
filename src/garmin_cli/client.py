"""Garmin Connect API client with comprehensive data extraction."""

import dataclasses
import logging
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import garth
from garth import (
    Activity,
    BodyBatteryData,
    DailyHeartRate,
    DailyHRV,
    DailyHydration,
    DailyIntensityMinutes,
    DailySteps,
    DailyStress,
    DailySummary,
    HRVData,
    TrainingReadinessData,
    UserProfile,
    UserSettings,
    WeightData,
)
from garth.stats import DailySleep as DailySleepStats
from garth.utils import camel_to_snake_dict, remove_dto_suffix_from_dict

from .auth import GarminAuth, GarminRegion, create_auth

logger = logging.getLogger(__name__)


def dataclass_to_dict(obj: Any) -> dict[str, Any] | None:  # noqa: ANN401
    """
    Convert a dataclass instance to a dictionary with proper type annotations.

    This is a type-safe wrapper that provides proper return type annotations
    for pyright/mypy, unlike garth's asdict which lacks type annotations.

    Args:
        obj: A dataclass instance or None

    Returns:
        Dictionary representation of the dataclass, or None if input is None
    """
    if obj is None:
        return None
    if dataclasses.is_dataclass(obj):
        result: dict[str, Any] = {}
        for field in dataclasses.fields(obj):
            value = getattr(obj, field.name)
            if dataclasses.is_dataclass(value):
                result[field.name] = dataclass_to_dict(value)
            elif isinstance(value, list):
                result[field.name] = [
                    dataclass_to_dict(item) if dataclasses.is_dataclass(item) else item for item in value
                ]
            else:
                result[field.name] = value
        return result
    return None


def dataclass_list_to_dict(obj_list: list[Any] | None) -> list[dict[str, Any]]:
    """
    Convert a list of dataclass instances to a list of dictionaries.

    Args:
        obj_list: A list of dataclass instances or None

    Returns:
        List of dictionary representations
    """
    if obj_list is None:
        return []
    result: list[dict[str, Any]] = []
    for item in obj_list:
        d = dataclass_to_dict(item)
        if d is not None:
            result.append(d)
    return result


def normalize_dto_list_keys(data: dict[str, Any]) -> dict[str, Any]:
    """Normalize DTO list keys produced by split endpoints."""
    normalized: dict[str, Any] = {}
    for key, value in data.items():
        new_key = key[:-6] + "_dtos" if key.endswith("_dt_os") else key
        if isinstance(value, dict):
            normalized[new_key] = normalize_dto_list_keys(value)
        elif isinstance(value, list):
            normalized[new_key] = [
                normalize_dto_list_keys(item) if isinstance(item, dict) else item for item in value
            ]
        else:
            normalized[new_key] = value
    return normalized


def find_nested_measurements(data: Any) -> list[dict[str, Any]]:  # noqa: ANN401
    """Collect nested measurement dicts that expose systolic/diastolic values."""
    measurements: list[dict[str, Any]] = []

    if isinstance(data, dict):
        if data.get("systolic") is not None and data.get("diastolic") is not None:
            measurements.append(data)
        for value in data.values():
            measurements.extend(find_nested_measurements(value))
    elif isinstance(data, list):
        for item in data:
            measurements.extend(find_nested_measurements(item))

    return measurements


class GarminClient:
    """
    Comprehensive Garmin Connect API client.

    Provides methods to extract all available health and fitness data
    from Garmin Connect, with support for both International and China regions.

    This client wraps the garth library to provide a consistent interface
    and returns all data as dictionaries for easy serialization.
    """

    def __init__(
        self,
        auth: GarminAuth | None = None,
        region: GarminRegion | str = GarminRegion.INTERNATIONAL,
    ):
        """
        Initialize the Garmin client.

        Args:
            auth: Optional GarminAuth instance. If not provided, will be created
                  and will attempt to load saved tokens.
            region: Garmin region to use. Only used if auth is not provided.
        """
        self._region = GarminRegion(region) if isinstance(region, str) else region

        if auth is not None:
            self._auth = auth
        else:
            # Try to load saved tokens automatically
            self._auth = GarminAuth(region=self._region)
            self._auth.load_tokens()

    @property
    def auth(self) -> GarminAuth:
        """Get the authentication handler."""
        if self._auth is None:
            self._auth = GarminAuth(region=self._region)
        return self._auth

    @classmethod
    def from_credentials(
        cls,
        email: str,
        password: str,
        region: GarminRegion | str | None = None,
        auto_detect_region: bool = True,
        save_tokens: bool = True,
    ) -> "GarminClient":
        """
        Create a client and authenticate with credentials.

        Args:
            email: Garmin Connect email address
            password: Garmin Connect password
            region: Garmin region (optional, auto-detects from email)
            auto_detect_region: Whether to auto-detect region from email
            save_tokens: Whether to save tokens after login

        Returns:
            Authenticated GarminClient instance
        """
        auth = create_auth(
            email=email,
            password=password,
            region=region,
            auto_detect_region=auto_detect_region,
            auto_login=True,
        )
        # Login if not already authenticated (tokens weren't saved)
        if not auth.is_authenticated:
            auth.login(email, password, save_tokens=save_tokens)
        return cls(auth=auth)

    @classmethod
    def from_saved_tokens(
        cls,
        token_dir: str | None = None,
        region: GarminRegion | str | None = None,
    ) -> "GarminClient":
        """
        Create a client using saved authentication tokens.

        Args:
            token_dir: Directory where tokens are stored
            region: Garmin region (optional)

        Returns:
            GarminClient instance (may not be authenticated if no tokens)

        Raises:
            AuthenticationError: If no saved tokens found
        """
        token_dir_path = Path(token_dir) if token_dir else None
        auth = GarminAuth(token_dir=token_dir_path, region=region or GarminRegion.INTERNATIONAL)

        if not auth.load_tokens():
            from .auth import AuthenticationError

            raise AuthenticationError("No saved tokens found. Please login first.")

        return cls(auth=auth)

    # ==================== User Profile ====================

    def get_user_profile(self) -> dict[str, Any]:
        """
        Get the user's profile information.

        Returns:
            User profile data including displayName, fullName, etc.
        """
        # Use garth's UserProfile.get() with the global garth.client
        # which was configured by GarminAuth.load_tokens()
        profile = UserProfile.get(client=garth.client)
        return dataclass_to_dict(profile) or {}

    def get_user_settings(self) -> dict[str, Any]:
        """
        Get the user's settings.

        Returns:
            User settings data
        """
        # Use garth's UserSettings.get() with the global garth.client
        # which was configured by GarminAuth.load_tokens()
        settings = UserSettings.get(client=garth.client)
        return dataclass_to_dict(settings) or {}

    def get_user_devices(self) -> list[dict[str, Any]]:
        """
        Get the user's registered Garmin devices.

        Returns:
            List of device information
        """
        data = self.auth.request("GET", "/device-service/deviceservice/device-info/all")
        if isinstance(data, list):
            return [camel_to_snake_dict(item) for item in data]
        return camel_to_snake_dict(data) if data else []  # type: ignore[return-value]

    # ==================== Daily Summary ====================

    def get_daily_summary(self, date: date | None = None) -> dict[str, Any]:
        """
        Get daily health summary.

        Args:
            date: Date to get summary for (defaults to today)

        Returns:
            Daily summary with steps, calories, heart rate, stress, etc.
        """
        summary = DailySummary.get(date)
        return dataclass_to_dict(summary) or {}

    def get_health_status_summary(self, target_date: date | None = None) -> dict[str, Any]:
        """
        Get sleep-period health status summary for a specific date.

        Args:
            target_date: Date to get health status for (defaults to today)

        Returns:
            Raw Garmin health status payload for the selected date
        """
        target_date = target_date or date.today()
        data = self.auth.request(
            "GET",
            f"/healthstatus-service/healthstatus/summary/{target_date.isoformat()}",
        )
        return camel_to_snake_dict(data) if isinstance(data, dict) else {}

    def get_health_status_range(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        """
        Get sleep-period health status summaries for a date range.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of raw Garmin health status payloads, one per day
        """
        data = self.auth.request(
            "GET",
            f"/healthstatus-service/healthstatus/summary/{start_date.isoformat()}/{end_date.isoformat()}",
        )
        if not isinstance(data, list):
            return []
        return [camel_to_snake_dict(item) for item in data if isinstance(item, dict)]

    # ==================== Sleep ====================

    def get_sleep(self, target_date: date | None = None) -> dict[str, Any]:
        """
        Get sleep data for a specific date.

        Args:
            target_date: Date to get sleep data for (defaults to today)

        Returns:
            Raw Garmin daily sleep payload including coach-related fields.
        """
        if target_date is None:
            target_date = date.today()

        data = self.auth.request(
            "GET",
            "/sleep-service/sleep/dailySleepData",
            params={
                "date": target_date.isoformat(),
                "nonSleepBufferMinutes": 60,
            },
        )
        normalized = camel_to_snake_dict(data) if isinstance(data, dict) else {}
        sleep_dto = normalized.get("daily_sleep_dto", {})
        if not isinstance(sleep_dto, dict) or not sleep_dto.get("id"):
            return {}
        return normalized

    def get_daily_sleep_stats(self, date: date | None = None) -> list[dict[str, Any]]:
        """
        Get daily sleep statistics.

        Args:
            date: Date to get sleep stats for (defaults to today)

        Returns:
            Sleep statistics
        """
        sleep_stats = DailySleepStats.list(end=date, period=1)
        return dataclass_list_to_dict(sleep_stats)

    def get_last_night_sleep(self) -> dict[str, Any]:
        """
        Get last night's sleep data.

        Returns:
            Sleep data for the most recent night
        """
        return self.get_sleep(date.today() - timedelta(days=1))

    def get_sleep_range(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        """
        Get sleep data for a date range.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of sleep data for each date
        """
        results = []
        current = start_date
        while current <= end_date:
            try:
                data = self.get_sleep(current)
                if data:
                    results.append(data)
            except Exception as e:
                logger.warning(f"Failed to get sleep data for {current}: {e}")
            current += timedelta(days=1)
        return results

    # ==================== Heart Rate ====================

    def get_heart_rate(self, date: date | None = None) -> dict[str, Any]:
        """
        Get heart rate data for a specific date.

        Args:
            date: Date to get HR data for (defaults to today)

        Returns:
            Heart rate data including resting HR, zones, samples
        """
        hr_data = DailyHeartRate.get(day=date)
        return dataclass_to_dict(hr_data) or {}

    def get_resting_heart_rate(self, date: date | None = None) -> int | None:
        """
        Get resting heart rate for a date.

        Args:
            date: Date (defaults to today)

        Returns:
            Resting heart rate in bpm, or None if not available
        """
        hr_data = DailyHeartRate.get(day=date)
        return hr_data.resting_heart_rate if hr_data else None

    # ==================== Stress ====================

    def get_stress(self, date: date | None = None) -> dict[str, Any]:
        """
        Get stress data for a specific date.

        Args:
            date: Date to get stress data for (defaults to today)

        Returns:
            Stress data including average stress, samples
        """
        stress_data = DailyStress.list(end=date, period=1)
        if not stress_data:
            return {}
        return dataclass_to_dict(stress_data[0]) or {}

    def get_stress_range(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        """
        Get stress data for a date range.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of stress data for each date
        """
        days = (end_date - start_date).days + 1
        stress_data = DailyStress.list(end=end_date, period=days)
        return dataclass_list_to_dict(stress_data)

    # ==================== Body Battery ====================

    def get_body_battery(self, date: date | None = None) -> list[dict[str, Any]]:
        """
        Get body battery data for a specific date.

        Args:
            date: Date to get body battery data for (defaults to today)

        Returns:
            Body battery data including events
        """
        bb_data = BodyBatteryData.get(day=date)
        return dataclass_list_to_dict(bb_data)

    # ==================== Steps ====================

    def get_steps(self, date: date | None = None) -> dict[str, Any]:
        """
        Get step data for a specific date.

        Args:
            date: Date to get step data for (defaults to today)

        Returns:
            Step data including total steps, distance, floors
        """
        steps_data = DailySteps.list(end=date, period=1)
        if not steps_data:
            return {}
        return dataclass_to_dict(steps_data[0]) or {}

    def get_steps_range(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        """
        Get step data for a date range.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of step data for each date
        """
        days = (end_date - start_date).days + 1
        steps_data = DailySteps.list(end=end_date, period=days)
        return dataclass_list_to_dict(steps_data)

    # ==================== Hydration ====================

    def get_hydration(self, date: date | None = None) -> dict[str, Any]:
        """
        Get hydration data for a specific date.

        Args:
            date: Date to get hydration data for (defaults to today)

        Returns:
            Hydration data including intake, goal
        """
        hydration_data = DailyHydration.list(end=date, period=1)
        if not hydration_data:
            return {}
        return dataclass_to_dict(hydration_data[0]) or {}

    def get_hydration_range(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        """
        Get hydration data for a date range.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of hydration data for each date
        """
        days = (end_date - start_date).days + 1
        hydration_data = DailyHydration.list(end=end_date, period=days)
        return dataclass_list_to_dict(hydration_data)

    # ==================== HRV ====================

    def get_hrv(self, date: date | None = None) -> dict[str, Any]:
        """
        Get HRV data for a specific date.

        Args:
            date: Date to get HRV data for (defaults to today)

        Returns:
            HRV data including readings, baseline, status
        """
        hrv_data = HRVData.get(day=date)
        return dataclass_to_dict(hrv_data) or {}

    def get_hrv_range(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        """
        Get HRV data for a date range.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of HRV data for each date
        """
        days = (end_date - start_date).days + 1
        hrv_data = DailyHRV.list(end=end_date, period=days)
        return dataclass_list_to_dict(hrv_data)

    # ==================== Training Readiness ====================

    def get_training_readiness(self, date: date | None = None) -> list[dict[str, Any]]:
        """
        Get training readiness data for a specific date.

        Args:
            date: Date to get training readiness data for (defaults to today)

        Returns:
            Training readiness data including score, factors
        """
        readiness_data = TrainingReadinessData.get(day=date)
        return dataclass_list_to_dict(readiness_data)

    # ==================== Intensity Minutes ====================

    def get_intensity_minutes(self, date: date | None = None) -> dict[str, Any]:
        """
        Get intensity minutes data for a specific date.

        Args:
            date: Date to get intensity minutes data for (defaults to today)

        Returns:
            Intensity minutes data including moderate and vigorous minutes
        """
        im_data = DailyIntensityMinutes.list(end=date, period=1)
        if not im_data:
            return {}
        return dataclass_to_dict(im_data[0]) or {}

    def get_intensity_minutes_range(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        """
        Get intensity minutes data for a date range.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of intensity minutes data for each date
        """
        days = (end_date - start_date).days + 1
        im_data = DailyIntensityMinutes.list(end=end_date, period=days)
        return dataclass_list_to_dict(im_data)

    # ==================== Weight ====================

    def get_weight(self, date: date | None = None) -> dict[str, Any]:
        """
        Get weight data for a specific date.

        Args:
            date: Date to get weight data for (defaults to today)

        Returns:
            Weight data including weight, BMI, body fat
        """
        weight_data = WeightData.get(day=date)
        return dataclass_to_dict(weight_data) or {}

    def get_weight_range(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        """
        Get weight data for a date range.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of weight data for each date
        """
        days = (end_date - start_date).days + 1
        weight_data = WeightData.list(end=end_date, days=days)
        return dataclass_list_to_dict(weight_data)

    def get_latest_weight(self, days_back: int = 365) -> dict[str, Any] | None:
        """
        Get the latest weight measurement.

        Args:
            days_back: Number of days to search backwards from today

        Returns:
            Latest weight data or None if not available
        """
        today = date.today()
        weight_data = WeightData.list(end=today, days=days_back)
        if not weight_data:
            return None
        return dataclass_to_dict(weight_data[-1])

    def get_blood_pressure(
        self,
        start_date: date,
        end_date: date | None = None,
    ) -> list[dict[str, Any]]:
        """
        Get blood pressure measurements for a date range.

        Args:
            start_date: Start date
            end_date: End date (defaults to start_date)

        Returns:
            List of normalized blood pressure measurements
        """
        target_end = end_date or start_date
        data = self.auth.request(
            "GET",
            f"/bloodpressure-service/bloodpressure/range/{start_date.isoformat()}/{target_end.isoformat()}",
            params={"includeAll": True},
        )
        normalized = camel_to_snake_dict(data) if isinstance(data, dict) else {}
        measurements = find_nested_measurements(normalized)
        return measurements

    def get_latest_blood_pressure(self, days_back: int = 365) -> dict[str, Any] | None:
        """
        Get the latest blood pressure measurement.

        Args:
            days_back: Number of days to search backwards from today

        Returns:
            Latest blood pressure measurement or None if not available
        """
        start_date = date.today() - timedelta(days=days_back - 1)
        measurements = self.get_blood_pressure(start_date=start_date, end_date=date.today())
        if not measurements:
            return None
        return measurements[-1]

    # ==================== Activities ====================

    def get_recent_activities(
        self,
        limit: int = 10,
        start: int = 0,
    ) -> list[dict[str, Any]]:
        """
        Get recent activities.

        Args:
            limit: Maximum number of activities to return
            start: Starting index for pagination

        Returns:
            List of recent activities
        """
        activities = Activity.list(limit=limit, start=start)
        return dataclass_list_to_dict(activities)

    def get_activities(
        self,
        start_date: date,
        end_date: date,
        activity_type: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """
        Get activities within a date range.

        Args:
            start_date: Start date
            end_date: End date
            activity_type: Filter by activity type (optional)
            limit: Maximum number of activities

        Returns:
            List of activities
        """
        # garth Activity.list doesn't support date filtering directly
        # Fetch recent activities and filter by date
        activities = Activity.list(limit=limit)
        filtered = []
        for activity in activities:
            # Check date filter
            if activity.start_time_local:
                activity_date = activity.start_time_local.date()
                if not (start_date <= activity_date <= end_date):
                    continue
            # Check activity type filter
            if activity_type and activity.activity_type and activity.activity_type.type_key != activity_type:
                continue
            filtered.append(activity)
        return dataclass_list_to_dict(filtered)

    def get_activity(self, activity_id: int) -> dict[str, Any]:
        """
        Get detailed information for a single activity.

        Args:
            activity_id: Activity ID

        Returns:
            Detailed activity data
        """
        activity = Activity.get(activity_id)
        return dataclass_to_dict(activity) or {}

    def get_activity_details(self, activity_id: int) -> dict[str, Any]:
        """
        Get activity details including laps, splits, and samples.

        Args:
            activity_id: Activity ID

        Returns:
            Activity details with time series data
        """
        data = self.auth.request(
            "GET",
            f"/activity-service/activity/{activity_id}/details",
        )
        return camel_to_snake_dict(data) if data else {}

    def get_activity_splits(self, activity_id: int) -> dict[str, Any]:
        """
        Get activity split data (laps).

        Args:
            activity_id: Activity ID

        Returns:
            Dict containing lap and event data
        """
        data = self.auth.request(
            "GET",
            f"/activity-service/activity/{activity_id}/splits",
        )
        if data:
            data = camel_to_snake_dict(data)
            data = remove_dto_suffix_from_dict(data)
            data = normalize_dto_list_keys(data)
        return data if data else {}

    # ==================== Body Composition ====================

    def get_body_composition(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Any]:
        """
        Get body composition data.

        Args:
            start_date: Start date (defaults to 30 days ago)
            end_date: End date (defaults to today)

        Returns:
            Body composition data including weight, body fat, etc.
        """
        if end_date is None:
            end_date = date.today()
        if start_date is None:
            start_date = end_date - timedelta(days=30)

        data = self.auth.request(
            "GET",
            "/weight-service/weight/userprofile/chart",
            params={
                "startDate": start_date.isoformat(),
                "endDate": end_date.isoformat(),
            },
        )
        return camel_to_snake_dict(data) if data else {}

    # ==================== Respiration ====================

    def get_respiration(self, date: date | None = None) -> dict[str, Any]:
        """
        Get respiration data for a specific date.

        Note: Respiration data is typically included in sleep data.
        For daily respiration, use get_daily_summary which includes
        average and max respiration values.

        Args:
            date: Date to get respiration data for (defaults to today)

        Returns:
            Respiration data
        """
        # Respiration is typically only available in sleep data
        # Return data from daily summary instead
        summary = self.get_daily_summary(date)
        return {
            "average_respiration": summary.get("avg_waking_respiration_value"),
            "highest_respiration": summary.get("highest_respiration_value"),
            "lowest_respiration": summary.get("lowest_respiration_value"),
        }

    # ==================== Comprehensive Reports ====================

    def get_health_snapshot(self, target_date: date | None = None) -> dict[str, Any]:
        """
        Get comprehensive health snapshot for a day.

        Args:
            target_date: Date to get snapshot for (defaults to today)

        Returns:
            Combined health data including all metrics
        """
        if target_date is None:
            target_date = date.today()

        return {
            "date": target_date.isoformat(),
            "daily_summary": self.get_daily_summary(target_date),
            "sleep": self.get_sleep(target_date),
            "heart_rate": self.get_heart_rate(target_date),
            "stress": self.get_stress(target_date),
            "body_battery": self.get_body_battery(target_date),
            "steps": self.get_steps(target_date),
            "hydration": self.get_hydration(target_date),
            "hrv": self.get_hrv(target_date),
            "training_readiness": self.get_training_readiness(target_date),
            "intensity_minutes": self.get_intensity_minutes(target_date),
        }

    def get_weekly_health_report(
        self,
        end_date: date | None = None,
        days: int = 7,
    ) -> dict[str, Any]:
        """
        Get weekly health report with trends.

        Args:
            end_date: End date (defaults to today)
            days: Number of days (defaults to 7)

        Returns:
            Weekly health report with aggregated data and trends
        """
        if end_date is None:
            end_date = date.today()

        start_date = end_date - timedelta(days=days - 1)

        # Get activities
        activities = self.get_activities(start_date=start_date, end_date=end_date)

        return {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "activities_count": len(activities),
            "activities": activities,
        }

    def export_data(
        self,
        start_date: date,
        end_date: date,
        include_activities: bool = True,
        include_sleep: bool = True,
        include_daily: bool = True,
    ) -> dict[str, Any]:
        """
        Export comprehensive data for a date range.

        Args:
            start_date: Start date
            end_date: End date
            include_activities: Whether to include activities
            include_sleep: Whether to include sleep data
            include_daily: Whether to include daily summaries

        Returns:
            Exported data dictionary
        """
        data: dict[str, Any] = {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        }

        if include_daily:
            daily_summaries = []
            current = start_date
            while current <= end_date:
                try:
                    summary = self.get_daily_summary(current)
                    if summary:
                        daily_summaries.append(summary)
                except Exception as e:
                    logger.warning(f"Failed to get daily summary for {current}: {e}")
                current += timedelta(days=1)
            data["daily_summaries"] = daily_summaries

        if include_sleep:
            sleep_data = []
            current = start_date
            while current <= end_date:
                try:
                    sleep = self.get_sleep(current)
                    if sleep:
                        sleep_data.append(sleep)
                except Exception as e:
                    logger.warning(f"Failed to get sleep data for {current}: {e}")
                current += timedelta(days=1)
            data["sleep_data"] = sleep_data

        if include_activities:
            data["activities"] = self.get_activities(
                start_date=start_date,
                end_date=end_date,
                limit=500,
            )

        return data
