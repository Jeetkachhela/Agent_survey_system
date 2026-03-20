# 📋 Agent Visit Survey System

A production-ready web application for field agents to fill visit surveys, capture client data, track visits with time/location, and submit reports to a management dashboard.

---

## 🚀 Features

### Agent Side
- **Login** — Email + password authentication
- **New Survey** — Auto-capture date/time + GPS location (reverse-geocoded)
- **Survey Form** — Customer details, visit purpose, dynamic questions, multi-image upload
- **Past Submissions** — Paginated list of submitted surveys

### Admin Panel
- **Dashboard** — KPIs: total visits, daily visits, active agents, conversion rate
- **Charts** — Daily visits line chart (Chart.js) + agent performance bars
- **Manage Agents** — Create, edit, activate/deactivate field agents
- **Survey Questions** — Create/edit dynamic questions (text, textarea, dropdown, radio, checkbox)
- **Submissions** — Filter by date/agent/status, paginated, with CSV & Excel export
- **Submission Detail** — Full view with status workflow + Google Maps GPS link

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Jinja2 Templates, Vanilla CSS, Chart.js |
| Backend | Flask (Python) |
| Database | SQLite (via SQLAlchemy ORM) |
| Auth | Flask-Login (session-based) |
| WSGI Server | Waitress (production) |
| Export | openpyxl (Excel), csv (CSV) |

---

## ⚡ Quick Start

### 1. Clone & Install

```bash
git clone <your-repo-url>
cd agent-survey-system

# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env — set SECRET_KEY, DATABASE_URL, etc.
```

> **Important:** Generate a secure secret key:
> ```bash
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

### 3. Seed Database

```bash
python seed.py
```

Default credentials created:
| Role | Email | Password |
|------|-------|----------|
| Admin | `admin@survey.com` | `admin123` |
| Agent | `rahul@survey.com` | `agent123` |
| Agent | `priya@survey.com` | `agent123` |

### 4. Run

**Development:**
```bash
python app.py
```

**Production:**
```bash
python wsgi.py
# or
waitress-serve --host=0.0.0.0 --port=5000 wsgi:app
```

Open **http://localhost:5000** in your browser.

---

## 📁 Project Structure

```
├── app.py                  # Flask app factory (security headers, logging, error handlers)
├── config.py               # Environment-based configuration (dev/prod)
├── models.py               # SQLAlchemy models (Users, Surveys, Questions, Responses, Images)
├── wsgi.py                 # Production WSGI entry-point (Waitress)
├── seed.py                 # Database seeder with sample data
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .gitignore
├── routes/
│   ├── auth.py             # Login / Logout
│   ├── agent.py            # Agent dashboard, survey form, view surveys
│   └── admin.py            # Admin dashboard, agents CRUD, questions, submissions, export
├── templates/
│   ├── base.html           # Base template
│   ├── login.html          # Login page
│   ├── errors/             # 403, 404, 413, 500 custom error pages
│   ├── agent/              # Agent templates
│   └── admin/              # Admin templates
└── static/
    ├── css/style.css       # Dark glassmorphism theme (960 lines)
    └── js/app.js           # GPS, Chart.js, modals, file preview
```

---

## 🔒 Security Features

- **Environment-based secrets** — `SECRET_KEY` loaded from `.env`, never hardcoded
- **Security headers** — `X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`, `HSTS`, `Referrer-Policy`
- **HttpOnly session cookies** — Cookies cannot be accessed via JavaScript
- **SameSite cookie policy** — Protects against CSRF
- **Role-based access** — Agent vs Admin route decorators
- **File upload validation** — Allowed extensions only, 16 MB max
- **Password hashing** — Werkzeug `pbkdf2:sha256`
- **Custom error pages** — No stack traces leaked in production
- **Rotating log files** — 5 MB rotation, 5 backups

---

## 📊 API / Export

- **CSV Export:** `GET /admin/export?format=csv`
- **Excel Export:** `GET /admin/export?format=excel`

Both support optional query filters: `agent_id`, `date_from`, `date_to`

---

## 📜 License

MIT
