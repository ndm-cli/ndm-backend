import httpx
from httpx_sse import connect_sse

BASE_URL = "https://api.ndm-cli.dev"
SSE_Timeout = 30  # seconds

PACKAGES = [
    {"package": "express", "version": "5.1.0"},
    {"package": "lodash", "version": "4.17.21"},
    {"package": "axios", "version": "1.7.9"},
    {"package": "debug", "version": "4.4.0"},
    {"package": "chalk", "version": "5.4.1"},
    {"package": "minimist", "version": "1.2.8"},
    {"package": "ms", "version": "2.1.3"},
    {"package": "uuid", "version": "11.0.3"},
]

def analyze_start(package: str, version: str | None) -> dict:
    data = {"package": package, "version": version if version else None}
    analyze_url = f"{BASE_URL}/api/v1/analyze/"

    response = httpx.post(url=analyze_url, json=data)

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

def ask_concurrency():
    while True:
        try:
            concurrency_ask = int(
                input("Your concurrency (z. B. 3, 4, 5, 6): ")
            )

            if concurrency_ask < 1:
                print("Concurrency must be greater than 0.")
                continue

            if concurrency_ask > len(PACKAGES):
                print(
                    f"There are only {len(PACKAGES)} parallel Requests "
                    "with the current package list possible."
                )
                continue

            return concurrency_ask

        except ValueError:
            print("Please enter a valid integer.")

def analyze_status(job_id: str):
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
    analyze = analyze_start(package, version if version else None)

    if analyze:
        if analyze["status_code"] == 200:
            return analyze["body"]

        elif analyze["status_code"] == 202:
            if analyze["job_id"]:
                return "Analysis job started. Job ID:", analyze["job_id"]

            else:
                return f"Status code: {analyze['status_code']}, no job ID returned."

        else:
            return f"Unexpected status code: {analyze['status_code']}"
    return None

if __name__ == "__main__":
    concurrency = ask_concurrency()

    print(f"\nPackage: {len(PACKAGES)}")
    print(f"Concurrency: {concurrency}")
    input(
        "\nremove the relevant Analysis-Cache-Data "
        "from the PostgreSQL and press ENTER to start..."
    )

