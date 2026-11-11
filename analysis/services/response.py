from datetime import datetime


def build_response(
    *,
    package: str,
    version: str,
    analysis: dict,
    cached: bool,
    created_at: datetime,
    duration_ms: int | None,
) -> dict:
    return {
        "package": package,
        "version": version,
        "cached": cached,
        "analysis": analysis,
        "created_at": created_at.isoformat(),
        "duration_ms": duration_ms,
    }
