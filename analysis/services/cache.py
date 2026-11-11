from django.utils import timezone

from analysis.models import Analysis

from .response import build_response


async def get_cached_analysis(package: str, version: str) -> dict | None:
    """
    Returns analysis cached or None if not found.
    """

    analysis = await Analysis.objects.filter(
        package=package,
        version=version,
    ).afirst()

    if analysis is None:
        return None

    analysis.last_accessed = timezone.now()
    await analysis.asave(update_fields=["last_accessed"])

    return build_response(
        package=analysis.package,
        version=analysis.version,
        analysis=analysis.result,
        cached=True,
        created_at=analysis.created_at,
        duration_ms=analysis.duration_ms,
    )

async def save_analysis(
    package: str,
    version: str,
    result: dict,
    duration_ms: int,
) -> None:
    await Analysis.objects.aupdate_or_create(
        package=package,
        version=version,
        defaults={"result": result, "duration_ms": duration_ms}
    )