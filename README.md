# hrms_nisa_local

A web-based HR management system for a group of 8 off-licence shops under one owner (about 200 users).

> **Status:** built and tested. This is a portfolio project, so it runs locally and on a local Kubernetes cluster; it is not deployed as a live site.

## Features

- **Stores and employees**: 8 stores with their own opening hours; employees can work across shops, and cover at another shop needs approval from **both** the home and destination managers
- **Visa and right to work (UK)**: visa records, right-to-work checks, expiry alerts, and weekly-hour limits for Student visa holders
- **Rota**: store managers build their own shop's rota; employees see only their own shifts; the owner sees all 8 shops; shift swaps need manager approval
- **Attendance**: clock-in/out with location, device and IP checks; out-of-location clock-ins are flagged for manager review; manual edits are audited
- **Fingerprint clocking and breaks**: a fingerprint device at each shop for clock-in/out and breaks (30 minutes over 6 hours, 60 over 12; time beyond the allowance is unpaid), with break reports for managers; see `docs/fingerprint-devices.md`
- **Payroll and payslips**: weekly pay worked out from the attendance records (app and fingerprint) and the hourly rate, checked and approved by Owner/HR, a PDF payslip from an editable template, a bank payment CSV, and a Thursday email to each employee; tax figures come from your accountant; see `docs/payroll.md`
- **Leave**: apply and approve, linked to the rota
- **Website**: React site for every role: home, leave (request and approve), payslips, rota, attendance review, staff and pay details, right-to-work checks, term letters, shift swaps, payroll, and a Branding page for the company name and logo; light and dark themes; works on phones
- **Email notifications**: rota changes, swaps, cover requests, visa expiry and flagged attendance

## Roles

| Role | Access |
|---|---|
| Owner | All 8 stores |
| HR/Admin | All stores, including visa records |
| Store Manager | Own store (plus approved cover staff) |
| Employee | Own shifts, attendance, leave and payslips only |

## Tech stack

Django + Django REST Framework, FastAPI, Kafka, PostgreSQL, Redis, Docker, Kubernetes. The frontend is a responsive website (no native app).

## Structure

```
backend/            Django + DRF apps (accounts, stores, employees, visa, rota, attendance, leave, payroll,
                    notifications, core) and attendance_api/, the FastAPI clock-in/out service
frontend/           React website (Vite)
k8s/                Kubernetes manifests (see docs/deployment.md)
k8s-test/           The same plus throw-away PostgreSQL, Kafka and mail catcher, for a local cluster
docker-compose.yml  Local development stack
.github/workflows/  CI: tests and image builds on every pull request
```

## Build order (all done)

1. Docker Compose (PostgreSQL, Redis, Kafka)
2. Accounts and roles
3. Stores and employees
4. Visa / right to work
5. Rota builder
6. Attendance with location checks
7. Email consumer
8. Frontend, Kubernetes manifests and CI

## Running the tests

```
cd backend && DJANGO_DEBUG=true DB_ENGINE=sqlite NOTIFICATIONS_BUS=memory \
  DJANGO_SECRET_KEY=any-long-test-key PAYROLL_ENCRYPTION_KEY=<a Fernet key> python manage.py test
cd frontend && npm ci && npm test
```

The same checks run on GitHub for every pull request (`.github/workflows/ci.yml`). To run the whole system on a
local Kubernetes cluster, see `docs/deployment.md`.

## Privacy and security

This system handles immigration status and location data, which is sensitive personal data under UK GDPR.

- Never commit real employee data, passport or visa numbers, or secrets
- Keep `.env` files out of git; use `.env.example` for placeholders
- Location is captured only at clock-in and clock-out, never continuously
