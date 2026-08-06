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
