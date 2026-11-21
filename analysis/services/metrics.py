import json
from collections import Counter
from pathlib import Path


def _get_context(fields: dict) -> dict:
    return fields.get("context_data") or {}


def _get_file_path(fields: dict, event_type: str) -> str | None:
    if event_type == "MESSAGE_SYSCALL_OPEN":
        path = fields.get("pathname")
    else:
        path = fields.get("fd_path")

    if not isinstance(path, str) or not path.startswith("/"):
        return None

    if path.startswith(("/proc/", "/sys/")):
        return path

    return path


def _get_extension(path: str) -> str:
    name = Path(path).name
    suffix = Path(name).suffix.lower()
    return suffix if suffix else "[no extension]"


def analyze_metrics(log_file: Path) -> dict:
    """
    Analyze a completed SecCheck JSONL log file and return aggregated metrics.
    Raw log events are never modified.
    """

    opened_files = set()
    read_files = set()
    written_files = set()
    file_extensions = Counter()

    network_targets = set()
    network_ips = set()
    network_ports = set()

    processes = {}
    process_events = Counter()

    event_counts = Counter()
    dropped_count = 0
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
            context = _get_context(fields)

            event_counts[event_type] += 1
            dropped_count = max(dropped_count, event.get("dropped_count", 0) or 0)

            # Data Access
            if event_type in {
                "MESSAGE_SYSCALL_OPEN",
                "MESSAGE_SYSCALL_READ",
                "MESSAGE_SYSCALL_WRITE",
            }:
                path = _get_file_path(fields, event_type)

                if path:
                    if event_type == "MESSAGE_SYSCALL_OPEN":
                        opened_files.add(path)
                    elif event_type == "MESSAGE_SYSCALL_READ":
                        read_files.add(path)
                    elif event_type == "MESSAGE_SYSCALL_WRITE":
                        written_files.add(path)

                    file_extensions[path] = _get_extension(path)

            # Network
            elif event_type == "MESSAGE_SYSCALL_CONNECT":
                address = fields.get("address") or {}
                ip = address.get("ip")
                port = address.get("port")

                if ip:
                    network_ips.add(ip)

                    if port is not None:
                        network_targets.add((ip, port))
                        network_ports.add(port)

            # Process execution
            elif event_type == "MESSAGE_SENTRY_EXEC":
                thread_group_id = context.get("thread_group_id")
                start_time = context.get("thread_group_start_time_ns")

                process_id = (
                    thread_group_id,
                    start_time,
                )

                if thread_group_id is not None:
                    processes[process_id] = {
                        "process_id": thread_group_id,
                        "parent_process_id": context.get("parent_thread_group_id"),
                        "process_name": context.get("process_name"),
                        "binary_path": fields.get("binary_path"),
                        "exec_path": fields.get("execfn"),
                        "cwd": context.get("cwd"),
                        "start_time_ns": start_time,
                    }

            # Process creation
            elif event_type == "MESSAGE_SENTRY_CLONE":
                created_id = fields.get("created_thread_group_id")

                if created_id is not None:
                    process_events["clone_events"] += 1

            elif event_type == "MESSAGE_SYSCALL_FORK":
                process_events["fork_events"] += 1

            elif event_type == "MESSAGE_SYSCALL_EXECVE":
                process_events["execve_events"] += 1

    extensions = Counter(
        _get_extension(path)
        for path in opened_files | read_files | written_files
    )

    return {
        "data_access": {
            "unique_files": len(opened_files | read_files | written_files),
            "opened_files": len(opened_files),
            "read_files": len(read_files),
            "written_files": len(written_files),
            "file_extensions": dict(extensions),
            "files": {
                "opened": sorted(opened_files),
                "read": sorted(read_files),
                "written": sorted(written_files),
            },
        },
        "network": {
            "connect_events": event_counts["MESSAGE_SYSCALL_CONNECT"],
            "unique_ips": len(network_ips),
            "unique_ports": len(network_ports),
            "unique_targets": len(network_targets),
            "ips": sorted(network_ips),
            "ports": sorted(network_ports),
            "targets": [
                {"ip": ip, "port": port}
                for ip, port in sorted(network_targets)
            ],
        },
        "process": {
            "executed_processes": len(processes),
            "clone_events": process_events["clone_events"],
            "fork_events": process_events["fork_events"],
            "execve_events": process_events["execve_events"],
            "processes": sorted(
                processes.values(),
                key=lambda process: (
                    process["start_time_ns"] or 0,
                    process["process_id"],
                ),
            ),
        },
        "data_quality": {
            "total_events": total_events,
            "dropped_events": dropped_count,
            "malformed_events": malformed_events,
        },
    }