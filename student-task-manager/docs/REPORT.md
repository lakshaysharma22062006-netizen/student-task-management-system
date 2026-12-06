# Student Task Management System – Project Report
BCA 7th Semester · Advanced Software Engineering

## 1. Introduction
The Student Task Management System is a web application that helps students organise assignments, projects, exams and practicals. It was developed using Agile/Scrum and DevOps practices (Git, Docker, GitHub Actions, automated testing).

## 2. Problem Statement
Students handle many deadlines at once. Notebooks, chats and memory are unreliable, so tasks are forgotten and priorities are unclear. A simple, dedicated tool is needed.

## 3. Objectives
- Provide secure registration and login.
- Let students add, edit, delete and complete tasks with deadline, priority and category.
- Show statistics and upcoming deadlines on a dashboard.
- Apply Agile/Scrum for development and DevOps for build, test and deployment.

## 4. Existing System
Manual methods (paper, notes apps, WhatsApp reminders) or complex tools (Trello, Jira) that are not designed for students. They lack deadline-focused statistics, priority and category in one simple place.

## 5. Proposed System
A lightweight web app with per-student accounts, task CRUD, priority/category/deadline, search & filter, statistics, upcoming-deadline list and profile, deployable using Docker.

## 6. Hardware Requirements
Processor: Dual-core 1.5 GHz or higher · RAM: 2 GB minimum (4 GB recommended) · Storage: 500 MB free · Internet connection for GitHub/deployment.

## 7. Software Requirements
Windows/Linux/macOS · Python 3.10+ · Flask · SQLite · Modern browser · Git · Docker · VS Code · GitHub account.

## 8. System Architecture
```
 Browser (HTML/CSS/JS)  <--HTTP-->  Flask app (app.py: routes, validation, sessions)
                                         |
                                  database.py (CRUD functions)
                                         |
                                     SQLite (users, tasks)
```
Three layers: Presentation (templates/static), Application (Flask), Data (SQLite). All runs inside one Docker container.

## 9. Database Design
**users**: id (PK), name, email (UNIQUE), password_hash, created_date
**tasks**: id (PK), user_id (FK → users.id), title, description, category, priority, deadline, status, created_date

Relationship: one user has many tasks (1 : N).

## 10. Data Flow Diagrams
**Level 0:**
```
Student --(credentials, task data)--> [Student Task Management System] --(dashboard, task lists, stats)--> Student
                                                  |  ^
                                                  v  |
                                             (D1 SQLite Database)
```
**Level 1:** 1.0 Authentication (D1 Users) → 2.0 Manage Tasks (D2 Tasks) → 3.0 Dashboard & Statistics (reads D2) → 4.0 Profile (D1).

## 11. Use Case Diagram
```
                 +-----------------------------------+
                 |  Student Task Management System   |
                 |  ( Register )    ( Login )        |
 (Student) ----> |  ( Add Task )    ( Edit Task )    |
                 |  ( Delete Task ) ( Complete Task )|
                 |  ( Search/Filter ) ( View Stats ) |
                 |  ( View Upcoming ) ( Profile )    |
                 |  ( Logout )                       |
                 +-----------------------------------+
```
Actor: Student. Add/Edit/Delete/Complete/Search/Stats/Profile/Logout «include» Login.

## 12. Agile Methodology
Agile builds software in short iterations with continuous feedback. Principles used: working software each sprint, adapting to change, close collaboration, regular reflection.

## 13. Scrum Implementation
Four one-week sprints (setup+login; tasks+database; dashboard+filter+stats; testing+Docker+deployment) with Product Backlog, Sprint Backlog, daily stand-ups, review and retrospective. Details in `docs/SCRUM.md`.

## 14. DevOps Implementation
- **Git/GitHub:** branches, commits, pull requests, `.gitignore`.
- **Docker:** `Dockerfile` (python:3.12-slim + gunicorn) and `docker-compose.yml` with a volume for the database.
- **CI (GitHub Actions):** on every push/PR – install dependencies, run unit tests, smoke-test the running app, build the Docker image.
- **Deployment:** Render (Docker) with environment variables `SECRET_KEY` and `DATABASE_PATH`.

## 15. Testing
Python `unittest`, 16 tests: registration (success, duplicate, validation, password hashing), login/logout, access control, task add/edit/delete/complete, search/filter, upcoming deadlines, per-user data isolation, profile. Run: `python -m unittest discover -s tests -v`. Result: all pass.

## 16. Advantages
Simple and easy to use · secure (hashed passwords, sessions, CSRF, parameterized SQL) · no database server needed · portable via Docker · automated testing · mobile friendly.

## 17. Limitations
SQLite is unsuitable for heavy concurrent use · no email reminders · no password reset · no file attachments · single-language, no notifications.

## 18. Future Scope
Email/SMS reminders · calendar view · PostgreSQL · REST API and mobile app · password reset by email · shared tasks / group projects.

## 19. Conclusion
The project delivers a working task manager and demonstrates Agile/Scrum planning together with DevOps tools (Git, Docker, CI). It is simple, secure and easy to extend.
