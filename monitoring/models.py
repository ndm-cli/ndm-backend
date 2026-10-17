from django.db import models

# Create your models here.

class Monitor(models.Model):
    class CheckType(models.TextChoices):
        HTTP = "http", "HTTP / HTTPS"
        REDIS = "redis", "Redis PING"
        TCP = "tcp", "TCP Port"

    name = models.CharField(max_length=100)
    url = models.CharField(max_length=255)

    timeout = models.PositiveIntegerField(default=10)
    expected_status_code = models.PositiveSmallIntegerField(default=200)

    enabled = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    check_type = models.CharField(
        max_length=10,
        choices=CheckType.choices,
        default=CheckType.HTTP,
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class MonitorCheck(models.Model):
    monitor = models.ForeignKey(
        Monitor,
        on_delete=models.CASCADE,
        related_name="checks",
    )

    checked_at = models.DateTimeField(auto_now_add=True)

    is_up = models.BooleanField()
    response_time_ms = models.PositiveIntegerField(null=True, blank=True)
    status_code = models.PositiveSmallIntegerField(null=True, blank=True)

    error = models.TextField(blank=True)

    class Meta:
        ordering = ["-checked_at"]
        indexes = [
            models.Index(fields=["monitor", "-checked_at"]),
        ]

    def __str__(self):
        return f"{self.monitor.name} - {self.checked_at}"