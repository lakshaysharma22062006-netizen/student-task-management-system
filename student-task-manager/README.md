# Student Task Management System

A simple web app where students register, log in and manage academic tasks
(Assignment, Project, Exam, Practical, Personal) with deadlines and priorities.

**Stack:** HTML/CSS/JS · Python Flask · SQLite · Docker · GitHub Actions · unittest

## Features (v2 – StudyFlow upgrade)
| Module | What you get |
|---|---|
| **Dashboard** | Total / completed / pending / overdue cards, completion ring, weekly productivity chart, monthly performance chart, upcoming deadlines, recent activity, recently added tasks, daily summary, daily motivational quote |
| **Tasks** | Create / edit / delete, description, priority, category, **start date**, deadline, status (To Do / In Progress / Completed), search, filters (category, priority, status, due date), sort by deadline / priority / newest / title |
| **Kanban board** | To Do, In Progress, Completed columns – drag & drop or use the arrow buttons |
| **Academic calendar** | Month and week views, colour-coded by category (assignments, exams, projects…), study sessions, click a date to see its tasks or add one |
| **Study planner** | Subjects (with colours), daily study sessions with duration, mark sessions done, daily goal and session progress |
| **Notifications** | Overdue alerts, deadlines due within 2 days, task/study completion messages, unread counter in the top bar and sidebar |
| **Analytics** | Weekly completion, monthly productivity, category and priority distribution, study minutes, overall productivity % and on-time % |
| **Profile & Settings** | Edit name / course / college, change password, light/dark theme (saved to your account), daily study goal, show/hide quotes |
| **Extras** | Quick Add button (top bar), activity history, empty-state illustrations, confirmation before deleting, responsive layout |

Kept from v1: registration, login/logout, hashed passwords, sessions, CSRF protection, per-student data privacy.
All numbers and charts come from the SQLite database – there is no demo data.

## Upgrading an existing database
Nothing to do. On start-up `init_db()` **migrates** your existing `tasks.db`: it keeps all users and tasks and only
adds the new tables (`activities`, `notifications`, `subjects`, `study_sessions`) and new columns
(`tasks.start_date`, `tasks.completed_date`, `users.theme/course/college/daily_goal/show_quotes`).
Old "Pending" tasks appear as **To Do**; old completed tasks get a completion date so they show up in the charts.

## Project Structure
```
student-task-manager/
├── app.py              # Flask routes, validation, security
├── database.py         # SQLite schema + migration + all queries
├── icons.py            # inline SVG icons
├── requirements.txt  Dockerfile  docker-compose.yml  .gitignore
├── templates/          # base, dashboard, tasks, kanban, calendar, planner,
│                       # notifications, analytics, profile, settings, auth pages…
├── static/css/style.css          # design system (light + dark)
├── static/js/script.js          # theme, menu, modal, kanban, calendar
├── static/js/charts.js          # Chart.js charts (data from /api/analytics)
├── tests/test_app.py   # 30 unit tests (incl. old-database migration)
├── .github/workflows/ci.yml
└── docs/               # REPORT.md, SCRUM.md, VIVA.md
```

## Run Locally
```bash
python -m venv venv
venv\Scripts\activate          # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```
Open http://localhost:5000.

> **Internet note:** Chart.js and the Inter font load from a CDN, so charts and the font need an internet connection. Everything else works offline. The SQLite database (`tasks.db`) and tables are created automatically on first run.

## Run Tests
```bash
python -m unittest discover -s tests -v
```

## Run with Docker
```bash
docker build -t student-task-manager .
docker run -p 5000:5000 -e SECRET_KEY=mysecret -v taskdata:/data student-task-manager
# or
docker compose up --build
```

## Environment Variables
| Name | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | Signs session cookies. **Set a long random value in production.** | dev value |
| `DATABASE_PATH` | SQLite file location | `tasks.db` |
| `PORT` | Port to listen on | 5000 |

Generate a key: `python -c "import secrets; print(secrets.token_hex(32))"`

## Git & GitHub Setup
1. Create an empty repository on github.com (no README).
2. In the project folder:
```bash
git init
git add .
git commit -m "Initial commit: Student Task Manager"
git branch -M main
git remote add origin https://github.com/<your-username>/student-task-manager.git
git push -u origin main
```
After pushing, open the **Actions** tab to see the CI pipeline run.

### Basic Workflow
```bash
git checkout -b feature/search      # 1. new branch per feature
# ...edit code...
git add . && git commit -m "Add search"   # 2. commit
git push -u origin feature/search   # 3. push, then open a Pull Request on GitHub
# CI runs tests automatically -> review -> merge into main
git checkout main && git pull       # 4. update local main
```
Other useful commands: `git status`, `git log --oneline`, `git diff`.

## Deployment (Render.com – free, uses Docker)
1. Push the project to GitHub.
2. On render.com → **New → Web Service** → connect your repository.
3. Runtime: **Docker** (Render finds the `Dockerfile`).
4. Add environment variables: `SECRET_KEY` = random string.
5. Click **Create Web Service**. Render gives a public URL (it sets `PORT`, which the Dockerfile uses).

Note: on a free plan the disk is temporary, so SQLite data resets on redeploy. For permanent data,
add a Render persistent disk mounted at `/data`  (keep `DATABASE_PATH=/data/tasks.db`) or move to PostgreSQL.
The same Docker image also works on Railway, Fly.io, or any VPS with `docker compose up -d`.

## Documentation
- [Project report](docs/REPORT.md)
- [Agile & Scrum](docs/SCRUM.md)
- [Viva questions](docs/VIVA.md)
