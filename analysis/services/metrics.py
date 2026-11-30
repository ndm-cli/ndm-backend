import json
import re
from collections import Counter
from pathlib import Path

LOG_LIMIT_MARKER = "NDM_LOG_LIMIT_EXCEEDED"


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _get_context(fields: dict) -> dict:
    context = fields.get("context_data")
    return context if isinstance(context, dict) else {}


def _get_file_path(fields: dict, event_type: str) -> str | None:
    if event_type == "MESSAGE_SYSCALL_OPEN":
        path = fields.get("pathname")
    else:
        path = fields.get("fd_path")

    if not isinstance(path, str) or not path.startswith("/"):
        return None

    return path


def _get_extension(path: str) -> str | None:
    suffix = Path(path).suffix.lower()

    if not re.fullmatch(r"\.[a-z]{1,5}", suffix):
        return None

    return suffix


def analyze_metrics(log_file: Path) -> dict:
    """
    Analyze a completed SecCheck JSONL log file.
    Invalid JSON events and malformed event structures are skipped.
    Raw log events are never modified.
    """

    opened_files = set()
    read_files = set()
    written_files = set()

    network_ips = set()
    network_ports = set()
    network_targets = set()

    processes = {}
    process_events = Counter()

    connect_events = 0
    dropped_count = 0
    malformed_events = 0
    total_events = 0

    with log_file.open("r", encoding="utf-8", errors="replace") as file:
        first_line = file.readline().rstrip("\r\n")

        if first_line == LOG_LIMIT_MARKER:
            return {
                "status": "error",
                "code": "LOG_TOO_LARGE",
                "message": "The logs were too large, so the receiver stopped.",
            }

        file.seek(0)

        for line in file:
            total_events += 1

            try:
                event = json.loads(line)

                # Only JSON objects are accepted.
                if not isinstance(event, dict):
                    malformed_events += 1
                    continue

                event_type = event.get("event_type")

                if not isinstance(event_type, str):
                    malformed_events += 1
                    continue

                protobuf = event.get("protobuf")

                if not isinstance(protobuf, dict):
                    malformed_events += 1
                    continue

                fields = protobuf.get("fields")

                if not isinstance(fields, dict):
                    malformed_events += 1
                    continue

                context = _get_context(fields)

                # Validate dropped_count.
                dropped = event.get("dropped_count", 0)

                if _is_int(dropped) and dropped >= 0:
                    dropped_count = max(dropped_count, dropped)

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

                # Network
                elif event_type == "MESSAGE_SYSCALL_CONNECT":
                    connect_events += 1

                    address = fields.get("address")

                    if not isinstance(address, dict):
                        continue

                    ip = address.get("ip")
                    port = address.get("port")

                    if not isinstance(ip, str) or not ip:
                        continue

                    network_ips.add(ip)

                    if _is_int(port) and 0 <= port <= 65535:
                        network_targets.add((ip, port))
                        network_ports.add(port)

                # Process execution
                elif event_type == "MESSAGE_SENTRY_EXEC":
                    thread_group_id = context.get("thread_group_id")
                    start_time = context.get("thread_group_start_time_ns")

                    if not _is_int(thread_group_id):
                        continue

                    if not _is_int(start_time):
                        continue

                    process_id = (thread_group_id, start_time)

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

                    if _is_int(created_id):
                        process_events["clone_events"] += 1

                elif event_type == "MESSAGE_SYSCALL_FORK":
                    process_events["fork_events"] += 1

                elif event_type == "MESSAGE_SYSCALL_EXECVE":
                    process_events["execve_events"] += 1

            except (json.JSONDecodeError, TypeError, ValueError, AttributeError):
                malformed_events += 1
                continue

    all_files = opened_files | read_files | written_files

    extensions = Counter(extension for path in all_files if (extension := _get_extension(path)) is not None)

    extensions = {extension: count for extension, count in extensions.items() if count >= 2}

    return {
        "data_access": {
            "unique_files": len(all_files),
            "opened_files": len(opened_files),
            "read_files": len(read_files),
            "written_files": len(written_files),
            "file_extensions": dict(extensions),
        },
        "network": {
            "connect_events": connect_events,
            "unique_ips": len(network_ips),
            "unique_ports": len(network_ports),
            "unique_targets": len(network_targets),
        },
        "process": {
            "executed_processes": len(processes),
            "clone_events": process_events["clone_events"],
            "fork_events": process_events["fork_events"],
            "execve_events": process_events["execve_events"],
        },
        "data_quality": {
            "total_events": total_events,
            "dropped_events": dropped_count,
            "malformed_events": malformed_events,
        },
    }
