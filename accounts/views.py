from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import SignUpForm


def signup(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                "Welcome! Your account is ready. Register as a donor below, "
                "or go to the dashboard to post a blood request.",
            )
            return redirect("donors:register")
    else:
        form = SignUpForm()
    return render(request, "accounts/signup.html", {"form": form})
