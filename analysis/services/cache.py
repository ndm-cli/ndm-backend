from django.utils import timezone
from analysis.models import Analysis
from .response import build_response


def get_cached_analysis(package: str, version: str) -> dict | None:
    """
    Returns analysis cached or None if not found.
    """

    analysis = Analysis.objects.filter(
        package=package,
        version=version,
    ).first()

    if analysis is None:
        return None

    analysis.last_accessed = timezone.now()
    analysis.save(update_fields=["last_accessed"])

    return build_response(
        package=analysis.package,
        version=analysis.version,
        analysis=analysis.result,
        cached=True,
        created_at=analysis.created_at,
        duration_ms=analysis.duration_ms,
    )

def save_analysis(
    package: str,
    version: str,
    result: dict,
    duration_ms: int,
) -> None:
    Analysis.objects.update_or_create(
        package=package,
        version=version,
        defaults={"result": result, "duration_ms": duration_ms}
    )