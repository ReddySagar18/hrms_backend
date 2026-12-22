# HRMS Backend

FastAPI + SQLAlchemy + PostgreSQL backend for the Human Resource Management System.

## Features implemented
- Employee records with department, designation, employment type and team references
- HR-created employee accounts with one-time activation token (24-hour expiry) sent through SMTP/Brevo-compatible SMTP settings
- Password hashing and JWT bearer authentication
- HR / Employee role dependencies
- Project CRUD, employee assignment and employee project lookup
- Asset inventory, assignment, return, replacement and retirement rules
- Department, team, designation and employment type APIs
- Pydantic request/response validation and Alembic migration history
- Interactive API docs at `/docs`

## Stack
Python, FastAPI, Pydantic Settings, SQLAlchemy 2, PostgreSQL, Alembic, python-jose, Passlib/bcrypt, SMTP email.

## Local setup
1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Create a PostgreSQL database and configure environment variables in a local `.env` file (never commit credentials):

```env
DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/hrms
SECRET_KEY=replace-with-a-long-random-secret
SMTP_HOST=smtp-relay.brevo.com
SMTP_PORT=587
SMTP_USERNAME=your-smtp-login
SMTP_PASSWORD=your-smtp-key
EMAIL_FROM=verified-sender@example.com
FRONTEND_BASE_URL=http://localhost:5173
```

4. Apply migrations: `alembic upgrade head`
5. Start the API: `uvicorn app.main:app --reload`
6. Open `http://127.0.0.1:8000/docs`

## Important notes
- Employee activation email needs valid SMTP credentials and a verified sender. The employee record is saved before email delivery; if email fails, HR should check SMTP configuration and the employee's pending activation status.
- Configure `SECRET_KEY` securely for every environment.
- The current app also calls SQLAlchemy `create_all` during startup. Alembic should be the source of truth for schema changes; review this startup behavior before production deployment.
- Password reset by email is not implemented; the frontend now directs users to HR rather than pretending a reset succeeded.
- CORS currently permits local Vite development origins. Update allowed origins before deployment.
- No CI workflow or automated test suite is currently present in this repository; verify workflows manually and add automated tests before production use.

## Core workflow
HR login → create employee → activation email → employee sets password → employee login → HR manages departments, teams, projects and assets → employee views their profile and assigned projects/assets.

## Security / deployment checklist
- Use HTTPS and production frontend/backend URLs
- Store secrets only in deployment environment variables
- Restrict CORS to the deployed frontend origin
- Confirm HR-only write operations and role-based read access
- Run migrations against a backup and validate schema state
- Add tests for login, inactive accounts, role restrictions, activation expiry, project assignment and asset lifecycle
- Avoid exposing SMTP diagnostics or database errors to clients
