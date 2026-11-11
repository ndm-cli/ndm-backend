from django.core.cache import cache

JOB_STATUS_TTL = 3600


def store_job_status(job_id: str, status: str, **extra) -> None:
    cache.set(
        f"ndm:analysis:job:{job_id}",
        {
            "status": status,
            **extra,
        },
        timeout=JOB_STATUS_TTL,
    )


def get_job_status(job_id: str):
    return cache.get(f"ndm:analysis:job:{job_id}")


def store_job_result(job_id: str, result: dict) -> None:
    cache.set(
        f"ndm:analysis:job:{job_id}:result",
        result,
        timeout=JOB_STATUS_TTL,
    )


def get_job_result(job_id: str):
    return cache.get(f"ndm:analysis:job:{job_id}:result")
