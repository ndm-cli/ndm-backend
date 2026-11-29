import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from httpx_sse import connect_sse

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

BASE_URL = "https://api.ndm-cli.dev"
SSE_Timeout = 120  # seconds
NDM_API_KEY = os.getenv("NDM_API_KEY")


def analyze_start(package: str, version: str | None):
    """
    Start the analysis for a given package and version.
    :param package: The name of the package to analyze.
    :param version: The version of the package to analyze.
    :return: A dictionary containing the status code, job ID (if applicable).
    """
    data = {"package": package, "version": version if version else None}
    analyze_url = f"{BASE_URL}/api/v1/analyze/"

    response = httpx.post(url=analyze_url, json=data, headers={"X-API-Key": NDM_API_KEY})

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


def analyze_status(job_id: str):
    """
    Print the current status received from the SSE endpoint for a given job ID.
    Make an SSE connection to the status endpoint and print each event received until the job is completed or an error occurs.
    :param job_id: The job ID for which to check the status.
    :return: None
    """
    status_url = f"{BASE_URL}/api/v1/status/{job_id}/"

    with httpx.Client(timeout=SSE_Timeout) as client:
        with connect_sse(client, "GET", status_url) as event_source:
            for sse in event_source.iter_sse():
                print(sse.event, sse.data, sse.id, sse.retry)


def main():
    """
    Main function to prompt the user for a package and version, start the analysis, and print the results.
    :return: None
    """
    # Ask the user for package and version input
    package = str(input("Package: "))
    version = str(input("Version (leave blank for latest): "))
    analyze = analyze_start(
        package, version if version else None
    )  # Start the analysis for the given package and version

    if analyze:
        if analyze["status_code"] == 200:  # If the analysis is cached
            print("Analysis Result (cached):")
            print(analyze["body"])
            return

        elif analyze["status_code"] == 202:  # If the analysis background job is started
            if analyze["job_id"]:  # If a job ID is returned, print the job ID and check the status of the job
                print("Analysis job started. Job ID:", analyze["job_id"])
                analyze_status(analyze["job_id"])
            else:  # If no job ID is returned, print an error message
                print("No job ID!?")
                print(f"Status code: {analyze['status_code']}")

        else:  # If the status code is unexpected, print an error message
            print("Unexpected status code:", analyze["status_code"])


if __name__ == "__main__":
    main()
