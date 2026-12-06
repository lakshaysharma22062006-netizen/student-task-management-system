# Agile & Scrum Implementation

**Team roles (example):** Product Owner – Faculty guide; Scrum Master – Team lead; Developer – Student.
**Sprint length:** 1 week. **Events:** Sprint Planning, Daily Stand-up (15 min), Sprint Review, Sprint Retrospective.

## Product Backlog
| ID | Item | Priority | Sprint |
|---|---|---|---|
| PB1 | Student registration | High | 1 |
| PB2 | Student login / logout | High | 1 |
| PB3 | Project setup, Git repo | High | 1 |
| PB4 | Add task | High | 2 |
| PB5 | Edit & delete task | High | 2 |
| PB6 | Mark task completed | High | 2 |
| PB7 | Deadline, priority, category | High | 2 |
| PB8 | Dashboard with statistics | High | 3 |
| PB9 | Search & filter | Medium | 3 |
| PB10 | Upcoming deadlines | Medium | 3 |
| PB11 | Student profile | Medium | 3 |
| PB12 | Unit tests | High | 4 |
| PB13 | Docker + GitHub Actions CI | High | 4 |
| PB14 | Deployment | Medium | 4 |

## User Stories
1. As a student, I want to register so that I have my own account.
2. As a student, I want to log in securely so that my tasks stay private.
3. As a student, I want to add a task with deadline, priority and category so that I can plan my work.
4. As a student, I want to edit or delete a task so that I can correct mistakes.
5. As a student, I want to mark a task completed so that I can track progress.
6. As a student, I want to search and filter tasks so that I can find them quickly.
7. As a student, I want to see upcoming deadlines so that I don't miss them.
8. As a student, I want to see task statistics so that I know my progress.
9. As a student, I want a profile page so that I can update my details.

## Sprint Backlog
**Sprint 1 – Requirements, setup, login:** gather requirements; create repo & folder structure; SQLite users table; registration; login/logout with password hashing; basic UI. 
**Sprint 2 – Tasks & database:** tasks table; add/edit/delete; complete/undo; validation; ownership checks.
**Sprint 3 – Dashboard, filtering, statistics:** stats cards; search/filter; upcoming deadlines; priority colours; profile; responsive CSS.
**Sprint 4 – Testing, Docker, deployment:** 16 unit tests; Dockerfile & compose; GitHub Actions; deploy; documentation.

## Scrum Workflow
Product Backlog → Sprint Planning → Sprint Backlog → Daily Stand-ups (what I did / will do / blockers) → working increment → Sprint Review → Retrospective → next sprint.

## Sprint Review & Retrospective Examples
**Sprint 1 Review:** Registration and login demonstrated; accepted by Product Owner.
**Sprint 1 Retrospective:** *Went well:* clear folder structure. *Improve:* validate emails earlier. *Action:* add validation checklist.
**Sprint 2 Review:** Full task CRUD demonstrated; feedback – add confirmation before delete.
**Sprint 2 Retrospective:** *Went well:* helper functions in database.py. *Improve:* test as we code. *Action:* write a test for every feature.
**Sprint 3 Review:** Dashboard, filters and statistics shown; feedback – highlight overdue tasks (done).
**Sprint 3 Retrospective:** *Went well:* reusable form template. *Improve:* mobile layout testing. *Action:* test on phone width.
**Sprint 4 Review:** CI pipeline green, Docker container running, app deployed.
**Sprint 4 Retrospective:** *Went well:* automation saved time. *Improve:* more tests in future. *Action:* add test coverage report later.
