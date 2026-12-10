# Blood Emergency Finder

**Group 2:** a Django web application for blood emergencies. Someone who urgently needs blood can find
**nearby donors of a compatible blood group**, see **each donor's last donation date** (and whether they can
donate again yet), and post a **blood request** that automatically lists matching donors.

## How to run (2 steps)

The database (`db.sqlite3`), sample uploads (`media/`) and a superuser are already included, so no
migration or setup command is needed. Python 3.10 or newer is required.

```bash
pip install -r requirements.txt
python manage.py runserver
```

Open http://127.0.0.1:8000/

| Login | Username | Password |
|---|---|---|
| Admin (superuser), http://127.0.0.1:8000/admin/ | `admin` | `admin12345` |
| Demo donor | `demo_donor01` … `demo_donor40` | `demo12345` |
| Demo requester (owns the sample requests) | `demo_requester` | `demo12345` |

All demo phone numbers use the obviously fake pattern `01700000xxx` / `01900000xxx`.

Optional: run the automated tests with `python manage.py test`.

## Features

- **Donor search** by blood group, district and area. Donors in the same area are shown first, then the
  rest of the district; exact group matches come before compatible groups (e.g. O- for an A+ patient).
- **Eligibility from the last donation date.** Donors who donated recently are hidden from "can donate now"
  results until `DONATION_GAP_DAYS` (default 120 days, set in `settings.py`) have passed.
- **Blood requests** (full CRUD) with urgency, hospital, area, deadline and an optional photo of the doctor's
  requisition. Each request page lists eligible, compatible donors near the hospital.
- **Donor profiles** (full CRUD) with photo upload and donation history. Logging a donation updates the
  donor's last donation date automatically.
- **All 64 districts of Bangladesh.** Choosing a district filters the area list; if an area is missing, the
  user can type it and it is added automatically.
- **Call and WhatsApp buttons** with a pre-filled message. Donor phone numbers are visible only to
  logged-in users.
- Sign up / log in / log out, a personal dashboard, owner-only edit and delete.
- Admin panel with filters, search, inline editing and an "eligible now" column.
- Bootstrap 5 responsive design, plus a **Call 999** reminder on every page.

## Requirement checklist

| Requirement | Where |
|---|---|
| Runs with `runserver` after installing `requirements.txt` | see *How to run* |
| At least 2 apps | 5 apps: `core`, `accounts`, `locations`, `donors`, `bloodrequests` |
| At least 3 models, at least 2 ForeignKeys | 5 models: District, Area, Donor, Donation, BloodRequest; 6 FKs (see below) |
| All models in admin + superuser | `*/admin.py`; superuser `admin` is in the included database |
| Full CRUD on a main model | Donor and BloodRequest both have create, list/detail, edit, delete |
| Home, list, detail, form pages | `/`, `/donors/` & `/requests/`, `/donors/<id>/` & `/requests/<id>/`, `/donors/register/` & `/requests/new/` |
| Media files | donor photos (`media/donors/`), requisition photos (`media/requests/`) |
| Tests | `donors/tests.py`, `bloodrequests/tests.py` |

### Models and relationships

| Model | App | Foreign keys |
|---|---|---|
| District | locations | none |
| Area | locations | `district` → District |
| Donor | donors | `user` → User (one-to-one), `area` → Area |
| Donation | donors | `donor` → Donor, `blood_request` → BloodRequest (optional) |
| BloodRequest | bloodrequests | `created_by` → User, `area` → Area |

## Project structure

```
blood-emergency-finder/
├── bloodfinder/          # project settings and root URLs
├── core/                 # home page, dashboard, form styling, template tags, seed_demo command
├── accounts/             # sign up, log in, log out
├── locations/            # District and Area models, district → area picker
├── donors/               # Donor and Donation models, donor search, donor CRUD
├── bloodrequests/        # BloodRequest model, request CRUD, matching donors
├── templates/            # base.html, shared includes, confirm_delete.html
├── static/               # css/style.css, js/area-filter.js
├── media/                # uploaded photos
├── db.sqlite3            # database with demo data (in the submission zip)
├── manage.py
└── requirements.txt
```

## Limitations and future work

Location is matched by district and area, not GPS distance. Contacting donors relies on phone calls and
WhatsApp, not automatic SMS (which needs a paid SMS gateway). Donor information is self-reported and not
verified by a blood bank. Future work: map-based distance search, SMS alerts to matching donors, donor
verification, and a mobile app.

## Disclaimer

The eligibility shown on this site is a guide only. Every donor must be screened by the blood bank before donating.
