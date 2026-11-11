from django.conf import settings


def site_links(request):
    """Expose a small set of site links to all templates.

    Returns SITE_LICENSE_URL, SITE_GITHUB_URL, SITE_IMPRESSUM_URL.
    """
    return {
        "SITE_LICENSE_URL": getattr(settings, "SITE_LICENSE_URL", "#"),
        "SITE_GITHUB_URL": getattr(settings, "SITE_GITHUB_URL", "#"),
        "SITE_IMPRESSUM_URL": getattr(settings, "SITE_IMPRESSUM_URL", "#"),
    }
