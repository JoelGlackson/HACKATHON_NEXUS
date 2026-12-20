# NEXUS — SMTP Email Configuration

When `EMAIL_HOST` is blank, Django prints emails to the console (`console_dev` mode).

## Environment Variables
```env
EMAIL_HOST=smtp.your-provider.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-smtp-user
EMAIL_HOST_PASSWORD=your-smtp-app-password
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_TIMEOUT=10
DEFAULT_FROM_EMAIL=noreply@your-domain.in
```

- All authentication and operational emails render both **responsive HTML** (`backend/templates/emails/*.html`) and **plain-text** (`*.txt`) variants.
- Failures are logged safely without printing passwords or tokens.
- Duplicate alerts are suppressed via Django cache deduplication (`dedupe_key`).
- Never commit `.env` or SMTP app passwords.
