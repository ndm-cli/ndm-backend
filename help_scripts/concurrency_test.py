import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, NotRequired, TypedDict

import httpx
from dotenv import load_dotenv
from httpx_sse import connect_sse

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

BASE_URL = "https://api.ndm-cli.dev"
SSE_TIMEOUT = 30  # seconds
REQUEST_TIMEOUT = 30  # seconds
NDM_API_KEY = os.getenv("NDM_API_KEY")

PACKAGES = [
    {"package": "express", "version": "5.1.0"},
    {"package": "lodash", "version": "4.17.21"},
]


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
    while True:
        try:
            concurrency_ask = int(input("Your concurrency (e. g. 3, 4, 5, 6): "))

            if concurrency_ask < 1:
                print("Concurrency must be greater than 0.")
                continue

            if concurrency_ask > len(PACKAGES):
                print(f"There are only {len(PACKAGES)} parallel requests with the current package list possible.")
                continue

            return concurrency_ask

        except ValueError:
            print("Please enter a valid integer.")

    return 1  # Then the type thing is happy


def ask_if_api_key() -> bool:
    while True:
        api_key = input(f"Does {BASE_URL} need the API_KEY? (y / n): ").lower()

        if api_key in ["y", "n"]:
            return api_key == "y"

        print("Please enter a valid input (y / n).")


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
                print(f"No job ID returned for {package}.")
            else:
                results["job_id"] = job_id
                results["cached"] = False

                status = analyze_status(job_id, use_api_key)

                results["success"] = bool(status) and status[-1]["event"] == "completed"

        else:
            print(f"Unexpected status code for {package}: {status_code}")
            print(f"Response: {analyze.get('body')}")

    except (httpx.HTTPError, ValueError, KeyError) as error:
        print(f"Request failed for {package}: {error}")

    finally:
        results["duration_seconds"] = round(time.perf_counter() - start, 3)

    return results


def run_round(concurrency_round: int, use_api_key: bool) -> tuple[dict[str, int | float | None], list[RequestResult]]:
    print(f"\nStarting test with concurrency={concurrency_round}")
    print(f"Number of requests: {len(PACKAGES)}")

    results: list[RequestResult] = []
    round_start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=concurrency_round) as executor:
        futures = [
            executor.submit(one_request, package["package"], package["version"], use_api_key) for package in PACKAGES
        ]

        for future in as_completed(futures):
            result = future.result()
            results.append(result)

            duration = result["duration_seconds"]
            duration_text = f"{duration:7.3f}s" if duration is not None else "    n/a"

            print(
                f"  {result['package']:12} "
                f"{duration_text} "
                f"HTTP={result['status_code']} "
                f"Job ID={result['job_id']} "
                f"cached={result['cached']} "
                f"success={result['success']}"
            )

    total_seconds = round(time.perf_counter() - round_start, 3)

    durations = [duration for result in results if (duration := result["duration_seconds"]) is not None]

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

    print("\nRound summary:")

    for key, value in summary.items():
        print(f"  {key}: {value}")

    return summary, results


if __name__ == "__main__":
    need_api_key = False

    if NDM_API_KEY:
        need_api_key = ask_if_api_key()

    concurrency = ask_concurrency()

    print(f"\nPackages: {len(PACKAGES)}")
    print(f"Concurrency: {concurrency}")

    input("\nRemove the relevant Analysis-Cache-Data from PostgreSQL and press ENTER to start...")

    summary_round, results_round = run_round(concurrency, need_api_key)
