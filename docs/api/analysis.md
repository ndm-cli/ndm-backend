# Analysis

## Endpoint
POST `/api/v1/analyze/`
Body:
```json
{
  "package": str,
  "version": str
}
```
if the version is not provided, the latest version will be used.

## Description
This endpoint is the heart of the NDM backend.  
It runs the package in a sandboxed environment and collects the results of the analysis.

## Response (new)
Status: 202 OK
```json
{
  "job_id": "1234567890abcdef",
  "status": "started"
}
```

## Response (cached)
Status: 200 OK

```json
{
  "package": "ms",
  "version": "2.1.3",
  "cached": true,
  
  "analysis": {
    "errors": "",
    "status": "success",
    "metrics": {
      "network": {
        "unique_ips": 26,
        "unique_ports": 3,
        "connect_events": 120,
        "unique_targets": 29
      },
      "process": {
        "fork_events": 32,
        "clone_events": 59,
        "execve_events": 44,
        "executed_processes": 15
      },
      "data_access": {
        "read_files": 606,
        "opened_files": 2015,
        "unique_files": 2021,
        "written_files": 17,
        "file_extensions": {
          ".js": 564,
          ".md": 2,
          ".cjs": 2,
          ".log": 2,
          ".conf": 4,
          ".json": 265
        }
      },
      "data_quality": {
        "total_events": 16150,
        "dropped_events": 0,
        "malformed_events": 0
      }
    },
    "implementation": "still in development"
  },
  
  "created_at": "2026-11-22T16:03:14.066257+00:00",
  "duration_ms": 12340
}
```

## Explanation of the response fields
| Field | Description |
|-------|-------------|
| package | The name of the package that was analyzed. |
| version | The version of the package that was analyzed. |
| cached | A boolean indicating whether the analysis result was retrieved from cache. |
| analysis | An object containing the results of the analysis. |
| errors | A string containing any errors that occurred during the analysis. |
| status | A string indicating the status of the analysis (e.g., "success", "failure"). |
| metrics | An object containing various metrics collected during the analysis. |
| implementation | A string indicating the current state of the analysis implementation. |
| created_at | A timestamp indicating when the analysis was completed. |
| duration_ms | The total duration of the analysis in milliseconds. |
|             |                                                     |
| job_id            | The custom uuid of your job running in the background.                       |
| status                  | The status of your analysis (allways `started` when it is a new analysis).  |

### Netwrork Metrics
| Field | Description |
|-------|-------------|
| network | An object containing metrics related to network activity. |
| unique_ips | The number of unique IP addresses contacted by the package. |
| unique_ports | The number of unique ports contacted by the package. |
| connect_events | The total number of network connection events. |
| unique_targets | The number of unique network targets contacted by the package. |

### Process Metrics
| Field | Description |
|-------|-------------|
| process | An object containing metrics related to process activity. |
| fork_events | The total number of process fork events. |
| clone_events | The total number of process clone events. |
| execve_events | The total number of execve system call events. |
| executed_processes | The number of unique processes executed by the package. |

### Data Access Metrics
| Field | Description |
|-------|-------------|
| data_access | An object containing metrics related to file and data access. |
| read_files | The total number of files read by the package. |
| opened_files | The total number of files opened by the package. |
| unique_files | The number of unique files accessed by the package. |
| written_files | The total number of files written by the package. |
| file_extensions | An object containing a breakdown of the file extensions accessed by the package and their respective counts. |

### Data Quality Metrics
| Field | Description |
|-------|-------------|
| data_quality | An object containing metrics related to the quality of the collected data. |
| total_events | The total number of events collected during the analysis. |
| dropped_events | The number of events that were dropped during the analysis. |
| malformed_events | The number of events that were malformed during the analysis. |
