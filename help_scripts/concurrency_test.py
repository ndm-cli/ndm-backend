import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx
from dotenv import load_dotenv
from httpx_sse import connect_sse

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

BASE_URL = "https://dev.ndm-cli.dev"
SSE_Timeout = 30  # seconds
NDM_API_KEY = os.getenv("NDM_API_KEY")

PACKAGES = [  # The Package set to use
    {"package": "express", "version": "5.1.0"},
    {"package": "lodash", "version": "4.17.21"},
]


def analyze_start(package: str, version: str | None) -> dict:
    """
    Start the analysis for a given package and version.
    :param package: The name of the package to analyze.
    :param version: The version of the package to analyze.
    :return: A dictionary containing the status code, job ID (if applicable).
    """
    data = {"package": package, "version": version if version else None}
    analyze_url = f"{BASE_URL}/api/v1/analyze/"

    if need_api_key:
        response = httpx.post(
            url=analyze_url, json=data, headers={"X-API-Key": NDM_API_KEY}
        )  # Send a POST request to the analysis endpoint with the package and version data.
    else:
        response = httpx.post(
            url=analyze_url, json=data
        )  # Send a POST request to the analysis endpoint with the package and version data.


    status_code = response.status_code
    if status_code == 200:
        results = {
            "status_code": status_code,
            "body": response.json() if response.headers.get("Content-Type") == "application/json" else response.text,
        }
        return results

    elif status_code == 202:
        job = response.json()
        job_id = job.get("job_id")

        if job_id:
            results = {
                "status_code": status_code,
                "job_id": job_id,
            }
            return results
        else:
            results = {
                "status_code": status_code,
                "job_id": None,
            }
            return results

    else:
        results = {
            "status_code": status_code,
            "body": response.json() if response.headers.get("Content-Type") == "application/json" else response.text,
        }
        return results


def ask_concurrency() -> int:
    """
    Prompt the user to input the desired concurrency level for the test.
    :return: The desired concurrency level.
    """
    while True:
        try:
            concurrency_ask: int = int(input("Your concurrency (e. g. 3, 4, 5, 6): "))

            if concurrency_ask < 1:
                print("Concurrency must be greater than 0.")
                continue

            if concurrency_ask > len(PACKAGES):
                print(f"There are only {len(PACKAGES)} parallel Requests with the current package list possible.")
                continue

            return concurrency_ask

        except ValueError:
            print("Please enter a valid integer.")

    return 0 # Then the type thing is happy

def ask_if_api_key() -> bool:
    allowed_inputs = ["y", "n"]

    while True:
        api_key = input(f"Does {BASE_URL} need the API_KEY? (y / n): ")

        if api_key in allowed_inputs:
            return api_key == "y"

        print("Please enter a valid input ( y / n).")



def analyze_status(job_id: str):
    """
    Get the status of an analysis job by its job ID.
    Uses Server-Sent Events (SSE) to receive updates on the job status.
    And stores the events in a list of dictionaries.
    :param job_id: The ID of the job to check.
    :return: A dictionary containing the status of the job.
    """
    status_url = f"{BASE_URL}/api/v1/status/{job_id}/"

    results = {
        "body": [],
    }

    with httpx.Client(timeout=SSE_Timeout) as client:
        with connect_sse(client, "GET", status_url) as event_source:
            for sse in event_source.iter_sse():
                event = {
                    "event": sse.event,
                    "data": sse.data,
                    "id": sse.id,
                    "retry": sse.retry,
                }
                results["body"].append(event)
    return results


def one_request(package: str, version: str | None):
    """
    Perform a single analysis request for a given package and version.
    Manages the request, when to use sse.
    :param package: The name of the package to analyze.
    :param version: The version of the package to analyze.
    :return: A dictionary containing status information and timing about the request.
    """
    start = time.perf_counter()
    analyze = analyze_start(package, version if version else None)
    results = {  # The result dictionary to return
        "package": package,
        "version": version,
        "status_code": None,
        "job_id": None,
        "duration_seconds": None,
        "cached": None,
        "success": None,
    }

    if analyze:
        if analyze["status_code"] == 200:
            results["status_code"] = analyze["status_code"]
            results["duration_seconds"] = round(time.perf_counter() - start, 3)
            results["cached"] = True
            results["success"] = True
            return results

        elif analyze["status_code"] == 202:
            if analyze["job_id"]:
                status = analyze_status(analyze["job_id"])
                results["status_code"] = analyze["status_code"]
                results["job_id"] = analyze["job_id"]
                results["duration_seconds"] = round(time.perf_counter() - start, 3)
                results["cached"] = False
                results["success"] = status["body"][-1]["event"] == "completed"
                return results

            else:
                return f"Status code: {analyze['status_code']}, no job ID returned."

        else:
            return f"Unexpected status code: {analyze['status_code']}"
    return None


def run_round(concurrency_round: int):
    """
    Run a round of analysis requests with the specified concurrency level.
    :param concurrency_round: The number of concurrent requests to make.
    :return: A tuple containing the summary and results of the round.
    """
    print(f"\nStarting test with concurrency={concurrency_round}")
    print(f"Number of requests: {len(PACKAGES)}")

    results = []
    round_start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=concurrency_round) as executor:
        futures = [executor.submit(one_request, package["package"], package["version"]) for package in PACKAGES]

        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            print(  # Print the result of each request in a formatted manner
                f"  {result['package']:12} "
                f"{result['duration_seconds']:7.2f}s "
                f"HTTP={result['status_code']} "
                f"Job ID={result['job_id']} "
                f"cached={result['cached']} "
                f"success={result['success']}"
            )
    total_seconds = round(time.perf_counter() - round_start, 3)
    durations = [r["duration_seconds"] for r in results if r["duration_seconds"] is not None]
    summary = {
        "concurrency": concurrency,
        "requests": len(results),
        "successful": sum(r["success"] for r in results),
        "cache_hits": sum(r["cached"] is True for r in results),
        "total_seconds": total_seconds,
        "mean_seconds": (round(statistics.mean(durations), 3) if durations else None),
        "median_seconds": (round(statistics.median(durations), 3) if durations else None),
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

    concurrency: int = ask_concurrency()

    print(f"\nPackages: {len(PACKAGES)}")
    print(f"Concurrency: {concurrency}")
    input("\nremove the relevant Analysis-Cache-Data from the PostgreSQL and press ENTER to start...")

    summary_round, results_round = run_round(concurrency)
