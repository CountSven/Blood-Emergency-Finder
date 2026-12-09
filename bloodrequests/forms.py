from django import forms
from django.utils import timezone

from core.forms import BootstrapFormMixin
from donors.blood import BLOOD_GROUP_CHOICES
from locations.forms import AreaPickerMixin
from locations.models import District

from .models import BloodRequest


class BloodRequestForm(BootstrapFormMixin, AreaPickerMixin, forms.ModelForm):
    district_label = "Hospital district"
    area_label = "Hospital area"

    class Meta:
        model = BloodRequest
        fields = [
            "patient_name",
            "blood_group",
            "bags_needed",
            "urgency",
            "hospital_name",
            "area",
            "needed_by",
            "contact_name",
            "contact_phone",
            "document",
            "note",
        ]
        widgets = {
            "needed_by": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "note": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Patient condition, ward/bed number, etc."}
            ),
            "contact_phone": forms.TextInput(attrs={"placeholder": "01712345678"}),
        }
        labels = {
            "document": "Requisition / prescription photo (optional)",
        }

    def clean_needed_by(self):
        value = self.cleaned_data.get("needed_by")
        # A brand-new request must be for the future; old ones may be edited later.
        if value and self.instance.pk is None and value < timezone.now():
            raise forms.ValidationError("For a new request, this time must be in the future.")
        return value


class RequestFilterForm(BootstrapFormMixin, forms.Form):
    STATUS_FILTER_CHOICES = [("open", "Open"), ("fulfilled", "Fulfilled"), ("all", "All")]

    blood_group = forms.ChoiceField(
        choices=[("", "Any blood group")] + BLOOD_GROUP_CHOICES, required=False
    )
    district = forms.ModelChoiceField(
        queryset=District.objects.all(), required=False, empty_label="Any district"
    )
    status = forms.ChoiceField(choices=STATUS_FILTER_CHOICES, required=False)
