"""
ASGI config for config project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.0/howto/deployment/asgi/
"""

import os
import logging

from django.core.asgi import get_asgi_application
from guvicorn_logger import Logger

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_asgi_application()

# Configure colored Gunicorn and Uvicorn logging
Logger().configure()