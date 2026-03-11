"""Tests for Garmin client module."""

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
