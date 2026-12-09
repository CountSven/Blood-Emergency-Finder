from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BloodRequestForm, RequestFilterForm
from .models import BloodRequest


def request_list(request):
    """List page: blood requests, open ones by default, with simple filters."""
    form = RequestFilterForm(request.GET or None)
    requests_qs = BloodRequest.objects.select_related("area__district")

    status = "open"
    if form.is_bound and form.is_valid():
        data = form.cleaned_data
        status = data["status"] or "open"
        if data["blood_group"]:
            requests_qs = requests_qs.filter(blood_group=data["blood_group"])
        if data["district"]:
            requests_qs = requests_qs.filter(area__district=data["district"])

    if status != "all":
        requests_qs = requests_qs.filter(status=status)

    if status == "open":
        # Most pressing first: whatever is needed soonest.
        requests_qs = requests_qs.order_by("needed_by")

    page = Paginator(requests_qs, 10).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "bloodrequests/request_list.html",
        {"form": form, "page_obj": page, "status": status, "querystring": query.urlencode()},
    )


def request_detail(request, pk):
    """Detail page: the request plus eligible, compatible donors nearby."""
    blood_request = get_object_or_404(
        BloodRequest.objects.select_related("area__district", "created_by"), pk=pk
    )
    matching_donors = blood_request.matching_donors()[:20] if blood_request.is_open else []
    is_owner = request.user.is_authenticated and blood_request.created_by_id == request.user.id
    return render(
        request,
        "bloodrequests/request_detail.html",
        {"blood_request": blood_request, "matching_donors": matching_donors, "is_owner": is_owner},
    )


@login_required
def request_create(request):
    if request.method == "POST":
        form = BloodRequestForm(request.POST, request.FILES)
        if form.is_valid():
            blood_request = form.save(commit=False)
            blood_request.created_by = request.user
            blood_request.save()
            messages.success(
                request, "Your request is posted. Matching donors near the hospital are listed below."
            )
            return redirect(blood_request)
    else:
        initial = {}
        donor = getattr(request.user, "donor", None)
        if donor is not None:
            initial = {"contact_name": donor.full_name, "contact_phone": donor.phone}
        form = BloodRequestForm(initial=initial)
    return render(request, "bloodrequests/request_form.html", {"form": form, "is_new": True})


@login_required
def request_edit(request, pk):
    blood_request = get_object_or_404(BloodRequest, pk=pk, created_by=request.user)
    if request.method == "POST":
        form = BloodRequestForm(request.POST, request.FILES, instance=blood_request)
        if form.is_valid():
            form.save()
            messages.success(request, "Request updated.")
            return redirect(blood_request)
    else:
        form = BloodRequestForm(instance=blood_request)
    return render(
        request,
        "bloodrequests/request_form.html",
        {"form": form, "blood_request": blood_request, "is_new": False},
    )


@login_required
def request_delete(request, pk):
    blood_request = get_object_or_404(BloodRequest, pk=pk, created_by=request.user)
    if request.method == "POST":
        if blood_request.document:
            blood_request.document.delete(save=False)
        blood_request.delete()
        messages.success(request, "Request deleted.")
        return redirect("core:dashboard")
    return render(
        request,
        "confirm_delete.html",
        {
            "object_label": f"the request for {blood_request.patient_name} ({blood_request.blood_group})",
            "cancel_url": blood_request.get_absolute_url(),
        },
    )


@login_required
@require_POST
def request_set_status(request, pk, status):
    blood_request = get_object_or_404(BloodRequest, pk=pk, created_by=request.user)
    valid = dict(BloodRequest.STATUS_CHOICES)
    if status in valid:
        blood_request.status = status
        blood_request.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Request marked as {valid[status].lower()}.")
    return redirect(blood_request)
