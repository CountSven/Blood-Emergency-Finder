from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import Case, F, IntegerField, Q, Value, When
from django.urls import reverse
from django.utils import timezone

from core.validators import bd_phone_validator
from locations.models import Area

from .blood import BLOOD_GROUP_CHOICES, compatible_donor_groups


def donation_gap():
    return timedelta(days=getattr(settings, "DONATION_GAP_DAYS", 120))


class DonorQuerySet(models.QuerySet):
    def eligible(self):
        """Donors who are available and have waited long enough since their last donation."""
        cutoff = timezone.localdate() - donation_gap()
        return self.filter(is_available=True).filter(
            Q(last_donation_date__isnull=True) | Q(last_donation_date__lte=cutoff)
        )

    def for_blood_group(self, blood_group, include_compatible=True):
        if include_compatible:
            return self.filter(blood_group__in=compatible_donor_groups(blood_group))
        return self.filter(blood_group=blood_group)

    def nearest_first(self, blood_group=None, area=None, district=None):
        """
        Order donors so the most useful ones come first:
        same area, then same district, then everyone else; an exact blood
        group match before a compatible one; and donors who donated longest
        ago (or never) before recent donors.
        """
        if area is not None:
            location_rank = Case(
                When(area=area, then=Value(0)),
                When(area__district=area.district, then=Value(1)),
                default=Value(2),
                output_field=IntegerField(),
            )
        elif district is not None:
            location_rank = Case(
                When(area__district=district, then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            )
        else:
            location_rank = Value(0, output_field=IntegerField())

        if blood_group:
            group_rank = Case(
                When(blood_group=blood_group, then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            )
        else:
            group_rank = Value(0, output_field=IntegerField())

        return self.annotate(location_rank=location_rank, group_rank=group_rank).order_by(
            "location_rank",
            "group_rank",
            F("last_donation_date").asc(nulls_first=True),
            "full_name",
        )


class Donor(models.Model):
    GENDER_CHOICES = [
        ("M", "Male"),
        ("F", "Female"),
        ("O", "Other"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="donor"
    )
    full_name = models.CharField(max_length=100)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUP_CHOICES, db_index=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    phone = models.CharField(max_length=11, validators=[bd_phone_validator])
    area = models.ForeignKey(Area, on_delete=models.PROTECT, related_name="donors")
    photo = models.ImageField(upload_to="donors/", blank=True)
    last_donation_date = models.DateField(
        null=True, blank=True, help_text="Leave empty if you have never donated."
    )
    is_available = models.BooleanField(
        default=True, help_text="Untick if you cannot donate for now (illness, travel, etc.)."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = DonorQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} ({self.blood_group})"

    def get_absolute_url(self):
        return reverse("donors:detail", args=[self.pk])

    @property
    def next_eligible_date(self):
        if self.last_donation_date is None:
            return None
        return self.last_donation_date + donation_gap()

    @property
    def is_eligible(self):
        """True if enough time has passed since the last donation."""
        next_date = self.next_eligible_date
        return next_date is None or timezone.localdate() >= next_date

    @property
    def can_donate_now(self):
        return self.is_available and self.is_eligible

    @property
    def days_since_last_donation(self):
        if self.last_donation_date is None:
            return None
        return (timezone.localdate() - self.last_donation_date).days

    def refresh_last_donation_date(self, removed_date=None):
        """
        Keep `last_donation_date` in step with the donation history.
        Called after a Donation is added or deleted.
        """
        latest = self.donations.aggregate(latest=models.Max("date"))["latest"]
        if latest and (self.last_donation_date is None or latest > self.last_donation_date):
            self.last_donation_date = latest
        elif removed_date and removed_date == self.last_donation_date:
            self.last_donation_date = latest
        self.save(update_fields=["last_donation_date", "updated_at"])


class Donation(models.Model):
    """One past blood donation by a donor (their donation history)."""

    donor = models.ForeignKey(Donor, on_delete=models.CASCADE, related_name="donations")
    blood_request = models.ForeignKey(
        "bloodrequests.BloodRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="donations",
        help_text="Optional: the request on this site that this donation answered.",
    )
    date = models.DateField()
    hospital = models.CharField(max_length=150)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.donor.full_name} on {self.date:%d %b %Y}"
