# EventMaster

Event management system for BrightEvents, WM278 Assignment 3.

Python/Flask, SQLite, Bootstrap, Chart.js

Student ID: 5677825

---

## What it does

- organisers can create conferences with ticket tiers, agenda sessions and speakers
- coordinators handle registration and check-in on the day
- admins manage users and permissions
- dashboard with summary cards and a trend chart
- reports page with three charts
- attendee registration with a capacity check and mock payment

## Setup

Needs Python 3.10 or newer

```
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run.py
```

Go to http://127.0.0.1:5000

Delete the `instance/` folder to reseed the database from scratch

**Demo logins** (password WM278! for all three)

| Role | Email |
|------|-------|
| Organiser | organiser@brightevents.test |
| Coordinator | coordinator@brightevents.test |
| Administrator | admin@brightevents.test |

## Docker

```
docker compose up --build
```

Runs on port 5000. Database lives in a named volume so it survives restarts

## Tests

```
pytest
pytest --cov=app
ruff check .
```

## Secret key

Only needed if you deploy it somewhere. Copy `.env.example` to `.env` and set a real value

## Project layout

```
app/
  __init__.py       application factory
  db.py             sqlite helpers and schema.sql
  auth/             login/logout and decorators
  events/           conference routes and pricing.py
  registrations/    booking service and check-in
  reports/          chart data endpoints
  observers.py      email/audit/capacity observers
  payment.py        mock payment gateway
  references.py     booking ref generator
  templates/
  static/
tests/
Dockerfile
docker-compose.yml
```

Patterns and testing are covered in the report
