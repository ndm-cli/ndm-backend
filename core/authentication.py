from secrets import compare_digest

from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed


class NDMAuthentication(BaseAuthentication):
    def authenticate(self, request):
        api_key = settings.NDM_API_KEY

        # Authentication disabled
        if api_key is None:
            return None

        provided_key = request.headers.get("X-API-Key")

        if not provided_key or not compare_digest(provided_key, api_key):
            raise AuthenticationFailed("Invalid or missing API key.")

        return NDMAPIClient(), api_key


class NDMAPIClient:
    pass
