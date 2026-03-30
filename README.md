# SMS System

School Management System with a Django multi-tenant backend and a React (Vite) frontend.

## Structure

sms/
+-- sms_backend/
+-- sms_frontend/
+-- README.md
+-- .gitignore

## Prereqs

- Python 3.11+
- Node.js 18+
- PostgreSQL
- Pillow (for image uploads)

## Backend (sms_backend)

1) Create venv and install deps

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

2) Configure env

Copy `.env.example` to `.env` and set values.
Note: current `sms_backend/config/settings.py` uses hardcoded values; wire env when ready.

3) Run

python manage.py migrate
python manage.py runserver

Media uploads are served at `/media/` in development (configured in settings + urls).

## Frontend (sms_frontend)

1) Install deps

npm install

2) Configure env

Copy `.env.example` to `.env` and set values.

3) Run

npm run dev

## Local tenancy

The backend expects tenant domains like `demo.localhost`.
Add entries to your hosts file if needed.

## Notes

- Do not commit `.env` files.
- `node_modules/`, `dist/`, `build/` are ignored by git.

## Render Deploy

This repo now includes a Render-ready Blueprint at [render.yaml](C:\Users\TYPING POOL\Desktop\sms-system-main\render.yaml) and a deploy image at [Dockerfile.render](C:\Users\TYPING POOL\Desktop\sms-system-main\Dockerfile.render).

Recommended shape:
- 1 Render web service for Django + the built React app
- 1 Render PostgreSQL database

Why this shape:
- same-origin frontend and API
- no frontend CORS wiring needed
- React routes are served by Django, so deep links like `/student-portal` work

Default demo bootstrap:
- `BOOTSTRAP_DEMO_DATA=true`
- tenant: `demo_school`
- admin login: `admin` / `admin123`
- parent login: `parent_abuya` / `parent123`
- student login: `STM2025001` / `STM2025001`

Before using this in a real production rollout:
- change `DEMO_ADMIN_PASS`
- set `BOOTSTRAP_DEMO_DATA=false` if you do not want demo data
- add any custom domain to `DJANGO_ALLOWED_HOSTS`
