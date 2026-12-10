from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import DonationForm, DonorForm, DonorSearchForm
from .models import Donation, Donor


def donor_list(request):
    """List page: all donors, or search results when a blood group is chosen."""
    donors = Donor.objects.select_related("area__district")
    searching = "blood_group" in request.GET
    search_group = ""

    if searching:
        form = DonorSearchForm(request.GET)
        if form.is_valid():
            data = form.cleaned_data
            blood_group = search_group = data["blood_group"]
            area = data["area"]
            district = data["district"] or (area.district if area else None)

            donors = donors.for_blood_group(blood_group, data["include_compatible"])
            if data["eligible_only"]:
                donors = donors.eligible()
            if district:
                donors = donors.filter(area__district=district)
            donors = donors.nearest_first(blood_group=blood_group, area=area, district=district)
        else:
            donors = donors.none()
    else:
        form = DonorSearchForm()

    page = Paginator(donors, 12).get_page(request.GET.get("page"))

    # Keep the search filters in pagination links.
    query = request.GET.copy()
    query.pop("page", None)

    return render(
        request,
        "donors/donor_list.html",
        {
            "form": form,
            "page_obj": page,
            "searching": searching,
            "search_group": search_group,
            "querystring": query.urlencode(),
        },
    )


def donor_detail(request, pk):
    donor = get_object_or_404(Donor.objects.select_related("area__district", "user"), pk=pk)
    donations = donor.donations.select_related("blood_request")[:10]
    is_owner = request.user.is_authenticated and donor.user_id == request.user.id
    return render(
        request,
        "donors/donor_detail.html",
        {"donor": donor, "donations": donations, "is_owner": is_owner},
    )


@login_required
def donor_register(request):
    """Create: the logged-in user registers as a donor (one profile per user)."""
    existing = Donor.objects.filter(user=request.user).first()
    if existing:
        messages.info(request, "You are already registered as a donor. You can update your profile here.")
        return redirect("donors:edit", pk=existing.pk)

    if request.method == "POST":
        form = DonorForm(request.POST, request.FILES)
        if form.is_valid():
            donor = form.save(commit=False)
            donor.user = request.user
            donor.save()
            messages.success(request, "Thank you for registering as a blood donor!")
            return redirect(donor)
    else:
        form = DonorForm(initial={"is_available": True})
    return render(request, "donors/donor_form.html", {"form": form, "is_new": True})


@login_required
def donor_edit(request, pk):
    """Update: only the owner can edit their donor profile."""
    donor = get_object_or_404(Donor, pk=pk, user=request.user)
    if request.method == "POST":
        form = DonorForm(request.POST, request.FILES, instance=donor)
        if form.is_valid():
            form.save()
            messages.success(request, "Your donor profile has been updated.")
            return redirect(donor)
    else:
        form = DonorForm(instance=donor)
    return render(request, "donors/donor_form.html", {"form": form, "donor": donor, "is_new": False})


@login_required
def donor_delete(request, pk):
    """Delete: only the owner can remove their donor profile."""
    donor = get_object_or_404(Donor, pk=pk, user=request.user)
    if request.method == "POST":
        if donor.photo:
            donor.photo.delete(save=False)
        donor.delete()
        messages.success(request, "Your donor profile has been deleted.")
        return redirect("core:dashboard")
    return render(
        request,
        "confirm_delete.html",
        {
            "object_label": f"your donor profile ({donor.full_name}, {donor.blood_group})",
            "cancel_url": donor.get_absolute_url(),
        },
    )


@login_required
def donation_add(request):
    """Log a new donation for the current user's donor profile."""
    donor = Donor.objects.filter(user=request.user).first()
    if donor is None:
        messages.warning(request, "Please register as a donor first.")
        return redirect("donors:register")

    if request.method == "POST":
        form = DonationForm(request.POST)
        if form.is_valid():
            donation = form.save(commit=False)
            donation.donor = donor
            donation.save()
            donor.refresh_last_donation_date()
            messages.success(request, "Donation added. Thank you for saving a life!")
            return redirect("core:dashboard")
    else:
        form = DonationForm()
    return render(request, "donors/donation_form.html", {"form": form, "donor": donor})


@login_required
def donation_delete(request, pk):
    donation = get_object_or_404(Donation, pk=pk, donor__user=request.user)
    if request.method == "POST":
        donor = donation.donor
        removed_date = donation.date
        donation.delete()
        donor.refresh_last_donation_date(removed_date=removed_date)
        messages.success(request, "Donation record deleted.")
        return redirect("core:dashboard")
    return render(
        request,
        "confirm_delete.html",
        {
            "object_label": f"the donation on {donation.date:%d %b %Y} at {donation.hospital}",
            "cancel_url": reverse("core:dashboard"),
        },
    )
