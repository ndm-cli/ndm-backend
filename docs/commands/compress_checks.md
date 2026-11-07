# Compress Checks

This command compresses the normal `MonitorCheck` entries into `CompressedMonitorCheck`.

## Command

```bash
python manage.py compress_checks
```

## Description
This command iterates through all monitors in the system and compresses their `MonitorCheck` entries into `CompressedMonitorCheck` entries, based on the flags you set.

## Flags
- `--date` The date for which to compress and delete the checks (format: YYYY-MM-DD)
- `--last-week` If set, compress and delete checks of the day 7 days ago from today.
- `--all` If set, compress and delete checks for all monitors.
- `--older-than` If set, compress and delete checks older than the specified number of days.

## Usage
This command should be run by a cron job or a scheduled task to ensure that the checks are compressed regularly. Here is an example for a cron job that runs the command every day at midnight:

```shell
# NDM checks compress – enable when the monitoring image is deployed
0 0 * * * docker exec ndm-backend python manage.py compress_checks --last-week
```