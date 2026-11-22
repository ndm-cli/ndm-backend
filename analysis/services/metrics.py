import json
from pathlib import Path


def analyze_metrics(log_file: Path) -> dict:
    """Analyze SecCheck logs and return compact aggregated metrics."""

    files = set()
    read_files = set()
    written_files = set()

    network_ips = set()
    network_targets = set()

    processes = set()
    clone_events = 0
    fork_events = 0
    execve_events = 0

    dropped_events = 0
    malformed_events = 0
    total_events = 0

    with log_file.open("r", encoding="utf-8") as file:
        for line in file:
            try:
                event = json.loads(line)
            except (json.JSONDecodeError, UnicodeDecodeError):
                malformed_events += 1
                continue

            total_events += 1

            event_type = event.get("event_type", "UNKNOWN")
            fields = (event.get("protobuf") or {}).get("fields") or {}

            dropped_events = max(
                dropped_events,
                event.get("dropped_count", 0) or 0,
            )

            # Data access
            if event_type == "MESSAGE_SYSCALL_OPEN":
                path = fields.get("pathname")
                if isinstance(path, str) and path.startswith("/"):
                    files.add(path)

            elif event_type == "MESSAGE_SYSCALL_READ":
                path = fields.get("fd_path")
                if isinstance(path, str) and path.startswith("/"):
                    read_files.add(path)
                    files.add(path)

            elif event_type == "MESSAGE_SYSCALL_WRITE":
                path = fields.get("fd_path")
                if isinstance(path, str) and path.startswith("/"):
                    written_files.add(path)
                    files.add(path)

            # Network
            elif event_type == "MESSAGE_SYSCALL_CONNECT":
                address = fields.get("address") or {}
                ip = address.get("ip")
                port = address.get("port")

                if ip:
                    network_ips.add(ip)
                    if port is not None:
                        network_targets.add((ip, port))

            # Process execution
            elif event_type == "MESSAGE_SENTRY_EXEC":
                context = fields.get("context_data") or {}
                process_id = (
                    context.get("thread_group_id"),
                    context.get("thread_group_start_time_ns"),
                )
                if process_id[0] is not None:
                    processes.add(process_id)

            elif event_type == "MESSAGE_SENTRY_CLONE":
                if fields.get("created_thread_group_id") is not None:
                    clone_events += 1

            elif event_type == "MESSAGE_SYSCALL_FORK":
                fork_events += 1

            elif event_type == "MESSAGE_SYSCALL_EXECVE":
                execve_events += 1

    return {
        "data_access": {
            "unique_files": len(files),
            "read_files": len(read_files),
            "written_files": len(written_files),
        },
        "network": {
            "unique_ips": len(network_ips),
            "unique_targets": len(network_targets),
        },
        "process": {
            "executed_processes": len(processes),
            "clone_events": clone_events,
            "fork_events": fork_events,
            "execve_events": execve_events,
        },
        "data_quality": {
            "total_events": total_events,
            "dropped_events": dropped_events,
            "malformed_events": malformed_events,
        },
    }
