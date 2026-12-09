from django import forms

from .models import Area, District


class AreaSelect(forms.Select):
    """A <select> for areas where every option knows its district (data-district),
    so static/js/area-filter.js can show only the areas of the chosen district."""

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        instance = getattr(value, "instance", None)
        if instance is not None:
            option["attrs"]["data-district"] = str(instance.district_id)
        return option


def link_area_to_district(form, area_field="area", district_field="district"):
    """Give the area field an AreaSelect widget linked to the district <select>."""
    field = form.fields[area_field]
    field.widget = AreaSelect(attrs=field.widget.attrs)
    field.widget.attrs["data-district-select"] = f"id_{form.add_prefix(district_field)}"
    field.queryset = Area.objects.select_related("district")  # also refreshes the widget's options


class AreaPickerMixin:
    """
    For ModelForms that have an `area` ForeignKey.

    Adds a District dropdown (filters the Area list) and a text box for typing
    an area that is not in the list yet. A typed area is created automatically
    in the chosen district, so the area can always be filled in.
    """

    district_label = "District"
    area_label = "Area"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["district"] = forms.ModelChoiceField(
            queryset=District.objects.all(),
            required=False,
            empty_label="Select district",
            label=self.district_label,
        )
        self.fields["new_area"] = forms.CharField(
            required=False,
            max_length=80,
            label="Area not in the list? Type it here",
            help_text="Choose the district above, then type your area (e.g. Savar, Mirpur 10).",
        )

        area = self.fields["area"]
        area.required = False
        area.label = self.area_label
        area.empty_label = "Select area"
        link_area_to_district(self)

        instance_area_id = getattr(self.instance, "area_id", None)
        if instance_area_id and not self.is_bound:
            self.initial["district"] = self.instance.area.district_id

        # Put District first, then Area, then the "type your area" box.
        order = [name for name in self.fields if name not in ("district", "new_area")]
        position = order.index("area")
        order[position:position + 1] = ["district", "area", "new_area"]
        self.order_fields(order)

    def clean(self):
        cleaned = super().clean()
        area = cleaned.get("area")
        district = cleaned.get("district")
        new_area = " ".join((cleaned.get("new_area") or "").split())

        if area:
            cleaned["district"] = area.district
            return cleaned

        if not new_area:
            self.add_error("area", "Choose your area from the list, or type it in the box below.")
            return cleaned

        if district is None:
            self.add_error("district", "Choose the district your new area belongs to.")
            return cleaned

        # Only create the new area when everything else in the form is valid.
        if not self.errors:
            existing = Area.objects.filter(district=district, name__iexact=new_area).first()
            cleaned["area"] = existing or Area.objects.create(district=district, name=new_area)
        return cleaned
