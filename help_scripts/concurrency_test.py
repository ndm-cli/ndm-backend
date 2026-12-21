import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, NotRequired, TypedDict

import httpx
import questionary
from dotenv import load_dotenv
from httpx_sse import connect_sse
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

BASE_URL = "https://api.ndm-cli.dev"
SSE_TIMEOUT = 30
REQUEST_TIMEOUT = 30
NDM_API_KEY = os.getenv("NDM_API_KEY")

PACKAGES = [
    {"package": "express", "version": "5.1.0"},
    {"package": "lodash", "version": "4.17.21"},
]

console = Console()


class AnalysisResult(TypedDict):
    status_code: int
    job_id: NotRequired[str | None]
    body: NotRequired[Any]


class RequestResult(TypedDict):
    package: str
    version: str | None
    status_code: int | None
    job_id: str | None
    duration_seconds: float | None
    cached: bool | None
    success: bool


def get_headers(use_api_key: bool) -> dict[str, str]:
    if use_api_key and NDM_API_KEY:
        return {"X-API-Key": NDM_API_KEY}

    return {}


def analyze_start(package: str, version: str | None, use_api_key: bool) -> AnalysisResult:
    data = {"package": package, "version": version}

    response = httpx.post(
        url=f"{BASE_URL}/api/v1/analyze/",
        json=data,
        headers=get_headers(use_api_key),
        timeout=REQUEST_TIMEOUT,
    )

    status_code = response.status_code

    if status_code == 202:
        job = response.json()

        return {
            "status_code": status_code,
            "job_id": job.get("job_id"),
        }

    content_type = response.headers.get("content-type", "").split(";")[0].lower()

    body = response.json() if content_type == "application/json" or content_type.endswith("+json") else response.text

    return {
        "status_code": status_code,
        "body": body,
    }


def ask_concurrency() -> int:
    value = questionary.text(
        "Concurrency:",
        default=str(min(4, len(PACKAGES))),
        validate=lambda value: (
            value.isdigit() and 1 <= int(value) <= len(PACKAGES)
        ) or f"Enter a number between 1 and {len(PACKAGES)}.",
    ).ask()

    return int(value) if value else 1


def ask_if_api_key() -> bool:
    if not NDM_API_KEY:
        return False

    choice = questionary.select(
        "API authentication:",
        choices=[
            questionary.Choice("Use configured API key", value=True),
            questionary.Choice("Continue without API key", value=False),
        ],
    ).ask()

    return choice if choice is not None else False


def analyze_status(job_id: str, use_api_key: bool) -> list[dict[str, Any]]:
    status_url = f"{BASE_URL}/api/v1/status/{job_id}/"

    results = []

    with httpx.Client(timeout=SSE_TIMEOUT, headers=get_headers(use_api_key)) as client:
        with connect_sse(client, "GET", status_url) as event_source:
            for sse in event_source.iter_sse():
                event = {
                    "event": sse.event,
                    "data": sse.data,
                    "id": sse.id,
                    "retry": sse.retry,
                }
                results.append(event)

    return results


def one_request(package: str, version: str | None, use_api_key: bool) -> RequestResult:
    start = time.perf_counter()

    results: RequestResult = {
        "package": package,
        "version": version,
        "status_code": None,
        "job_id": None,
        "duration_seconds": None,
        "cached": None,
        "success": False,
    }

    try:
        analyze = analyze_start(package, version, use_api_key)
        status_code = analyze["status_code"]

        results["status_code"] = status_code

        if status_code == 200:
            results["cached"] = True
            results["success"] = True

        elif status_code == 202:
            job_id = analyze.get("job_id")

            if not job_id:
                console.print(f"[red]No job ID returned for {package}.[/red]")
            else:
                results["job_id"] = job_id
                results["cached"] = False

                status = analyze_status(job_id, use_api_key)

                results["success"] = bool(status) and status[-1]["event"] == "completed"

        else:
            console.print(
                f"[red]Unexpected status code for {package}: {status_code}[/red]"
            )
            console.print(f"[dim]Response: {analyze.get('body')}[/dim]")

    except (httpx.HTTPError, ValueError, KeyError) as error:
        console.print(f"[red]Request failed for {package}: {error}[/red]")

    finally:
        results["duration_seconds"] = round(time.perf_counter() - start, 3)

    return results


def run_round(concurrency_round: int, use_api_key: bool) -> tuple[dict[str, int | float | None], list[RequestResult]]:
    console.print(
        Panel(
            f"[bold]Requests:[/bold] {len(PACKAGES)}\n"
            f"[bold]Concurrency:[/bold] {concurrency_round}",
            title="[cyan]Starting benchmark[/cyan]",
            border_style="cyan",
        )
    )

    results: list[RequestResult] = []
    round_start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=concurrency_round) as executor:
        futures = [
            executor.submit(one_request, package["package"], package["version"], use_api_key)
            for package in PACKAGES
        ]

        for future in as_completed(futures):
            result = future.result()
            results.append(result)

            duration = result["duration_seconds"]
            duration_text = f"{duration:.3f}s" if duration is not None else "n/a"

            console.print(
                f"  [{'green' if result['success'] else 'red'}]"
                f"{result['package']:<12} "
                f"{duration_text:>9}  "
                f"HTTP={result['status_code']}  "
                f"[{'yellow' if result['cached'] else 'green'}]"
                f"Cached={result['cached']} "
                f"[/{'yellow' if result['cached'] else 'green'}]"
                f"Success={result['success']}"
                f"[/{'green' if result['success'] else 'red'}]"
            )

    total_seconds = round(time.perf_counter() - round_start, 3)

    durations = [
        duration
        for result in results
        if (duration := result["duration_seconds"]) is not None
    ]

    summary = {
        "concurrency": concurrency_round,
        "requests": len(results),
        "successful": sum(r["success"] for r in results),
        "cache_hits": sum(r["cached"] is True for r in results),
        "total_seconds": total_seconds,
        "mean_seconds": round(statistics.mean(durations), 3) if durations else None,
        "median_seconds": round(statistics.median(durations), 3) if durations else None,
        "max_seconds": max(durations) if durations else None,
    }

    table = Table(title="Benchmark Summary", border_style="cyan")
    table.add_column("Metric", style="bold")
    table.add_column("Value", justify="right")

    for key, value in summary.items():
        table.add_row(key.replace("_", " ").title(), str(value))

    console.print()
    console.print(table)

    return summary, results


if __name__ == "__main__":
    console.print(
        Panel(
            "[bold cyan]NDM Concurrency Benchmark[/bold cyan]\n"
            "[dim]Test parallel package analyses against the NDM API.[/dim]",
            border_style="cyan",
        )
    )

    need_api_key = ask_if_api_key()

    concurrency = ask_concurrency()

    console.print(
        Panel(
            f"[bold]Packages:[/bold] {len(PACKAGES)}\n"
            f"[bold]Concurrency:[/bold] {concurrency}\n"
            f"[bold]API authentication:[/bold] {'Enabled' if need_api_key else 'Disabled'}",
            title="Benchmark Configuration",
            border_style="blue",
        )
    )

    if not questionary.confirm(
        "Have you cleared the relevant analysis cache in PostgreSQL?",
        default=False,
    ).ask():
        console.print("[yellow]Benchmark cancelled.[/yellow]")
        raise SystemExit(0)

    console.print()

    summary_round, results_round = run_round(concurrency, need_api_key)