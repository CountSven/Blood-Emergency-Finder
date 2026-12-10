from django.urls import path

from . import views

app_name = "donors"

urlpatterns = [
    path("", views.donor_list, name="list"),
    path("register/", views.donor_register, name="register"),
    path("<int:pk>/", views.donor_detail, name="detail"),
    path("<int:pk>/edit/", views.donor_edit, name="edit"),
    path("<int:pk>/delete/", views.donor_delete, name="delete"),
    path("donations/add/", views.donation_add, name="donation_add"),
    path("donations/<int:pk>/delete/", views.donation_delete, name="donation_delete"),
]
