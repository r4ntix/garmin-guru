"""Authentication handler for Garmin Connect with China region support."""

import logging
from enum import Enum
from pathlib import Path
from typing import Any

import garth
from garth.exc import GarthException, GarthHTTPError

logger = logging.getLogger(__name__)


# Domain mapping for each region
REGION_DOMAINS = {
    "com": "garmin.com",
    "cn": "garmin.cn",
}


class GarminRegion(str, Enum):
    """Garmin Connect regions."""

    INTERNATIONAL = "com"
    CHINA = "cn"


class AuthenticationError(Exception):
    """Raised when authentication with Garmin Connect fails."""

    pass


class SessionExpiredError(AuthenticationError):
    """Raised when the Garmin Connect session has expired."""

    pass


class GarminAuth:
    """
    Handle Garmin Connect authentication for both International and China regions.

    Uses the garth library for OAuth-based authentication with Garmin Connect.
    Supports saving and loading session tokens for persistent authentication.
    """

    DEFAULT_TOKEN_DIR = Path.home() / ".garmin_cli"

    def __init__(
        self,
        token_dir: Path | str | None = None,
        region: GarminRegion | str = GarminRegion.INTERNATIONAL,
    ):
        """
        Initialize the authentication handler.

        Args:
            token_dir: Directory to store authentication tokens.
                      Defaults to ~/.garmin_cli
            region: Garmin region to use. Defaults to INTERNATIONAL
        """
        self.token_dir = Path(token_dir) if token_dir else self.DEFAULT_TOKEN_DIR
        self._is_authenticated = False
        self._region = GarminRegion(region) if isinstance(region, str) else region

    @property
    def token_path(self) -> Path:
        """Get the full path to the token directory (garth now uses directory format)."""
        return self.token_dir

    @property
    def is_authenticated(self) -> bool:
        """Check if currently authenticated."""
        return self._is_authenticated

    @property
    def region(self) -> GarminRegion:
        """Get the current region."""
        return self._region

    @property
    def is_china(self) -> bool:
        """Check if using China region."""
        return self._region == GarminRegion.CHINA

    def login(
        self,
        email: str,
        password: str,
        save_tokens: bool = True,
    ) -> bool:
        """
        Authenticate with Garmin Connect using email and password.

        Args:
            email: Garmin Connect email address
            password: Garmin Connect password
            save_tokens: Whether to save tokens for future use

        Returns:
            True if authentication was successful

        Raises:
            AuthenticationError: If authentication fails
        """
        try:
            logger.info(f"Attempting to log in to Garmin Connect ({self._region.value})...")

            # Configure garth for the correct domain
            garth.configure(domain=REGION_DOMAINS[self._region.value])

            garth.login(email, password)
            self._is_authenticated = True
            logger.info(f"Successfully logged in to Garmin Connect ({self._region.value})")

            if save_tokens:
                self.save_tokens()

            return True

        except GarthHTTPError as e:
            logger.error(f"HTTP error during login: {e}")
            raise AuthenticationError(f"Failed to authenticate: {e}") from e
        except GarthException as e:
            logger.error(f"Garth error during login: {e}")
            raise AuthenticationError(f"Authentication error: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error during login: {e}")
            raise AuthenticationError(f"Unexpected authentication error: {e}") from e

    def save_tokens(self) -> None:
        """
        Save authentication tokens to disk.

        Creates the token directory if it doesn't exist.
        """
        try:
            self.token_dir.mkdir(parents=True, exist_ok=True)
            garth.save(str(self.token_path))
            logger.info(f"Saved authentication tokens to {self.token_path}")
        except Exception as e:
            logger.warning(f"Failed to save tokens: {e}")

    def load_tokens(self) -> bool:
        """
        Load authentication tokens from disk.

        Uses garth.resume() to load tokens, then syncs the region from the loaded token's domain.

        Returns:
            True if tokens were loaded successfully and are valid
        """
        try:
            # Use garth.resume() to load tokens - it handles everything correctly
            garth.resume(str(self.token_dir))
            self._is_authenticated = True
            logger.info("Successfully loaded authentication tokens")

            # Sync region from garth.client's domain (which was set by resume from oauth1_token.json)
            for region, domain in REGION_DOMAINS.items():
                if garth.client.domain == domain:
                    self._region = GarminRegion(region)
                    break

            return True
        except GarthException as e:
            logger.warning(f"Failed to load tokens: {e}")
            return False
        except Exception as e:
            logger.warning(f"Unexpected error loading tokens: {e}")
            return False

    def logout(self, delete_tokens: bool = True) -> None:
        """
        Log out and optionally delete saved tokens.

        Args:
            delete_tokens: Whether to delete the saved token file
        """
        self._is_authenticated = False

        if delete_tokens and self.token_dir.exists():
            try:
                import shutil

                shutil.rmtree(self.token_dir)
                logger.info("Deleted authentication tokens")
            except Exception as e:
                logger.warning(f"Failed to delete tokens: {e}")

    def ensure_authenticated(self) -> None:
        """
        Ensure we have valid authentication.

        First tries to load saved tokens, then raises an error if not authenticated.

        Raises:
            AuthenticationError: If not authenticated and no saved tokens
        """
        if self._is_authenticated:
            return

        if self.load_tokens():
            return

        raise AuthenticationError("Not authenticated. Please call login() with your credentials first.")

    def refresh_if_needed(self) -> bool:
        """
        Refresh the authentication token if needed.

        Returns:
            True if refresh was successful or not needed
        """
        try:
            # garth handles token refresh automatically
            # This method can be called to ensure tokens are current
            if self._is_authenticated:
                self.save_tokens()  # Save refreshed tokens
            return True
        except GarthException as e:
            logger.warning(f"Failed to refresh token: {e}")
            self._is_authenticated = False
            return False

    def get_client(self) -> garth.Client:
        """
        Get the underlying garth client for direct API calls.

        Returns:
            The garth Client instance

        Raises:
            AuthenticationError: If not authenticated
        """
        self.ensure_authenticated()
        return garth.client

    @property
    def username(self) -> str:
        """
        Get the Garmin Connect username.

        Returns:
            Username string

        Raises:
            AuthenticationError: If not authenticated
        """
        self.ensure_authenticated()
        return garth.client.username

    def request(
        self,
        method: str,
        endpoint: str,
        api_base: str = "connectapi",
        **kwargs: Any,  # noqa: ANN401
    ) -> Any:  # noqa: ANN401
        """
        Make an authenticated request to the Garmin Connect API.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            api_base: API base to use (connectapi, gcs, etc.)
            **kwargs: Additional arguments passed to the request

        Returns:
            The response data

        Raises:
            AuthenticationError: If not authenticated
            SessionExpiredError: If the session has expired
        """
        self.ensure_authenticated()

        try:
            if api_base == "connectapi":
                response = garth.connectapi(endpoint, method=method, **kwargs)
            else:
                # For other APIs, use the generic request
                client = garth.client
                response = client.request(method, api_base, endpoint, **kwargs)
            return response
        except GarthHTTPError as e:
            # GarthHTTPError may have response.status available
            status = getattr(e, "status", None)
            if status == 401:
                self._is_authenticated = False
                raise SessionExpiredError("Session expired. Please log in again.") from e
            raise
        except GarthException as e:
            logger.error(f"API request failed: {e}")
            raise


def detect_region_from_email(email: str) -> GarminRegion:
    """
    Detect the Garmin region from email domain.

    Common Chinese email domains suggest China region usage.

    Args:
        email: User email address

    Returns:
        Detected GarminRegion
    """
    # Common Chinese email domains that might indicate China region usage
    chinese_domains = [
        "qq.com",
        "163.com",
        "126.com",
        "sina.com",
        "sohu.com",
        "hotmail.cn",
        "live.cn",
        "outlook.cn",
        "gmail.cn",
    ]

    domain = email.split("@")[-1].lower()

    # Check if it's a Chinese domain
    if any(chinese in domain for chinese in chinese_domains):
        return GarminRegion.CHINA

    # Default to international
    return GarminRegion.INTERNATIONAL


def create_auth(
    email: str | None = None,
    password: str | None = None,
    token_dir: Path | str | None = None,
    region: GarminRegion | str | None = None,
    auto_detect_region: bool = True,
    auto_login: bool = True,
) -> GarminAuth:
    """
    Create and optionally authenticate a GarminAuth instance.

    This is a convenience function that:
    1. Creates a GarminAuth instance
    2. Tries to load saved tokens
    3. If no saved tokens and credentials provided, performs login

    Args:
        email: Garmin Connect email (optional if tokens are saved)
        password: Garmin Connect password (optional if tokens are saved)
        token_dir: Directory for token storage
        region: Garmin region to use (optional, auto-detects from email)
        auto_detect_region: Whether to auto-detect region from email
        auto_login: Whether to automatically login if credentials provided

    Returns:
        An authenticated GarminAuth instance

    Raises:
        AuthenticationError: If authentication fails
    """
    # Determine region
    if region is None and email and auto_detect_region:
        region = detect_region_from_email(email)
    elif region is None:
        region = GarminRegion.INTERNATIONAL

    auth = GarminAuth(token_dir=token_dir, region=region)

    # Try to load existing tokens first
    if auth.load_tokens():
        logger.info("Using saved authentication tokens")
        return auth

    # If no saved tokens and credentials provided, try to login
    if auto_login and email and password:
        auth.login(email, password)
        return auth

    # Return unauthenticated auth instance
    return auth
