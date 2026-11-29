from django.core.management.base import BaseCommand, CommandError

from core.views import check_opensandbox, check_postgres, check_redis


class Command(BaseCommand):
    help = "Checks the backend health."

    def handle(self, *args, **options):
        try:
            # Run health checks here
            postgres_status = check_postgres()
            self.stdout.write(f"Postgres status: {postgres_status}")

            opensandbox_status = check_opensandbox()
            self.stdout.write(f"OpenSandbox status: {opensandbox_status}")

            redis_status = check_redis()
            self.stdout.write(f"Redis status: {redis_status}")

            if postgres_status != "healthy" or opensandbox_status != "healthy" or redis_status != "healthy":
                raise CommandError("Backend health check failed.")

            self.stdout.write(self.style.SUCCESS("Backend is healthy."))
        except Exception as exc:
            raise CommandError(f"Health check failed: {exc}") from exc
