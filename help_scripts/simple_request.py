import httpx
from httpx_sse import connect_sse

BASE_URL = "https://api.ndm-cli.dev"
SSE_Timeout = 30  # seconds

def analyze_start(package: str, version: str | None):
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

def analyze_status(job_id: str):
    status_url = f"{BASE_URL}/api/v1/status/{job_id}/"

    with httpx.Client(timeout=SSE_Timeout) as client:
        with connect_sse(client, "GET", status_url) as event_source:
            for sse in event_source.iter_sse():
                print(sse.event, sse.data, sse.id, sse.retry)

def main():
    package = str(input("Package: "))
    version = str(input("Version (leave blank for latest): "))
    analyze = analyze_start(package, version if version else None)

    if analyze:
        if analyze["status_code"] == 200:
            print("Analysis Result (cached):")
            print(analyze["body"])
            return

        elif analyze["status_code"] == 202:
            if analyze["job_id"]:
                print("Analysis job started. Job ID:", analyze["job_id"])
                analyze_status(analyze["job_id"])
            else:
                print("No job ID!?")
                print(f"Status code: {analyze['status_code']}")

        else:
            print("Unexpected status code:", analyze["status_code"])

if __name__ == "__main__":
    main()