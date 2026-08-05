from django.utils import timezone
from analysis.models import Analysis


def get_cached_analysis(package: str, version: str) -> dict | None:
    analysis = Analysis.objects.filter(
        package=package,
        version=version,
    ).first()

    if analysis is None:
        return None

    analysis.last_accessed = timezone.now()
    analysis.save(update_fields=["last_accessed"])

    return {
        "package": analysis.package,
        "version": analysis.version,
        "cached": True,
        "analysis": analysis.result,
        "created_at": analysis.created_at.isoformat(),
        "duration_ms": None,
    }

def save_analysis(
    package: str,
    version: str,
    result: dict,
) -> None:
    Analysis.objects.update_or_create(
        package=package,
        version=version,
        defaults={"result": result}
    )