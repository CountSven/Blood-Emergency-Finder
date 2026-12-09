from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from donors.models import Donor
from locations.models import Area, District

from .models import BloodRequest

User = get_user_model()


class BloodRequestTests(TestCase):
    def setUp(self):
        dhaka = District.objects.create(name="Dhaka")
        self.mirpur = Area.objects.create(district=dhaka, name="Mirpur")
        self.uttara = Area.objects.create(district=dhaka, name="Uttara")
        self.user = User.objects.create_user("patientfamily", password="pass12345!")

    def make_request(self, group="B+", **extra):
        data = dict(
            created_by=self.user,
            patient_name="Patient",
            blood_group=group,
            bags_needed=1,
            hospital_name="DMCH",
            area=self.mirpur,
            needed_by=timezone.now() + timedelta(hours=6),
            contact_name="Relative",
            contact_phone="01900000001",
        )
        data.update(extra)
        return BloodRequest.objects.create(**data)

    def make_donor(self, username, group, area, days_ago=None):
        user = User.objects.create_user(username, password="pass12345!")
        last = timezone.localdate() - timedelta(days=days_ago) if days_ago else None
        return Donor.objects.create(
            user=user, full_name=username, blood_group=group, gender="M",
            phone="01700000001", area=area, last_donation_date=last,
        )

    def test_matching_donors(self):
        exact = self.make_donor("exact", "B+", self.mirpur)
        universal = self.make_donor("universal", "O-", self.uttara)
        self.make_donor("recent", "B+", self.mirpur, days_ago=5)  # not eligible yet
        self.make_donor("wronggroup", "A+", self.mirpur)  # incompatible
        request = self.make_request("B+")
        self.assertEqual(list(request.matching_donors()), [exact, universal])

    def test_create_requires_login(self):
        response = self.client.get(reverse("bloodrequests:create"))
        self.assertEqual(response.status_code, 302)

    def test_create_update_delete(self):
        self.client.login(username="patientfamily", password="pass12345!")
        needed = (timezone.localtime() + timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M")
        response = self.client.post(reverse("bloodrequests:create"), {
            "patient_name": "Rahima",
            "blood_group": "A+",
            "bags_needed": 2,
            "urgency": "critical",
            "hospital_name": "Square Hospital",
            "area": self.mirpur.pk,
            "needed_by": needed,
            "contact_name": "Karim",
            "contact_phone": "01812345678",
        })
        br = BloodRequest.objects.get(patient_name="Rahima")
        self.assertRedirects(response, br.get_absolute_url())

        self.client.post(reverse("bloodrequests:set_status", args=[br.pk, "fulfilled"]))
        br.refresh_from_db()
        self.assertEqual(br.status, BloodRequest.STATUS_FULFILLED)

        self.client.post(reverse("bloodrequests:delete", args=[br.pk]))
        self.assertFalse(BloodRequest.objects.filter(pk=br.pk).exists())

    def test_list_and_detail_pages(self):
        br = self.make_request()
        self.assertContains(self.client.get(reverse("bloodrequests:list")), br.patient_name)
        self.assertContains(self.client.get(br.get_absolute_url()), br.hospital_name)
        self.assertEqual(self.client.get(reverse("core:home")).status_code, 200)
