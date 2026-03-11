"""System commands: login, status, export, version."""

import argparse
import json
import sys
from datetime import date, timedelta

from ...auth import GarminRegion, SessionExpiredError, create_auth
from ...cli.utils import parse_date, print_output
from ...client import GarminClient
from .base import Command


class SystemCommand(Command):
    """System commands: login, status, export, version."""

    @property
    def name(self) -> str:
        """Return the command name."""
        return "system"

    @property
    def help(self) -> str:
        """Return the command help text."""
        return "System commands"

    def register_subcommands(self, parser: argparse._SubParsersAction) -> None:
        """Register system subcommands."""
        # login command
        login_parser = parser.add_parser("login", help="Log in to Garmin Connect")
        login_parser.add_argument(
            "--region",
            choices=[r.value for r in GarminRegion],
            required=True,
            help="Garmin region: com (International) or cn (China)",
        )
        login_parser.set_defaults(func=self._login)

        # status command
        status_parser = parser.add_parser("status", help="Check authentication status")
        status_parser.set_defaults(func=self._status)

        # export command
        export_parser = parser.add_parser("export", help="Export data to JSON file")
        export_parser.add_argument("--start-date", type=parse_date, help="Start date")
        export_parser.add_argument("--end-date", type=parse_date, help="End date")
        export_parser.add_argument("--days", type=int, help="Number of days from end date")
        export_parser.add_argument("-o", "--output", help="Output file path")
        export_parser.set_defaults(func=self._export)

        # version command
        version_parser = parser.add_parser("version", help="Show version")
        version_parser.set_defaults(func=self._version)

    def _login(self, args: argparse.Namespace) -> None:
        """Handle login command."""
        email = input("Enter your Garmin Connect email: ")
        password = input("Enter your Garmin Connect password: ")

        region = GarminRegion(args.region)

        auth = create_auth(
            email=email,
            password=password,
            region=region,
            auto_detect_region=False,
            auto_login=True,
        )

        if auth.is_authenticated:
            print(f"Successfully logged in to Garmin Connect ({auth.region.value})!")
            print(f"Tokens saved to: {auth.token_path}")
        else:
            print("Login failed. Please check your credentials and try again.")
            sys.exit(1)

    def _status(self, args: argparse.Namespace) -> None:
        """Handle status command."""
        client = GarminClient()
        try:
            auth = client.auth
            # Tokens are already loaded in GarminClient.__init__

            if auth.is_authenticated:
                profile = client.get_user_profile()
                output = {
                    "authenticated": True,
                    "region": auth.region.value,
                    "display_name": profile.get("full_name") or profile.get("user_name") or profile.get("display_name"),
                    "token_file": str(auth.token_path),
                }
                print_output(output)
            else:
                print("authenticated: false")
                print("Not authenticated. Use 'garmin-cli login' to log in.")
                sys.exit(1)
        except SessionExpiredError:
            print("Error: Session expired. Please run 'garmin-cli login' to log in again.")
            sys.exit(1)
        except Exception as e:
            error_msg = str(e)
            if "401" in error_msg or "Unauthorized" in error_msg:
                print("Error: Authentication failed (401 Unauthorized).")
                print("Your session may have expired. Please run 'garmin-cli login' to log in again.")
            else:
                print(f"Error: {e}")
            sys.exit(1)

    def _export(self, args: argparse.Namespace) -> None:
        """Handle export command."""
        client = GarminClient()

        end_date = args.end_date if args.end_date else date.today()

        if args.start_date:
            start_date = args.start_date
        elif args.days:
            start_date = end_date - timedelta(days=args.days)
        else:
            start_date = end_date - timedelta(days=6)  # Default 7 days

        try:
            print(f"Exporting data from {start_date} to {end_date}...")

            data = client.export_data(
                start_date=start_date,
                end_date=end_date,
                include_activities=True,
                include_sleep=True,
                include_daily=True,
            )

            output_path = args.output or f"garmin_export_{start_date}_to_{end_date}.json"

            with open(output_path, "w") as f:
                json.dump(data, f, indent=2, default=str)

            print(f"Data exported to: {output_path}")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    def _version(self, args: argparse.Namespace) -> None:
        """Handle version command."""
        from ... import __version__

        print(f"garmin-cli version {__version__}")
