from django import forms
from django.utils import timezone

from core.forms import BootstrapFormMixin
from locations.forms import AreaPickerMixin, link_area_to_district
from locations.models import Area, District

from .blood import BLOOD_GROUP_CHOICES
from .models import Donation, Donor


class DonorForm(BootstrapFormMixin, AreaPickerMixin, forms.ModelForm):
    district_label = "District"
    area_label = "Area (where you usually stay)"

    class Meta:
        model = Donor
        fields = [
            "full_name",
            "blood_group",
            "gender",
            "phone",
            "area",
            "photo",
            "last_donation_date",
            "is_available",
        ]
        widgets = {
            "last_donation_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "phone": forms.TextInput(attrs={"placeholder": "01712345678"}),
        }
        labels = {
            "is_available": "I am available to donate",
        }

    def clean_last_donation_date(self):
        value = self.cleaned_data.get("last_donation_date")
        if value and value > timezone.localdate():
            raise forms.ValidationError("The last donation date cannot be in the future.")
        return value


class DonationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Donation
        fields = ["date", "hospital", "note"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }
        labels = {"date": "Donation date", "hospital": "Hospital / blood bank"}

    def clean_date(self):
        value = self.cleaned_data.get("date")
        if value and value > timezone.localdate():
            raise forms.ValidationError("The donation date cannot be in the future.")
        return value


class DonorSearchForm(BootstrapFormMixin, forms.Form):
    blood_group = forms.ChoiceField(
        choices=[("", "Select blood group")] + BLOOD_GROUP_CHOICES,
        label="Blood group needed",
    )
    district = forms.ModelChoiceField(
        queryset=District.objects.all(), required=False, empty_label="Any district"
    )
    area = forms.ModelChoiceField(
        queryset=Area.objects.select_related("district"),
        required=False,
        empty_label="Any area",
        help_text="Donors in this area are shown first.",
    )
    include_compatible = forms.BooleanField(
        required=False, initial=True, label="Include compatible groups (e.g. O- for A+)"
    )
    eligible_only = forms.BooleanField(
        required=False, initial=True, label="Only donors who can donate now"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        link_area_to_district(self)  # choosing a district filters the area list

    def clean(self):
        cleaned = super().clean()
        area = cleaned.get("area")
        district = cleaned.get("district")
        if area and district and area.district_id != district.id:
            self.add_error("area", f"{area.name} is not in {district.name}.")
        return cleaned
