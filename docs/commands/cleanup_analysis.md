# cleanup_analysis

Deletes cached analyses that have not been accessed for the configured retention period.

## Usage

```bash
python manage.py cleanup_analysis
```

## Flags

- `--dry-run`: Show how many analyses would be deleted without deleting them.

## Configuration

The retention period for cached analyses can be configured in the Django settings file using the `ANALYSIS_CACHE_RETENTION_DAYS` setting. The default value is 90 days.

## Usage
This command should be run by a cron job or a scheduled task to ensure that the checks are compressed regularly. Here is an example for a cron job that runs the command every day at midnight:

```shell
# NDM cleanup analysis
0 0 * * * docker exec ndm-backend python manage.py cleanup_analysis
```