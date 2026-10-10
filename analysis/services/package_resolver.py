import requests
from rest_framework.exceptions import ValidationError
import httpx

NPM_REGISTRY = "https://registry.npmjs.org"


async def resolve_package(package: str, version: str | None = None) -> dict:
    """
    Resolves a Node.js package to a valid version.

    Args:
        package: Package name
        version: Requested version or None

    Returns:
        dict: A dictionary containing the resolved package and version.

    Raises:
        ValidationError:
            - package does not exist
            - version does not exist
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{NPM_REGISTRY}/{package}",
            timeout=10,
        )

    if response.status_code == 404: # TODO: more invalid response handling
        raise ValidationError({
            "package": "Package does not exist."
        })

    response.raise_for_status()

    metadata = response.json()

    # No version requested -> use latest
    if not version:
        latest = metadata["dist-tags"]["latest"]
        return {
            "package": package,
            "version": latest
        }

    # Version requested -> validate it
    if version not in metadata["versions"]:
        raise ValidationError({
            "version": f"Version '{version}' does not exist."
        })

    return {
        "package": package,
        "version": version
    }