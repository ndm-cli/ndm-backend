import json
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from analysis.services.metrics import analyze_metrics


class AnalyzeMetricsTests(SimpleTestCase):
    def write_events(self, directory, events):
        log_file = Path(directory) / "events.jsonl"
        log_file.write_text("\n".join(events), encoding="utf-8")
        return log_file

    @staticmethod
    def event(event_type, fields=None, context=None, dropped_count=0):
        return json.dumps(
            {
                "event_type": event_type,
                "protobuf": {
                    "fields": {
                        **(fields or {}),
                        "context_data": context or {},
                    },
                },
                "dropped_count": dropped_count,
            }
        )

    def test_analyze_metrics_aggregates_events_and_skips_malformed_lines(self):
        events = [
            self.event("MESSAGE_SYSCALL_OPEN", {"pathname": "/app/package.json"}, dropped_count=3),
            self.event("MESSAGE_SYSCALL_OPEN", {"pathname": "/app/package.json"}),
            self.event("MESSAGE_SYSCALL_READ", {"fd_path": "/app/package.json"}),
            self.event("MESSAGE_SYSCALL_READ", {"fd_path": "/var/log/app.log"}),
            self.event("MESSAGE_SYSCALL_WRITE", {"fd_path": "/tmp/output.log"}),
            self.event("MESSAGE_SYSCALL_WRITE", {"fd_path": "relative.txt"}),
            self.event(
                "MESSAGE_SYSCALL_CONNECT",
                {"address": {"ip": "192.0.2.1", "port": 443}},
                dropped_count=1,
            ),
            self.event("MESSAGE_SYSCALL_CONNECT", {"address": {"ip": "192.0.2.1", "port": 443}}),
            self.event("MESSAGE_SYSCALL_CONNECT", {"address": {"ip": "192.0.2.1", "port": 80}}),
            self.event("MESSAGE_SYSCALL_CONNECT", {"address": {"ip": "192.0.2.1", "port": 70000}}),
            self.event(
                "MESSAGE_SENTRY_EXEC",
                {"binary_path": "/usr/bin/app", "execfn": "app"},
                {
                    "thread_group_id": 10,
                    "thread_group_start_time_ns": 100,
                    "parent_thread_group_id": 1,
                    "process_name": "app",
                    "cwd": "/app",
                },
            ),
            self.event(
                "MESSAGE_SENTRY_EXEC",
                {"binary_path": "/usr/bin/updated-app", "execfn": "updated-app"},
                {
                    "thread_group_id": 10,
                    "thread_group_start_time_ns": 100,
                    "process_name": "updated-app",
                    "cwd": "/app",
                },
            ),
            self.event(
                "MESSAGE_SENTRY_EXEC",
                {},
                {"thread_group_id": True, "thread_group_start_time_ns": 200},
            ),
            self.event("MESSAGE_SENTRY_CLONE", {"created_thread_group_id": 11}),
            self.event("MESSAGE_SENTRY_CLONE", {"created_thread_group_id": False}),
            self.event("MESSAGE_SYSCALL_FORK"),
            self.event("MESSAGE_SYSCALL_EXECVE"),
            '{"invalid json"',
            "[]",
            json.dumps({"protobuf": {"fields": {}}}),
            json.dumps({"event_type": "MESSAGE_SYSCALL_OPEN", "protobuf": []}),
            json.dumps({"event_type": "MESSAGE_SYSCALL_OPEN", "protobuf": {"fields": []}}),
            self.event("MESSAGE_SYSCALL_OPEN", {"pathname": "/app/ignored.tmp"}, dropped_count=-1),
            self.event("MESSAGE_SYSCALL_OPEN", {"pathname": "/app/ignored.tmp"}, dropped_count=True),
        ]

        with tempfile.TemporaryDirectory() as directory:
            log_file = self.write_events(directory, events)

            result = analyze_metrics(log_file)

        self.assertEqual(
            result,
            {
                "data_access": {
                    "unique_files": 4,
                    "opened_files": 2,
                    "read_files": 2,
                    "written_files": 1,
                    "file_extensions": {".log": 2},
                },
                "network": {
                    "connect_events": 4,
                    "unique_ips": 1,
                    "unique_ports": 2,
                    "unique_targets": 2,
                },
                "process": {
                    "executed_processes": 1,
                    "clone_events": 1,
                    "fork_events": 1,
                    "execve_events": 1,
                },
                "data_quality": {
                    "total_events": 24,
                    "dropped_events": 3,
                    "malformed_events": 5,
                },
            },
        )

    def test_analyze_metrics_returns_error_when_log_limit_marker_is_first_line(self):
        with tempfile.TemporaryDirectory() as directory:
            log_file = Path(directory) / "events.jsonl"
            log_file.write_text("NDM_LOG_LIMIT_EXCEEDED\n{}", encoding="utf-8")

            result = analyze_metrics(log_file)

        self.assertEqual(
            result,
            {
                "status": "error",
                "code": "LOG_TOO_LARGE",
                "message": "The logs were too large, so the receiver stopped.",
            },
        )
