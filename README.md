# Garmin CLI - Professional Garmin Connect Data Extraction

A comprehensive Python library and CLI tool for extracting health and fitness data from Garmin Connect, with full support for both International (garmin.com) and China (garmin.cn) regions.

## Features

- **Dual Region Support**: Seamlessly supports both Garmin Connect International and China
- **Type-Safe**: Full type hints for IDE support and error prevention
- **CLI Tool**: Command-line interface for quick data access
- **Python API**: Clean, well-documented Python API for integration

## Installation

```bash
# Install with uv
uv pip install -e .

# Or with development dependencies
uv pip install -e ".[dev]"
```

## Quick Start

### Authentication

```bash
# Login with region specified (required)
garmin-cli login --region cn   # China region
garmin-cli login --region com  # International region

# Check authentication status
garmin-cli status

# Show version
garmin-cli version
```

## CLI Commands

CLI naming and output conventions for new modules are documented in [docs/cli-spec.md](/mnt/mac/Users/r4ntix/Workspace/github/garmin-guru/docs/cli-spec.md).
Some older commands still expose historical flags such as `activity detail --laps` or `performance hrv --readings`.

### Activity Commands

```bash
# List recent activities
garmin-cli activity list
garmin-cli activity list --limit 20
garmin-cli activity list --date 2025-01-15 --json

# Get activity detail (latest or by ID)
garmin-cli activity detail
garmin-cli activity detail 12345678 --laps --json

# Get step statistics
garmin-cli activity steps --date 2025-01-15

# Get floor climbing records
garmin-cli activity floors --date 2025-01-15

# Get intensity minutes
garmin-cli activity intensity --date 2025-01-15
```

### Health Commands

```bash
# Get health status summary for a day
garmin-cli health status --date 2025-01-15

# Get health status detail view
garmin-cli health status --date 2025-01-15 --view detail

# Get a single health status metric
garmin-cli health status --date 2025-01-15 --metric hrv --json

# Get health status range summary
garmin-cli health status --start-date 2025-01-09 --end-date 2025-01-15

# Get a metric series over a date range
garmin-cli health status --days 7 --metric heart-rate --json

# Get the raw normalized Garmin health status payload
garmin-cli health status --date 2025-01-15 --raw-json

# Get sleep summary
garmin-cli health sleep --date 2025-01-15

# Get sleep coach view
garmin-cli health sleep --date 2025-01-15 --view coach

# Get sleep timeline view
garmin-cli health sleep --date 2025-01-15 --view timeline

# Get structured JSON for the selected sleep view
garmin-cli health sleep --date 2025-01-15 --view timeline --json

# Get the raw normalized Garmin sleep payload
garmin-cli health sleep --date 2025-01-15 --raw-json

# Get weight data
garmin-cli health weight --date 2025-01-15

# Get heart rate data
garmin-cli health heart-rate --date 2025-01-15

# Get stress data
garmin-cli health stress --date 2025-01-15

# Get body battery
garmin-cli health body-battery --date 2025-01-15

# Get SpO2 data
garmin-cli health spo2 --date 2025-01-15

# Get body age
garmin-cli health age --date 2025-01-15

# Get blood pressure
garmin-cli health blood-pressure --date 2025-01-15

# Get comprehensive health report
garmin-cli health report --date 2025-01-15 --json
```

### Performance Commands

```bash
# Get training status
garmin-cli performance status --date 2025-01-15

# Get training readiness
garmin-cli performance readiness --date 2025-01-15

# Get HRV status
garmin-cli performance hrv --date 2025-01-15 --readings

# Get VO2 Max
garmin-cli performance vo2max --date 2025-01-15

# Get training effect from recent activities
garmin-cli performance training-effect

# Get FTP (Functional Threshold Power)
garmin-cli performance ftp

# Get lactate threshold
garmin-cli performance lactate-threshold

# Get HRV stress analysis
garmin-cli performance hrv-stress --date 2025-01-15
```

### Training Commands (Stub - Requires Additional Implementation)

```bash
garmin-cli training courses    # Training courses
garmin-cli training coaches    # Garmin coaches
garmin-cli training events     # Races and events
garmin-cli training routes     # Routes
garmin-cli training pace-pro   # PacePro pacing strategies
garmin-cli training power      # Power guidance
garmin-cli training segments   # Segments
garmin-cli training jetlag     # Jetlag advisor
```

### Data Export

```bash
# Export last 7 days (default)
garmin-cli export

# Export specific date range
garmin-cli export --start-date 2025-01-01 --end-date 2025-01-31

# Export last N days
garmin-cli export --days 30 -o health_data.json
```

## Python API

```python
from garmin_cli import GarminClient
from garmin_cli.auth import GarminRegion
from datetime import date, timedelta

# Create client with credentials
client = GarminClient.from_credentials(
    email="your-email@example.com",
    password="your-password",
    region=GarminRegion.CHINA,  # or GarminRegion.INTERNATIONAL
)

# Or use saved tokens
client = GarminClient.from_saved_tokens()

# Get user profile
profile = client.get_user_profile()
print(f"Display Name: {profile.get('display_name')}")

# Get daily health summary
summary = client.get_daily_summary()
print(f"Steps: {summary.get('total_steps', 0)}")
print(f"Calories: {summary.get('total_kilocalories', 0)} kcal")

# Get sleep-period health status
health_status = client.get_health_status_summary(date(2025, 1, 15))
print(f"Overall Status: {health_status.get('outliers_count', 0)} outliers")

# Get health status range
health_status_range = client.get_health_status_range(date(2025, 1, 9), date(2025, 1, 15))
print(f"Range Days: {len(health_status_range)}")

# Get sleep data
sleep = client.get_sleep()
sleep_dto = sleep.get("daily_sleep_dto", sleep)
print(f"Sleep Score: {sleep_dto.get('sleep_scores', {}).get('overall', {}).get('value')}")
print(f"Recommended Sleep: {sleep_dto.get('sleep_need', {}).get('actual')} min")
print(f"Circadian Status: {sleep_dto.get('sleep_alignment', {}).get('status')}")

# Get heart rate
hr = client.get_heart_rate()
print(f"Resting HR: {hr.get('resting_heart_rate')} bpm")

# Get stress
stress = client.get_stress()
print(f"Avg Stress: {stress.get('overall_stress_level')}")

# Get body battery
bb = client.get_body_battery()
for event in bb[:3]:
    print(f"Event: {event.get('event', {}).get('short_feedback')}")

# Get HRV
hrv = client.get_hrv()
print(f"HRV Status: {hrv.get('hrv_summary', {}).get('status')}")

# Get training readiness
readiness = client.get_training_readiness()
for entry in readiness:
    print(f"Score: {entry.get('score')} ({entry.get('level')})")

# Get recent activities
activities = client.get_recent_activities(limit=5)
for activity in activities:
    print(f"{activity.get('activity_name')}: {activity.get('distance', 0) / 1000:.1f} km")

# Get activity detail
detail = client.get_activity(12345678)
print(f"Duration: {detail.get('duration')} seconds")

# Get activity splits (laps)
splits = client.get_activity_splits(12345678)
for lap in splits.get("lap_dtos", []):
    print(f"Lap {lap.get('lap_index')}: {lap.get('distance')}m")

# Get comprehensive health snapshot
snapshot = client.get_health_snapshot()
print(f"Date: {snapshot.get('date')}")

# Export data for a date range
data = client.export_data(
    start_date=date.today() - timedelta(days=30),
    end_date=date.today(),
)
```

## Available Data Types

| Data Type | Description | CLI Command |
|-----------|-------------|-------------|
| User Profile | Display name, devices, preferences | Python API only |
| Daily Summary | Steps, calories, HR, stress, body battery | Python API only: `get_daily_summary()` |
| Health Status | Sleep-period health status metrics, baseline ranges, and HRV detail | `health status` |
| Sleep | Summary, coach fields, stages, events, full timeline series, raw `dailySleepData` payload | `health sleep` |
| Heart Rate | Resting HR, zones, samples | `health heart-rate` |
| Stress | Average stress, duration by level | `health stress` |
| Body Battery | Energy monitoring, charges, drains | `health body-battery` |
| Steps | Total steps, distance, floors | `activity steps` |
| Activities | Running, cycling, swimming, etc. | `activity list`, `activity detail` |
| Body Composition | Weight, body fat, muscle mass | `health weight` |
| HRV | HRV status, baseline, readings | `performance hrv` |
| Training Readiness | Readiness score, factors | `performance readiness` |
| Intensity Minutes | Moderate and vigorous minutes | `activity intensity` |

## Region Support

| Feature | International (com) | China (cn) |
|---------|---------------------|------------|
| Authentication | ✅ | ✅ |
| User Profile | ✅ | ✅ |
| Daily Summary | ✅ | ✅ |
| Sleep Data | ✅ | ✅ |
| Heart Rate | ✅ | ✅ |
| Stress | ✅ | ✅ |
| Body Battery | ✅ | ✅ |
| Steps | ✅ | ✅ |
| Activities | ✅ | ✅ |
| Body Composition | ✅ | ✅ |
| HRV | ✅ | ✅ |
| Training Readiness | ✅ | ✅ |

## Project Structure

```
src/garmin_cli/
├── __init__.py          # Package exports
├── auth.py              # Authentication (dual region support)
├── client.py            # Garmin Connect API client
└── cli/                 # Command-line interface
    ├── __init__.py
    ├── main.py          # Main entry point
    ├── utils.py         # Utility functions
    └── commands/        # Command modules
        ├── __init__.py
        ├── base.py      # Base command class
        ├── system.py    # Login, status, export, version
        ├── health.py    # Health commands
        ├── activity.py  # Activity commands
        ├── performance.py # Performance commands
        └── training.py  # Training commands (stub)
```

## Development

### Specs And Conventions

- CLI naming and output contract: [docs/cli-spec.md](/mnt/mac/Users/r4ntix/Workspace/github/garmin-guru/docs/cli-spec.md)
- Module spec template: [docs/module-spec-template.md](/mnt/mac/Users/r4ntix/Workspace/github/garmin-guru/docs/module-spec-template.md)
- Sleep module spec: [docs/sleep-module-spec.md](/mnt/mac/Users/r4ntix/Workspace/github/garmin-guru/docs/sleep-module-spec.md)
- Health status spec: [docs/health-status-spec.md](/mnt/mac/Users/r4ntix/Workspace/github/garmin-guru/docs/health-status-spec.md)

### Setup

```bash
# Install dev dependencies
uv sync --extra dev

# Setup pre-commit hooks (recommended)
uv run pre-commit install
```

### Make Commands

```bash
make help           # Show all available commands
make install-dev    # Install development dependencies
make format         # Run ruff formatter
make lint           # Run ruff linter
make typecheck      # Run pyright type checker
make test           # Run pytest tests
make build          # Build sdist and wheel artifacts
make coverage       # Run tests with coverage report
make all            # Run the default verification checks
make clean          # Clean cache files
```

### Code Style

- **Formatter**: ruff (line-length: 120, double quotes)
- **Linter**: ruff with extensive rules (pycodestyle, pyflakes, isort, pyupgrade, etc.)
- **Type checking**: pyright in standard mode
- **Docstrings**: Google convention

Key conventions:
- Type hints required on all public functions
- `print()` allowed in CLI commands (`src/garmin_cli/cli/`)
- Tests exempt from docstring and type annotation rules

### Testing

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run specific test file
uv run pytest tests/test_client.py

# Run with coverage
make coverage
```

Test patterns:
- Tests in `tests/` mirror `src/` structure
- Use class-based tests (e.g., `TestGarminClient`)
- One test class per source class/module
- Async tests supported via `pytest-asyncio`

### Pre-commit Hooks

Pre-commit runs automatically on commit:
- `ruff` - linting with auto-fix
- `ruff-format` - code formatting
- `trailing-whitespace` - fix trailing whitespace
- `end-of-file-fixer` - ensure newline at EOF
- `check-yaml` - validate YAML files

## Environment Variables

- `GARMIN_CLI_TOKEN_DIR`: Directory for token storage (default: `~/.garmin_cli`)
- `GARMIN_CLI_LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

## Token Storage

After login, authentication tokens are saved to `~/.garmin_cli/`. Tokens are automatically loaded on subsequent runs.

To use a custom token directory:

```python
from pathlib import Path
from garmin_cli import GarminClient
from garmin_cli.auth import GarminAuth

auth = GarminAuth(token_dir=Path("/custom/token/dir"))
auth.login("email", "password")
client = GarminClient(auth=auth)
```

## Error Handling

```python
from garmin_cli import AuthenticationError, SessionExpiredError

try:
    client = GarminClient.from_saved_tokens()
except AuthenticationError:
    print("Please login first: garmin-cli login --region <com|cn>")

try:
    data = client.get_daily_summary()
except SessionExpiredError:
    print("Session expired. Please log in again.")
```

## Gotchas

### Garth Dataclass Patterns

The `garth` library returns dataclass objects, not dicts. Use the helper functions in `client.py`:

```python
from garmin_cli.client import dataclass_to_dict, dataclass_list_to_dict

# Convert single dataclass
data = dataclass_to_dict(garth_object)

# Convert list of dataclasses
data_list = dataclass_list_to_dict(garth_object_list)
```

All `GarminClient` methods return dicts, handling conversion internally.

### Region-Specific Notes

- **China (cn)**: Uses `garmin.cn` domain, same API structure
- **Token storage**: Separate token directories per region not implemented; switch regions requires re-login
- **Session expiry**: Tokens can expire; handle `SessionExpiredError` by re-authenticating

### API Quirks

- Sleep data structure differs from other health data (`daily_sleep_dto` wrapper)
- Activity distances are in meters (divide by 1000 for km)
- Some endpoints may return empty data if no activity recorded for the date

## License

MIT License

## Acknowledgments

- Uses the [garth](https://github.com/matin/garth) library for Garmin Connect authentication
- Built for integration with AI health assistants and data analysis tools
