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

## For the team: building the submission zip

Do this once, on one computer, in a **fresh** virtual environment so the migrations match the Django
version in `requirements.txt`:

```bash
python -m venv venv
venv\Scripts\activate              # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt

python manage.py makemigrations    # creates the migrations/0001_initial.py files
python manage.py migrate           # creates db.sqlite3
python manage.py seed_demo         # 64 districts, superuser, 40 donors with photos, sample requests
python manage.py test              # optional check, should end with OK
python manage.py runserver         # take the report screenshots now
```

Then zip the project folder **without** `venv/` and name it `Group2_BloodEmergencyFinder.zip`. It must contain
`db.sqlite3`, `media/`, every app's `migrations/` folder, `templates/`, `static/`, `manage.py` and `requirements.txt`.

`db.sqlite3` and `media/` are in `.gitignore` on purpose: GitHub gets the code (including the
`migrations/` folders), the zip gets the code plus the data.

## GitHub: commits from every member

1. One member creates a **public** repository (e.g. `blood-emergency-finder`) and pushes the starting code:

   ```bash
   git init
   git add .
   git commit -m "Project setup: settings, base template, requirements"
   git branch -M main
   git remote add origin https://github.com/<username>/blood-emergency-finder.git
   git push -u origin main
   ```

2. Add the other members (and the teacher) under **Settings → Collaborators**.
3. Each member commits **their own part** with their own GitHub account. Suggested split:

   | Member | Owns | Example commits |
   |---|---|---|
   | 1 | `bloodfinder/` settings, `core` (home, dashboard, base template, CSS, seed command) | "Add home page with donor search", "Add demo data command" |
   | 2 | `locations` + `accounts` (models, area picker, admin, signup/login) | "Add District and Area models", "Add signup and login pages" |
   | 3 | `donors` (models, search, CRUD, donation history, tests) | "Add donor search with compatibility", "Add donation history" |
   | 4 | `bloodrequests` (models, CRUD, matching donors, tests) | "Add blood request CRUD", "Show matching donors on request page" |

   Commit small and often (`git pull` → change → `git add` → `git commit` → `git push`).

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
