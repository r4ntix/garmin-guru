---
name: garmin-cli
description: Professional Garmin Connect data extraction with dual region support (International and China). Use when needing to extract health and fitness data from Garmin Connect: activities (list, detail, steps, floors, intensity), health metrics (sleep, heart rate, stress, body battery, weight, SpO2, body age, blood pressure, comprehensive reports), performance data (training status, readiness, HRV, VO2 max, FTP, lactate threshold, training effect), and data export. Triggers: "garmin", "Garmin Connect", "extract health data", "get sleep data", "activity details", "training readiness", "HRV data", "body battery".
---

# Garmin CLI - Professional Garmin Connect Data Extraction

A Python library and CLI tool for extracting health and fitness data from Garmin Connect, with dual region support (garmin.com and garmin.cn).

## Authentication

```bash
# Login with region (required)
garmin-cli login --region cn   # China region
garmin-cli login --region com  # International region

# Check authentication status
garmin-cli status
```

## CLI Commands

### Health Commands

```bash
garmin-cli health status --date 2025-01-15      # Health status summary
garmin-cli health status --date 2025-01-15 --view detail
garmin-cli health status --date 2025-01-15 --metric hrv --json
garmin-cli health status --days 7 --metric heart-rate --json
garmin-cli health status --date 2025-01-15 --raw-json
garmin-cli health sleep --date 2025-01-15       # Sleep summary view
garmin-cli health sleep --date 2025-01-15 --view coach    # Sleep coach view
garmin-cli health sleep --date 2025-01-15 --view timeline # Sleep timeline view
garmin-cli health sleep --date 2025-01-15 --view timeline --json   # JSON for selected view
garmin-cli health sleep --date 2025-01-15 --raw-json       # Raw normalized Garmin payload
garmin-cli health heart-rate --date 2025-01-15 # Heart rate
garmin-cli health stress --date 2025-01-15     # Stress data
garmin-cli health body-battery --date 2025-01-15
garmin-cli health spo2 --date 2025-01-15       # SpO2
garmin-cli health weight --date 2025-01-15     # Body composition
garmin-cli health age --date 2025-01-15        # Body age
garmin-cli health blood-pressure --date 2025-01-15
garmin-cli health report --date 2025-01-15 --json  # Comprehensive report
```

### Activity Commands

```bash
garmin-cli activity list --limit 20            # List activities
garmin-cli activity detail 12345678 --laps     # Activity detail
garmin-cli activity steps --date 2025-01-15    # Step statistics
garmin-cli activity floors --date 2025-01-15   # Floor climbing
garmin-cli activity intensity --date 2025-01-15
```

### Performance Commands

```bash
garmin-cli performance status --date 2025-01-15      # Training status
garmin-cli performance readiness --date 2025-01-15  # Training readiness
garmin-cli performance hrv --date 2025-01-15 --readings
garmin-cli performance vo2max --date 2025-01-15
garmin-cli performance ftp                             # Functional threshold power
garmin-cli performance lactate-threshold
garmin-cli performance training-effect
garmin-cli performance hrv-stress --date 2025-01-15
```

### Data Export

```bash
garmin-cli export                              # Last 7 days
garmin-cli export --days 30 -o health_data.json
garmin-cli export --start-date 2025-01-01 --end-date 2025-01-31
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

# Get daily health data
summary = client.get_daily_summary()
health_status = client.get_health_status_summary()
sleep = client.get_sleep()
hr = client.get_heart_rate()
stress = client.get_stress()
bb = client.get_body_battery()

# Get activities
activities = client.get_recent_activities(limit=5)
detail = client.get_activity(12345678)
splits = client.get_activity_splits(12345678)

# Get performance data
hrv = client.get_hrv()
readiness = client.get_training_readiness()

# Export data
data = client.export_data(
    start_date=date.today() - timedelta(days=30),
    end_date=date.today(),
)
```

## Available Data Types

| Data Type | CLI Command | Python Method |
|-----------|-------------|---------------|
| Daily Summary | Python API only | `get_daily_summary()` |
| Health Status | `health status` | `get_health_status_summary()`, `get_health_status_range()` |
| Sleep | `health sleep` | `get_sleep()` |
| Heart Rate | `health heart-rate` | `get_heart_rate()` |
| Stress | `health stress` | `get_stress()` |
| Body Battery | `health body-battery` | `get_body_battery()` |
| SpO2 | `health spo2` | `get_spo2()` |
| Weight | `health weight` | `get_weight()` |
| Body Age | `health age` | `get_body_age()` |
| Blood Pressure | `health blood-pressure` | `get_blood_pressure()` |
| Activities | `activity list/detail` | `get_recent_activities()`, `get_activity()` |
| Steps | `activity steps` | `get_steps()` |
| HRV | `performance hrv` | `get_hrv()` |
| Training Readiness | `performance readiness` | `get_training_readiness()` |
| VO2 Max | `performance vo2max` | `get_vo2_max()` |
| FTP | `performance ftp` | `get_ftp()` |

## Sleep Command Contract

`garmin-cli health sleep` is designed for agent consumption.

- Default text output: flattened summary fields suitable for extraction.
- `--view coach`: normalized coach-oriented view derived from verified `dailySleepData` fields.
- `--view timeline`: normalized full-detail timeline view including segments, events, curve series, and SpO2 summary.
- `--json`: returns structured JSON for the currently selected view.
- `--raw-json`: returns the raw normalized `dailySleepData` payload and bypasses view shaping.

## Health Status Command Contract

`garmin-cli health status` follows the newer CLI spec.

- Default text output: flattened single-day summary fields.
- `--view detail`: expanded single-day metric view with HRV status/baseline fields.
- `--metric <name>`: selects a single metric such as `heart-rate`, `hrv`, `respiration`, `skin-temp`, or `spo2`.
- Range selectors: `--start-date/--end-date` or `--days`.
- Range + `--metric`: returns a per-day metric series.
- `--json`: returns structured JSON for the selected summary/detail/metric result.
- `--raw-json`: returns the raw normalized health status payload for the selected single day or range.

## Token Storage

Tokens saved to `~/.garmin_cli/` after login. Use `GARMIN_CLI_TOKEN_DIR` environment variable for custom directory.

## Error Handling

```python
from garmin_cli import AuthenticationError, SessionExpiredError

try:
    client = GarminClient.from_saved_tokens()
except AuthenticationError:
    # Re-login required

try:
    data = client.get_daily_summary()
except SessionExpiredError:
    # Session expired, re-authenticate
```
