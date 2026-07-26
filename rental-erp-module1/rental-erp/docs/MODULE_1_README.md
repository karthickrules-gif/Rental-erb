# Module 1 — Project Foundation & Authentication

Rental Intelligence & Contract Management System (ERP) for a material
handling equipment rental company. This is module 1 of the build.

## What's in this module

```
rental-erp/
├── backend/
│   ├── app/
│   │   ├── __init__.py            # Flask app factory, blueprint registration
│   │   ├── auth/
│   │   │   ├── routes.py          # /api/auth/login, /refresh, /logout, /me
│   │   │   └── decorators.py      # @login_required, @role_required(...)
│   │   ├── utils/
│   │   │   ├── db.py              # request-scoped MySQL connection
│   │   │   └── jwt_utils.py       # access/refresh token issuing + verification
│   │   ├── templates/
│   │   │   └── login.html
│   │   └── static/
│   │       ├── css/login.css
│   │       └── js/login.js
│   ├── config/settings.py         # env-driven config (DB, JWT, CORS, lockout policy)
│   ├── requirements.txt
│   ├── .env.example
│   ├── seed_data.py                # hashes demo passwords with bcrypt
│   └── run.py                      # dev server entry point
├── database/
│   └── 01_schema_auth.sql          # roles, permissions, users, branches, refresh_tokens, audit_log
└── docs/
    └── MODULE_1_README.md
```

## What it does

- **Roles**: Admin, Sales, Service, Accounts, Management (seeded in `roles` table)
- **JWT auth**: short-lived access tokens (30 min default) + rotating refresh
  tokens (7 days default), refresh tokens are stored hashed (SHA-256) so
  logout/revocation doesn't require storing the raw token
- **Account protection**: failed-login counter with automatic lockout after
  5 attempts for 15 minutes (configurable in `config/settings.py`)
- **Audit log**: every login/logout is recorded in `audit_log`, and the table
  is generic so every future module reuses it
- **Role-based access control**: `@role_required("ADMIN", "SALES")` decorator
  ready to protect every route in Modules 2+
- **Login UI**: premium dark industrial theme (graphite base, hazard-amber
  accent, steel-blue secondary) with an animated fleet-status gauge panel,
  password show/hide, inline validation, and a loading state on submit

## Setup & testing instructions

### 1. Install dependencies
```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Create the database
```bash
mysql -u root -p < ../database/01_schema_auth.sql
```

### 3. Configure environment
```bash
cp .env.example .env
# edit .env: set DB_USER, DB_PASSWORD, JWT_SECRET_KEY, SECRET_KEY
```

### 4. Seed demo passwords
```bash
python seed_data.py
# Prints: "Demo login password for all seeded users: Passw0rd!"
```

### 5. Run the server
```bash
python run.py
# Visit http://localhost:5000  →  login page
```

### 6. Test accounts (password for all: `Passw0rd!`)

| Employee code | Email                             | Role       |
|---------------|------------------------------------|------------|
| EMP001        | arvind.admin@rentalerp.com         | Admin      |
| EMP002        | priya.sales@rentalerp.com          | Sales      |
| EMP003        | suresh.service@rentalerp.com       | Service    |
| EMP004        | kavitha.accounts@rentalerp.com     | Accounts   |
| EMP005        | vikram.mgmt@rentalerp.com          | Management |

### 7. API smoke tests (curl)
```bash
# Login
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"arvind.admin@rentalerp.com","password":"Passw0rd!"}'

# Use the returned access_token:
curl http://localhost:5000/api/auth/me \
  -H "Authorization: Bearer <access_token>"

# Refresh
curl -X POST http://localhost:5000/api/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh_token>"}'

# Logout
curl -X POST http://localhost:5000/api/auth/logout \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{"refresh_token":"<refresh_token>"}'
```

Expected: wrong password 5x locks the account for 15 minutes (HTTP 423);
`/api/auth/me` returns 401 without a token and the user profile with one.

### 8. Try the lockout & role-guard
- Enter the wrong password 5 times for `EMP002` → 6th attempt returns
  `423 Locked` even with the correct password, until the lockout expires.
- `@role_required("ADMIN")` on a placeholder route (used in Module 2's user
  management screen) will reject Sales/Service/Accounts/Management tokens
  with `403`.

## Next module

**Module 2 — Dashboard & Analytics**: the collapsible sidebar shell, top
navbar with notification bell + profile menu, dark/light mode toggle, and
all the dashboard cards/charts (fleet utilization, contract status,
revenue trend, region/branch/customer/equipment breakdowns) wired to
Chart.js, plus the underlying `dashboard` API endpoints and SQL views.

Reply "next module" (or "continue") when you're ready, and I'll build
Module 2 in the same format: folder structure → HTML → CSS → JS → Flask
backend → SQL → API → dummy data → testing instructions.
