from django.db import models


class District(models.Model):
    """A district of Bangladesh, e.g. Dhaka or Chattogram."""

    name = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Area(models.Model):
    """An area inside a district, e.g. Mirpur (Dhaka). Used to find nearby donors."""

    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name="areas")
    name = models.CharField(max_length=80)

    class Meta:
        ordering = ["district__name", "name"]
        constraints = [
            models.UniqueConstraint(fields=["district", "name"], name="unique_area_per_district"),
        ]

    def __str__(self):
        return f"{self.name}, {self.district.name}"
