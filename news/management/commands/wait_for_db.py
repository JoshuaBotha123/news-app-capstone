"""Wait until the database accepts connections (used by Docker)."""
import time

from django.core.management.base import BaseCommand
from django.db import connection
from django.db.utils import OperationalError


class Command(BaseCommand):
    help = "Wait for the database to be ready."

    # Django's system checks need the database, so skip them here;
    # otherwise this command would crash before it could start waiting.
    requires_system_checks = []

    def handle(self, *args, **options):
        for attempt in range(30):
            try:
                connection.ensure_connection()
            except OperationalError:
                self.stdout.write("Database not ready, waiting...")
                time.sleep(2)
            else:
                self.stdout.write(self.style.SUCCESS("Database is ready."))
                return
        raise SystemExit("Database did not become ready in time.")
