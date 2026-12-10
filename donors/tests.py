from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from locations.models import Area, District

from .blood import compatible_donor_groups
from .models import Donation, Donor

User = get_user_model()


class CompatibilityTests(TestCase):
    def test_o_negative_only_receives_o_negative(self):
        self.assertEqual(compatible_donor_groups("O-"), ["O-"])

    def test_ab_positive_receives_everyone(self):
        self.assertEqual(len(compatible_donor_groups("AB+")), 8)

    def test_a_positive(self):
        self.assertCountEqual(compatible_donor_groups("A+"), ["A+", "A-", "O+", "O-"])


class DonorTestMixin:
    def setUp(self):
        self.dhaka = District.objects.create(name="Dhaka")
        self.ctg = District.objects.create(name="Chattogram")
        self.mirpur = Area.objects.create(district=self.dhaka, name="Mirpur")
        self.uttara = Area.objects.create(district=self.dhaka, name="Uttara")
        self.agrabad = Area.objects.create(district=self.ctg, name="Agrabad")
        self.counter = 0

    def make_donor(self, group, area, days_ago=None, available=True):
        self.counter += 1
        user = User.objects.create_user(f"user{self.counter}", password="pass12345!")
        last = timezone.localdate() - timedelta(days=days_ago) if days_ago is not None else None
        return Donor.objects.create(
            user=user,
            full_name=f"Donor {self.counter}",
            blood_group=group,
            gender="M",
            phone=f"01700000{self.counter:03d}",
            area=area,
            last_donation_date=last,
            is_available=available,
        )


class EligibilityTests(DonorTestMixin, TestCase):
    def test_never_donated_is_eligible(self):
        self.assertTrue(self.make_donor("A+", self.mirpur).is_eligible)

    def test_recent_donor_is_not_eligible(self):
        donor = self.make_donor("A+", self.mirpur, days_ago=10)
        self.assertFalse(donor.is_eligible)
        self.assertNotIn(donor, Donor.objects.eligible())

    def test_donor_eligible_after_gap(self):
        donor = self.make_donor("A+", self.mirpur, days_ago=settings.DONATION_GAP_DAYS)
        self.assertTrue(donor.is_eligible)
        self.assertIn(donor, Donor.objects.eligible())

    def test_unavailable_donor_excluded(self):
        donor = self.make_donor("A+", self.mirpur, available=False)
        self.assertNotIn(donor, Donor.objects.eligible())

    def test_adding_and_deleting_donation_updates_last_date(self):
        donor = self.make_donor("B+", self.mirpur)
        when = timezone.localdate() - timedelta(days=5)
        donation = Donation.objects.create(donor=donor, date=when, hospital="DMCH")
        donor.refresh_last_donation_date()
        self.assertEqual(donor.last_donation_date, when)

        donation.delete()
        donor.refresh_last_donation_date(removed_date=when)
        self.assertIsNone(donor.last_donation_date)


class SearchTests(DonorTestMixin, TestCase):
    def test_nearest_and_exact_group_first(self):
        far = self.make_donor("A+", self.uttara)
        compatible_near = self.make_donor("O-", self.mirpur)
        exact_near = self.make_donor("A+", self.mirpur)
        self.make_donor("A+", self.agrabad)  # other district, filtered out
        self.make_donor("B+", self.mirpur)  # incompatible

        response = self.client.get(
            reverse("donors:list"),
            {"blood_group": "A+", "area": self.mirpur.pk, "include_compatible": "on", "eligible_only": "on"},
        )
        self.assertEqual(response.status_code, 200)
        results = list(response.context["page_obj"])
        self.assertEqual(results, [exact_near, compatible_near, far])

    def test_phone_hidden_for_anonymous_users(self):
        donor = self.make_donor("A+", self.mirpur)
        response = self.client.get(reverse("donors:detail", args=[donor.pk]))
        self.assertNotContains(response, donor.phone)
        self.client.login(username=donor.user.username, password="pass12345!")
        response = self.client.get(reverse("donors:detail", args=[donor.pk]))
        self.assertContains(response, donor.phone)


class DonorCrudTests(DonorTestMixin, TestCase):
    def test_register_edit_delete(self):
        User.objects.create_user("newbie", password="pass12345!")
        self.client.login(username="newbie", password="pass12345!")

        response = self.client.post(reverse("donors:register"), {
            "full_name": "New Donor",
            "blood_group": "O+",
            "gender": "F",
            "phone": "01711111111",
            "area": self.mirpur.pk,
            "is_available": "on",
        })
        donor = Donor.objects.get(user__username="newbie")
        self.assertRedirects(response, donor.get_absolute_url())

        self.client.post(reverse("donors:edit", args=[donor.pk]), {
            "full_name": "Renamed Donor",
            "blood_group": "O+",
            "gender": "F",
            "phone": "01711111111",
            "area": self.uttara.pk,
        })
        donor.refresh_from_db()
        self.assertEqual(donor.full_name, "Renamed Donor")
        self.assertFalse(donor.is_available)

        self.client.post(reverse("donors:delete", args=[donor.pk]))
        self.assertFalse(Donor.objects.filter(pk=donor.pk).exists())

    def test_register_with_typed_new_area(self):
        User.objects.create_user("gazipur", password="pass12345!")
        self.client.login(username="gazipur", password="pass12345!")
        self.client.post(reverse("donors:register"), {
            "full_name": "Tongi Donor",
            "blood_group": "B+",
            "gender": "M",
            "phone": "01722222222",
            "district": self.dhaka.pk,
            "new_area": "  Savar ",
            "is_available": "on",
        })
        donor = Donor.objects.get(user__username="gazipur")
        self.assertEqual(donor.area.name, "Savar")
        self.assertEqual(donor.area.district, self.dhaka)

    def test_area_required(self):
        User.objects.create_user("noarea", password="pass12345!")
        self.client.login(username="noarea", password="pass12345!")
        response = self.client.post(reverse("donors:register"), {
            "full_name": "No Area",
            "blood_group": "B+",
            "gender": "M",
            "phone": "01733333333",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Donor.objects.filter(user__username="noarea").exists())
        self.assertContains(response, "Choose your area from the list")

    def test_cannot_edit_someone_else(self):
        other = self.make_donor("A+", self.mirpur)
        User.objects.create_user("intruder", password="pass12345!")
        self.client.login(username="intruder", password="pass12345!")
        response = self.client.get(reverse("donors:edit", args=[other.pk]))
        self.assertEqual(response.status_code, 404)
