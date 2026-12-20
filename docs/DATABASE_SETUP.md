# NEXUS — PostgreSQL Setup, Backup & Restore

Production (`DJANGO_ENV=prod`) **strictly requires** PostgreSQL (`DB_ENGINE=postgresql`).

## Create Database & User (psql)
```sql
CREATE DATABASE nexus_db;
CREATE USER nexus_user WITH PASSWORD 'replace-with-strong-password';
ALTER ROLE nexus_user SET client_encoding TO 'utf8';
ALTER ROLE nexus_user SET timezone TO 'Asia/Kolkata';
GRANT ALL PRIVILEGES ON DATABASE nexus_db TO nexus_user;
```

## Configure `.env`
```env
DB_ENGINE=postgresql
POSTGRES_DB=nexus_db
POSTGRES_USER=nexus_user
POSTGRES_PASSWORD=replace-with-strong-password
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
POSTGRES_SSLMODE=prefer
POSTGRES_CONN_MAX_AGE=60
```

## Migrations & Verification
```powershell
cd backend
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check --deploy
```

## Backup & Restore
```powershell
.\scripts\backup_postgres.ps1
.\scripts\restore_postgres.ps1 -BackupFile backups\nexus-nexus_db-YYYYMMDD-HHMMSS.dump
```
