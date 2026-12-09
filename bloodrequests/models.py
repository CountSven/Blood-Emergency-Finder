from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from core.validators import bd_phone_validator
from donors.blood import BLOOD_GROUP_CHOICES
from locations.models import Area


class BloodRequest(models.Model):
    """A post from someone who urgently needs blood for a patient."""

    STATUS_OPEN = "open"
    STATUS_FULFILLED = "fulfilled"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_FULFILLED, "Fulfilled"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    URGENCY_CRITICAL = "critical"
    URGENCY_URGENT = "urgent"
    URGENCY_PLANNED = "planned"
    URGENCY_CHOICES = [
        (URGENCY_CRITICAL, "Critical (within hours)"),
        (URGENCY_URGENT, "Urgent (within 24 hours)"),
        (URGENCY_PLANNED, "Planned (surgery / scheduled)"),
    ]

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blood_requests"
    )
    patient_name = models.CharField(max_length=100)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUP_CHOICES, db_index=True)
    bags_needed = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    urgency = models.CharField(max_length=10, choices=URGENCY_CHOICES, default=URGENCY_URGENT)
    hospital_name = models.CharField(max_length=150)
    area = models.ForeignKey(Area, on_delete=models.PROTECT, related_name="blood_requests")
    needed_by = models.DateTimeField(help_text="When the blood is needed.")
    contact_name = models.CharField(max_length=100)
    contact_phone = models.CharField(max_length=11, validators=[bd_phone_validator])
    document = models.ImageField(
        upload_to="requests/",
        blank=True,
        help_text="Optional photo of the doctor's requisition or prescription.",
    )
    note = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.blood_group} for {self.patient_name} at {self.hospital_name}"

    def get_absolute_url(self):
        return reverse("bloodrequests:detail", args=[self.pk])

    @property
    def is_open(self):
        return self.status == self.STATUS_OPEN

    @property
    def is_overdue(self):
        return self.is_open and self.needed_by < timezone.now()

    def matching_donors(self):
        """Eligible donors with a compatible blood group in the same district, nearest first."""
        from donors.models import Donor  # imported here to avoid a circular import

        return (
            Donor.objects.eligible()
            .for_blood_group(self.blood_group, include_compatible=True)
            .filter(area__district_id=self.area.district_id)
            .select_related("area__district")
            .nearest_first(blood_group=self.blood_group, area=self.area)
        )
