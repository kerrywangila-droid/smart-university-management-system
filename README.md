# UniFlow Smart University Management System

UniFlow is a React and Django administration system for managing university students, fee records, M-PESA STK payments, and payment confirmations.

## Features

- Staff-only administrator login and logout
- Student registration, listing, editing, and deletion
- Fee records and outstanding-balance tracking
- M-PESA STK push initiation
- Authenticated callback status polling
- Payment success, failure, and receipt confirmation
- Partial-payment support
- Duplicate pending-payment and callback protection
- PostgreSQL database backup and restore scripts

## Technology

- React 19 and Vite 8
- Django 6 and Django REST Framework
- PostgreSQL
- Safaricom Daraja M-PESA API
- Ngrok for local public M-PESA callbacks

## Local Setup

### 1. Configure the backend

Create or copy `backend/.env.example` to `backend/.env`, then set the database and Daraja values.

```powershell
cd backend
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

The administrator account must have `is_staff=True`; the React login rejects non-staff accounts.

### 2. Start the React dashboard

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## M-PESA Callback

Start a public tunnel for the Django server:

```powershell
ngrok http 8000 --host-header=localhost:8000
```

Set `DARAJA_CALLBACK_URL` in `backend/.env` to:

```text
https://<public-ngrok-domain>/students/mpesa/callback/
```

Set a strong random `DARAJA_CALLBACK_TOKEN`. The callback URL includes this token as a query parameter and validates it again before processing a transaction.

Use Daraja sandbox credentials only for sandbox testing.

## Payment Rules

- Only authenticated staff users can initiate or confirm payments.
- A fee cannot be paid if it is already fully paid.
- A phone number must contain 12 digits in `254...` format.
- An amount must be positive and cannot exceed the outstanding balance.
- Only one pending payment is allowed for each fee record.
- Callback amounts must match the initiated payment amount.
- Duplicate M-PESA receipt numbers are rejected.
- Repeated callbacks are idempotent and do not apply a payment twice.

## Testing

```powershell
cd backend
python manage.py test students.tests
python manage.py check

cd ../frontend
npm run lint
npm run build
```

The test suite covers login, protected records, STK initiation, callback success/failure, callback amount mismatch, partial payments, duplicate pending payments, and idempotent callbacks.

## Database Backup

Create a timestamped PostgreSQL backup:

```powershell
cd backend
powershell -ExecutionPolicy Bypass -File .\maintenance\backup_database.ps1
```

Backups are stored in the top-level `backups/` directory.

Restore to the configured database:

```powershell
cd backend
powershell -ExecutionPolicy Bypass -File .\maintenance\restore_database.ps1 -BackupFile ..\backups\<backup-file>.sql
```

Stop application traffic before a restore, verify the target database, and test restores regularly. Store backups outside the application server and restrict them to authorized administrators.

A restore was verified successfully in an isolated `smart_university_restore_test` PostgreSQL database. The restored backup contained:

- 1 student
- 2 fee records
- 8 payment records

### Public callback check

After starting the backend and public callback tunnel, run:

```powershell
cd backend
powershell -ExecutionPolicy Bypass -File .\maintenance\check_public_callback.ps1
```

The check should confirm that the public callback is reachable and that an invalid callback token is rejected with HTTP 403.

## Production Checklist

- Set `DJANGO_DEBUG=False`.
- Replace `DJANGO_SECRET_KEY`, callback token, database password, and Daraja credentials.
- Use HTTPS for both frontend and backend.
- Restrict `ALLOWED_HOSTS`.
- Replace Ngrok with a stable HTTPS callback domain.
- Use production Daraja credentials.
- Schedule PostgreSQL backups and test restoration.
- Rotate all exposed passwords and API credentials.
- Run Django and frontend tests before deployment.

## GitHub Pages Deployment

The React dashboard is deployed through `.github/workflows/deploy-github-pages.yml`.

Before deployment:

1. Create a public HTTPS Django backend.
2. Set the GitHub repository variable `VITE_API_BASE_URL` to that backend URL.
3. Enable GitHub Pages in repository Settings > Pages > Source > GitHub Actions.
4. Push to `main` or run the `Deploy React dashboard to GitHub Pages` workflow manually.
