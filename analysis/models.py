from django.db import models

# Create your models here.


class Analysis(models.Model):
    package = models.CharField(max_length=255)
    version = models.CharField(max_length=50)

    result = models.JSONField()
    duration_ms = models.PositiveIntegerField()

    created_at = models.DateTimeField(auto_now_add=True)
    last_accessed = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Analysis"
        verbose_name_plural = "Analyses"
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["package", "version"],
                name="unique_package_version",
            )
        ]

        indexes = [
            models.Index(fields=["package", "version"]),
            models.Index(fields=["last_accessed"]),
        ]

    def __str__(self):
        if self.version:
            return f"{self.package}@{self.version}"

        return self.package
