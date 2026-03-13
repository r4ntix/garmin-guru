"""Tests for Garmin client module."""

from datetime import date

from garmin_cli import GarminClient
from garmin_cli.auth import GarminRegion


class TestGarminRegion:
    """Tests for GarminRegion enum."""

    def test_international_value(self) -> None:
        """Test International region value."""
        assert GarminRegion.INTERNATIONAL.value == "com"

    def test_china_value(self) -> None:
        """Test China region value."""
        assert GarminRegion.CHINA.value == "cn"

    def test_region_from_string_com(self) -> None:
        """Test creating region from string 'com'."""
        region = GarminRegion("com")
        assert region == GarminRegion.INTERNATIONAL

    def test_region_from_string_cn(self) -> None:
        """Test creating region from string 'cn'."""
        region = GarminRegion("cn")
        assert region == GarminRegion.CHINA


class TestGarminClient:
    """Tests for GarminClient class."""

    def test_client_init_default_region(self) -> None:
        """Test client initialization with default region."""
        client = GarminClient()
        assert client._region == GarminRegion.INTERNATIONAL

    def test_client_init_explicit_region(self) -> None:
        """Test client initialization with explicit region."""
        client = GarminClient(region=GarminRegion.CHINA)
        assert client._region == GarminRegion.CHINA

    def test_client_init_string_region(self) -> None:
        """Test client initialization with string region."""
        client = GarminClient(region="cn")
        assert client._region == GarminRegion.CHINA

    def test_get_sleep_uses_daily_sleep_data_endpoint(self) -> None:
        """Test get_sleep reads the raw dailySleepData payload."""

        class FakeAuth:
            def __init__(self) -> None:
                self.calls: list[tuple[str, str, dict]] = []

            def request(self, method: str, endpoint: str, **kwargs):
                self.calls.append((method, endpoint, kwargs))
                return {
                    "dailySleepDTO": {
                        "id": 123,
                        "sleepTimeSeconds": 28800,
                        "sleepNeed": {
                            "actual": 460,
                            "baseline": 480,
                            "recommendedBedtimeStartMins": 1390,
                            "recommendedBedtimeEndMins": 1410,
                        },
                        "sleepAlignment": {
                            "status": "ALIGNED",
                        },
                    },
                    "avgOvernightHrv": 74.0,
                    "restingHeartRate": 47,
                }

        auth = FakeAuth()
        client = GarminClient(auth=auth, region=GarminRegion.CHINA)

        result = client.get_sleep(date(2026, 3, 11))

        assert auth.calls == [
            (
                "GET",
                "/sleep-service/sleep/dailySleepData",
                {"params": {"date": "2026-03-11", "nonSleepBufferMinutes": 60}},
            )
        ]
        assert result["daily_sleep_dto"]["sleep_need"]["actual"] == 460
        assert result["daily_sleep_dto"]["sleep_alignment"]["status"] == "ALIGNED"
        assert result["avg_overnight_hrv"] == 74.0
        assert result["resting_heart_rate"] == 47

    def test_get_sleep_returns_empty_dict_when_no_sleep_id(self) -> None:
        """Test get_sleep returns an empty dict when Garmin reports no sleep data."""

        class FakeAuth:
            def request(self, method: str, endpoint: str, **kwargs):
                return {
                    "dailySleepDTO": {
                        "id": None,
                    }
                }

        client = GarminClient(auth=FakeAuth(), region=GarminRegion.CHINA)

        assert client.get_sleep(date(2026, 3, 11)) == {}

    def test_get_sleep_normalizes_spo2_keys(self) -> None:
        """Test get_sleep returns normalized SpO2 field names."""

        class FakeAuth:
            def request(self, method: str, endpoint: str, **kwargs):
                return {
                    "dailySleepDTO": {
                        "id": 123,
                        "averageSpO2Value": 96,
                        "lowestSpO2Value": 76,
                        "highestSpO2Value": 99,
                    }
                }

        client = GarminClient(auth=FakeAuth(), region=GarminRegion.CHINA)

        result = client.get_sleep(date(2026, 3, 11))

        assert result["daily_sleep_dto"]["average_sp_o_2_value"] == 96
        assert result["daily_sleep_dto"]["lowest_sp_o_2_value"] == 76
        assert result["daily_sleep_dto"]["highest_sp_o_2_value"] == 99

    def test_get_health_status_summary_uses_healthstatus_endpoint(self) -> None:
        """Test get_health_status_summary reads the raw healthstatus payload."""

        class FakeAuth:
            def __init__(self) -> None:
                self.calls: list[tuple[str, str, dict]] = []

            def request(self, method: str, endpoint: str, **kwargs):
                self.calls.append((method, endpoint, kwargs))
                return {
                    "calendarDate": "2026-03-11",
                    "outliersCount": 0,
                    "metrics": [
                        {
                            "type": "HRV",
                            "value": 74.0,
                            "baselineLowerLimit": 63.0,
                            "baselineUpperLimit": 82.0,
                            "status": "IN_RANGE",
                            "percentage": 58.0,
                            "feedbackKey": "LHA_OFF_YOUR_BASELINE_FEEDBACK_HRV_IN_RANGE",
                        }
                    ],
                }

        auth = FakeAuth()
        client = GarminClient(auth=auth, region=GarminRegion.CHINA)

        result = client.get_health_status_summary(date(2026, 3, 11))

        assert auth.calls == [
            (
                "GET",
                "/healthstatus-service/healthstatus/summary/2026-03-11",
                {},
            )
        ]
        assert result["calendar_date"] == "2026-03-11"
        assert result["outliers_count"] == 0
        assert result["metrics"][0]["baseline_lower_limit"] == 63.0
        assert result["metrics"][0]["feedback_key"] == "LHA_OFF_YOUR_BASELINE_FEEDBACK_HRV_IN_RANGE"

    def test_get_health_status_range_uses_range_endpoint(self) -> None:
        """Test get_health_status_range reads the raw range payload."""

        class FakeAuth:
            def __init__(self) -> None:
                self.calls: list[tuple[str, str, dict]] = []

            def request(self, method: str, endpoint: str, **kwargs):
                self.calls.append((method, endpoint, kwargs))
                return [
                    {
                        "calendarDate": "2026-03-10",
                        "outliersCount": 1,
                        "metrics": [],
                    },
                    {
                        "calendarDate": "2026-03-11",
                        "outliersCount": 0,
                        "metrics": [],
                    },
                ]

        auth = FakeAuth()
        client = GarminClient(auth=auth, region=GarminRegion.CHINA)

        result = client.get_health_status_range(date(2026, 3, 10), date(2026, 3, 11))

        assert auth.calls == [
            (
                "GET",
                "/healthstatus-service/healthstatus/summary/2026-03-10/2026-03-11",
                {},
            )
        ]
        assert result[0]["calendar_date"] == "2026-03-10"
        assert result[1]["outliers_count"] == 0
