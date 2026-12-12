# Security Summary

## Authentication and Authorization

- React access requires an authenticated Django staff account.
- Student, fee, dashboard, payment-status, and payment-initiation endpoints require staff authorization.
- Django CSRF protection is enabled for browser mutations.
- M-PESA callbacks remain CSRF-exempt because they are provider-to-server webhooks and are authenticated using a secret callback token.

## Secrets

Daraja credentials, Django secret key, callback token, and database password must be loaded from `backend/.env` or a production secret manager. `backend/.env.example` shows the required variable names without real credentials.

Do not commit `.env`, database backups, or credential exports.

## Payment Integrity

- Fee rows are locked while payment availability and balance are checked.
- Existing pending payments block duplicate STK pushes.
- Callback amounts are verified against the initiated payment.
- Callback rows and fee rows are locked during processing.
- Terminal callback statuses are idempotent.
- M-PESA receipt numbers have uniqueness protection.

## Deployment Requirements

- Set `DJANGO_DEBUG=False`.
- Use a strong unique `DJANGO_SECRET_KEY`.
- Use strong database credentials.
- Use HTTPS with secure cookies and HSTS at the reverse proxy.
- Restrict callback network exposure to the callback route.
- Monitor failed callback authentication and repeated duplicate attempts.
- Rotate Daraja and database credentials if they may have been exposed.
- Rotate Daraja consumer key, consumer secret, passkey, Django secret, callback token, and database password before production use.
- The development Daraja values and database password must not be reused in production.
