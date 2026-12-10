from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from bloodrequests.models import BloodRequest
from donors.forms import DonorSearchForm
from donors.models import Donation, Donor


def home(request):
    open_requests = BloodRequest.objects.filter(status=BloodRequest.STATUS_OPEN)
    context = {
        "search_form": DonorSearchForm(),
        "stats": {
            "donors": Donor.objects.count(),
            "ready_donors": Donor.objects.eligible().count(),
            "open_requests": open_requests.count(),
            "donations": Donation.objects.count(),
        },
        "latest_requests": open_requests.select_related("area__district").order_by("needed_by")[:6],
    }
    return render(request, "core/home.html", context)


@login_required
def dashboard(request):
    donor = Donor.objects.filter(user=request.user).select_related("area__district").first()
    context = {
        "donor": donor,
        "donations": donor.donations.all() if donor else [],
        "my_requests": request.user.blood_requests.select_related("area__district"),
    }
    return render(request, "core/dashboard.html", context)
