"""
Fill the database with demo data so the site can be shown straight away.

    python manage.py seed_demo            # locations + admin + 40 demo donors + requests
    python manage.py seed_demo --donors 60
    python manage.py seed_demo --reset    # delete previous demo users/data first

All demo phone numbers follow the obviously fake pattern 01700000xxx / 01900000xxx.
"""
import io
import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from bloodrequests.models import BloodRequest
from donors.models import Donation, Donor
from locations.models import Area, District

User = get_user_model()

LOCATIONS = {
    "Dhaka": ["Mirpur", "Dhanmondi", "Uttara", "Mohammadpur", "Gulshan", "Motijheel", "Badda", "Old Dhaka"],
    "Chattogram": ["Agrabad", "Panchlaish", "Halishahar", "Chawkbazar"],
    "Sylhet": ["Zindabazar", "Amberkhana", "Shahjalal Upashahar"],
    "Rajshahi": ["Shaheb Bazar", "Uposhohor", "Kazla"],
    "Khulna": ["Sonadanga", "Khalishpur", "Boyra"],
}

HOSPITALS = {
    "Dhaka": ["Dhaka Medical College Hospital", "BSMMU", "Square Hospital", "Kurmitola General Hospital"],
    "Chattogram": ["Chittagong Medical College Hospital", "Chevron Hospital"],
    "Sylhet": ["Sylhet MAG Osmani Medical College Hospital"],
    "Rajshahi": ["Rajshahi Medical College Hospital"],
    "Khulna": ["Khulna Medical College Hospital"],
}

FIRST_NAMES_M = ["Rahim", "Karim", "Tanvir", "Sakib", "Arif", "Nayeem", "Fahim", "Rafiq", "Imran", "Shuvo",
                 "Mahin", "Rakib", "Hasan", "Sabbir", "Jubayer", "Asif"]
FIRST_NAMES_F = ["Nusrat", "Farhana", "Sumaiya", "Tasnim", "Mim", "Riya", "Sadia", "Anika", "Lamia",
                 "Jannat", "Ishrat", "Mehjabin"]
LAST_NAMES = ["Ahmed", "Hossain", "Islam", "Rahman", "Chowdhury", "Khan", "Uddin", "Akter", "Sarker",
              "Das", "Roy", "Mia", "Karim", "Haque"]

# Rough blood group spread in Bangladesh (B+ and O+ most common).
GROUP_WEIGHTS = {"B+": 30, "O+": 29, "A+": 25, "AB+": 8, "B-": 2, "O-": 2, "A-": 2, "AB-": 1}

AVATAR_COLOURS = ["#b3122a", "#7d0c1d", "#d63384", "#6f42c1", "#0d6efd", "#198754", "#fd7e14", "#20c997"]

DEMO_PREFIX = "demo_"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin12345"
DEMO_PASSWORD = "demo12345"


def load_font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # very old Pillow
        return ImageFont.load_default()


def make_avatar(initials, colour):
    """A simple round-ish coloured avatar PNG with the donor's initials."""
    img = Image.new("RGB", (256, 256), colour)
    draw = ImageDraw.Draw(img)
    font = load_font(110)
    draw.text((128, 128), initials, fill="white", font=font, anchor="mm")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())


def make_requisition(blood_request):
    """A sample 'doctor's requisition' image so the media upload feature has something to show."""
    img = Image.new("RGB", (800, 1000), "white")
    draw = ImageDraw.Draw(img)
    title = load_font(42)
    body = load_font(30)
    draw.rectangle([0, 0, 800, 120], fill="#b3122a")
    draw.text((40, 60), "BLOOD REQUISITION (SAMPLE)", fill="white", font=title, anchor="lm")
    lines = [
        f"Hospital: {blood_request.hospital_name}",
        f"Patient: {blood_request.patient_name}",
        f"Blood group: {blood_request.blood_group}",
        f"Bags required: {blood_request.bags_needed}",
        f"Required by: {timezone.localtime(blood_request.needed_by):%d %b %Y, %I:%M %p}",
        "",
        "Demo image generated for the Blood",
        "Emergency Finder project. Not a real",
        "medical document.",
    ]
    y = 180
    for line in lines:
        draw.text((40, y), line, fill="#222222", font=body)
        y += 55
    draw.line([(450, 880), (740, 880)], fill="#222222", width=2)
    draw.text((450, 895), "Doctor's signature", fill="#666666", font=load_font(24))
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())


class Command(BaseCommand):
    help = "Create locations, an admin user, demo donors (with photos) and demo blood requests."

    def add_arguments(self, parser):
        parser.add_argument("--donors", type=int, default=40, help="How many demo donors to create.")
        parser.add_argument("--reset", action="store_true", help="Delete existing demo users and their data first.")
        parser.add_argument("--seed", type=int, default=2, help="Random seed (same seed = same demo data).")

    @transaction.atomic
    def handle(self, *args, **options):
        rng = random.Random(options["seed"])

        if options["reset"]:
            deleted, _ = User.objects.filter(username__startswith=DEMO_PREFIX).delete()
            self.stdout.write(f"Removed {deleted} demo objects.")

        self.create_locations()
        self.create_admin()

        if User.objects.filter(username__startswith=DEMO_PREFIX).exists():
            self.stdout.write(self.style.WARNING(
                "Demo users already exist; skipping donors and requests. Use --reset to recreate them."
            ))
            return

        areas = list(Area.objects.select_related("district"))
        requests = self.create_requests(rng, areas)
        self.create_donors(rng, areas, options["donors"], requests)

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write(f"  Admin login: {ADMIN_USERNAME} / {ADMIN_PASSWORD}  (change this before any real use)")
        self.stdout.write(f"  Any demo user, e.g. {DEMO_PREFIX}donor01 / {DEMO_PASSWORD}")

    # ------------------------------------------------------------------ helpers

    def create_locations(self):
        for district_name, area_names in LOCATIONS.items():
            district, _ = District.objects.get_or_create(name=district_name)
            for area_name in area_names:
                Area.objects.get_or_create(district=district, name=area_name)
        self.stdout.write(f"Locations: {District.objects.count()} districts, {Area.objects.count()} areas.")

    def create_admin(self):
        if not User.objects.filter(username=ADMIN_USERNAME).exists():
            User.objects.create_superuser(ADMIN_USERNAME, "admin@example.com", ADMIN_PASSWORD)
            self.stdout.write(f"Superuser created: {ADMIN_USERNAME}")

    def create_requests(self, rng, areas):
        requester = User.objects.create_user(f"{DEMO_PREFIX}requester", "requester@example.com", DEMO_PASSWORD)
        now = timezone.now()
        specs = [
            ("Abdul Mannan", "O-", 2, BloodRequest.URGENCY_CRITICAL, 5, "Mirpur"),
            ("Rokeya Begum", "B+", 1, BloodRequest.URGENCY_URGENT, 20, "Dhanmondi"),
            ("Shahidul Islam", "A+", 3, BloodRequest.URGENCY_PLANNED, 72, "Panchlaish"),
            ("Baby of Sharmin", "AB-", 1, BloodRequest.URGENCY_CRITICAL, 3, "Zindabazar"),
            ("Kamal Hossain", "O+", 2, BloodRequest.URGENCY_URGENT, 18, "Uttara"),
        ]
        created = []
        for i, (patient, group, bags, urgency, hours, area_name) in enumerate(specs, start=1):
            area = next(a for a in areas if a.name == area_name)
            br = BloodRequest(
                created_by=requester,
                patient_name=patient,
                blood_group=group,
                bags_needed=bags,
                urgency=urgency,
                hospital_name=rng.choice(HOSPITALS[area.district.name]),
                area=area,
                needed_by=now + timedelta(hours=hours),
                contact_name=f"{rng.choice(FIRST_NAMES_M)} {rng.choice(LAST_NAMES)}",
                contact_phone=f"01900000{i:03d}",
                note="Patient admitted. Please call before coming. (Demo request)",
            )
            br.document.save(f"requisition_{i}.png", make_requisition(br), save=False)
            br.save()
            created.append(br)

        # One already fulfilled request, to show the status feature.
        done = BloodRequest.objects.create(
            created_by=requester,
            patient_name="Nasima Akter",
            blood_group="B+",
            bags_needed=1,
            urgency=BloodRequest.URGENCY_URGENT,
            hospital_name="Dhaka Medical College Hospital",
            area=next(a for a in areas if a.name == "Motijheel"),
            needed_by=now - timedelta(days=3),
            contact_name="Jamal Uddin",
            contact_phone="01900000099",
            status=BloodRequest.STATUS_FULFILLED,
        )
        created.append(done)
        self.stdout.write(f"Blood requests: {len(created)} created.")
        return created

    def create_donors(self, rng, areas, count, requests):
        groups = list(GROUP_WEIGHTS)
        weights = list(GROUP_WEIGHTS.values())
        today = timezone.localdate()
        fulfilled = [r for r in requests if r.status == BloodRequest.STATUS_FULFILLED]

        for i in range(1, count + 1):
            gender = rng.choice(["M", "F"])
            first = rng.choice(FIRST_NAMES_M if gender == "M" else FIRST_NAMES_F)
            last = rng.choice(LAST_NAMES)
            # Make sure every blood group has at least one donor in Dhaka.
            if i <= len(groups):
                group = groups[i - 1]
                area = rng.choice([a for a in areas if a.district.name == "Dhaka"])
            else:
                group = rng.choices(groups, weights)[0]
                area = rng.choice(areas)

            user = User.objects.create_user(f"{DEMO_PREFIX}donor{i:02d}", f"donor{i}@example.com", DEMO_PASSWORD)
            donor = Donor(
                user=user,
                full_name=f"{first} {last}",
                blood_group=group,
                gender=gender,
                phone=f"01700000{i:03d}",
                area=area,
                is_available=rng.random() > 0.1,
            )
            if rng.random() < 0.75:  # most demo donors get a photo
                donor.photo.save(
                    f"donor_{i:02d}.png",
                    make_avatar(first[0] + last[0], rng.choice(AVATAR_COLOURS)),
                    save=False,
                )
            donor.save()

            # Donation history: 0-3 past donations spread over the last two years.
            for n in range(rng.choice([0, 1, 1, 2, 3])):
                days_ago = rng.randint(10, 700) if n == 0 else rng.randint(200, 900)
                Donation.objects.create(
                    donor=donor,
                    date=today - timedelta(days=days_ago),
                    hospital=rng.choice(HOSPITALS[area.district.name]),
                    blood_request=fulfilled[0] if (fulfilled and group == "B+" and n == 0 and i % 5 == 0) else None,
                )
            donor.refresh_last_donation_date()

        self.stdout.write(f"Donors: {count} created with donation histories.")
