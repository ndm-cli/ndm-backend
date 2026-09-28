# Uptime Response

The uptime page provides uptime data for all enabled monitors.

The backend returns data for the last **90 days** by default.

## Response structure

```json
{
  "monitor": {
    "id": 1,
    "name": "NDM API",
    "url": "https://api.ndm-cli.dev"
  },
  "current": {
    "is_up": true,
    "response_time_ms": 84,
    "status_code": 200,
    "checked_at": "2026-09-28T13:00:00Z"
  },
  "uptime": {
    "period_days": 90,
    "percentage": 99.97,
    "days": [
      {
        "date": "2026-09-28",
        "status": "up",
        "percentage": 100.0,
        "checks_total": 288,
        "checks_up": 288
      },
      {
        "date": "2026-09-27",
        "status": "degraded",
        "percentage": 99.65,
        "checks_total": 288,
        "checks_up": 287
      },
      {
        "date": "2026-09-26",
        "status": "no_data",
        "percentage": null,
        "checks_total": 0,
        "checks_up": 0
      }
    ]
  }
}
```

## Fields

### `monitor`

Information about the monitored service.

| Field  | Type    | Description                 |
| ------ | ------- | --------------------------- |
| `id`   | integer | Monitor ID                  |
| `name` | string  | Display name of the monitor |
| `url`  | string  | Monitored URL               |

### `current`

Information about the most recent check.

| Field              | Type         | Description                             |
| ------------------ | ------------ | --------------------------------------- |
| `is_up`            | boolean      | Whether the latest check was successful |
| `response_time_ms` | integer/null | Response time in milliseconds           |
| `status_code`      | integer/null | HTTP status code                        |
| `checked_at`       | datetime     | Time of the latest check                |

`current` is `null` if the monitor has never been checked.

### `uptime`

Aggregated uptime information.

| Field         | Type        | Description               |
| ------------- | ----------- | ------------------------- |
| `period_days` | integer     | Number of days included   |
| `percentage`  | number/null | Overall uptime percentage |
| `days`        | array       | Daily uptime data         |

The default period is **90 days**.

### `days`

Contains one entry for each day in the requested period.

| Field          | Type        | Description                    |
| -------------- | ----------- | ------------------------------ |
| `date`         | date        | Date of the checks             |
| `status`       | string      | `up`, `degraded`, or `no_data` |
| `percentage`   | number/null | Uptime percentage for that day |
| `checks_total` | integer     | Number of checks performed     |
| `checks_up`    | integer     | Number of successful checks    |

### Status values

#### `up`

All checks for that day were successful.

```text
percentage = 100
```

#### `degraded`

At least one check failed during the day.

```text
percentage < 100
```

#### `no_data`

No checks were recorded for that day.

In this case:

```json
{
  "status": "no_data",
  "percentage": null,
  "checks_total": 0,
  "checks_up": 0
}
```

The frontend should distinguish `no_data` from `0%` uptime. A day with no data does **not** mean the service was down.

## Example frontend layout

The response is intended to support a layout such as:

```text
┌─────────────────────────────────────────────┐
│ NDM API                              ● UP   │
│ https://api.ndm-cli.dev                     │
│                                             │
│ 99.97% uptime · Last 90 days                │
│                                             │
│ █ █ █ █ █ ░ █ █ █ █ █ █ █ █ █ ...           │
│                                             │
│ Today                                       │
│ 100.00% · 288/288 checks                    │
│                                             │
│ Current response time: 84 ms                │
└─────────────────────────────────────────────┘
```

The `days` array can be used for a 90-day uptime bar/calendar. `no_data` days should be displayed differently from days when the uptime was 0%.

The backend currently runs checks every **5 minutes**, so a complete day normally contains up to **288 checks**.
