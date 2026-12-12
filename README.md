# DeliverEase

DeliverEase is a Django-based delivery platform built for customers and couriers to create and track delivery jobs, and for couriers to manage deliveries and update job progress.

> **Current status:** The project was functional when originally built and is now partially functional. The landing page, login, and signup work. Some delivery features depend on Google Maps and other third-party services configured with trial or paid API access, which may no longer be available or active.

## Features

- Separate customer and courier workflows
- Delivery job creation, status updates, and tracking
- Courier profiles and verification
- Pickup and delivery photo uploads
- Payment and receipt workflows
- Courier location updates and Firebase web push notifications
- Django admin for managing application data

## Built with

- Python 3.12
- Django 5.2
- SQLite for local development; PostgreSQL is supported
- Bootstrap 5
- Stripe, Firebase, and Google Maps integrations

## Project structure

```text
.
├── core/
│   ├── courier/          # Courier views, forms, and API handlers
│   ├── customer/         # Customer views and forms
│   ├── middleware/       # Profile and rate-limit middleware
│   ├── migrations/       # Database schema migrations
│   ├── services/         # Business services and job workflows
│   ├── templates/        # Django HTML templates
│   ├── static/           # CSS, JavaScript, and images
│   ├── utils/            # Payment and receipt utilities
│   ├── models.py         # Application data models
│   ├── forms.py          # Shared forms
│   ├── views.py          # Shared views
│   └── tests.py          # Application tests
├── deliverease/
│   ├── settings.py       # Django and environment configuration
│   ├── urls.py           # Site routes
│   ├── wsgi.py           # WSGI deployment entry point
│   └── asgi.py           # ASGI entry point
├── .env.example          # Local environment variable template
├── manage.py             # Django management commands
├── requirements.txt      # Python dependencies
└── render.yaml           # Render deployment configuration
```

## Run locally

### Requirements

- Python 3.12
- pip

### Setup

Create and activate a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

On Windows, activate it with:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies and create your local environment file:

```bash
python -m pip install -r requirements.txt
cp .env.example .env
```

The app loads settings from `.env`. The example configuration enables local development and SQLite is used when no database connection is configured. Add credentials for any external integrations you plan to use.

Apply migrations, optionally create an admin account, and start the development server:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) to use the app. The Django admin is available at [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/).

## Configuration

See `.env.example` for the available environment variables. These include:

- Django secret key, debug mode, allowed hosts, and security settings
- Database connection settings (`DATABASE_URL` or individual `DB_*` values)
- Stripe API keys
- Google Maps API key
- Firebase client and admin configuration
- Optional request rate limit
