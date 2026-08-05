import requests
from rest_framework.exceptions import ValidationError


NPM_REGISTRY = "https://registry.npmjs.org"


def resolve_package(package: str, version: str | None = None) -> tuple[str, str]:
    """
    Resolves a Node.js package to a valid version.

    Args:
        package: Package name
        version: Requested version or None

    Returns:
        (package, resolved_version)

    Raises:
        ValidationError:
            - package does not exist
            - version does not exist
    """

    response = requests.get(
        f"{NPM_REGISTRY}/{package}",
        timeout=10,
    )

    if response.status_code == 404:
        raise ValidationError({
            "package": "Package does not exist."
        })

    response.raise_for_status()

    metadata = response.json()

    # No version requested -> use latest
    if not version:
        latest = metadata["dist-tags"]["latest"]
        return package, latest

    # Version requested -> validate it
    if version not in metadata["versions"]:
        raise ValidationError({
            "version": f"Version '{version}' does not exist."
        })

    return package, version