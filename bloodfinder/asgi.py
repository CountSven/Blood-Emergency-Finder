"""ASGI config for Blood Emergency Finder."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bloodfinder.settings")

application = get_asgi_application()
