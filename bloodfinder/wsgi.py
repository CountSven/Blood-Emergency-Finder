"""WSGI config for Blood Emergency Finder."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bloodfinder.settings")

application = get_wsgi_application()
