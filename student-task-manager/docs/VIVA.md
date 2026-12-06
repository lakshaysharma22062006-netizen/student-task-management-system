# Viva Questions and Answers

1. **What is this project?** A web app where students register, log in and manage academic tasks with deadlines, priorities and categories.
2. **Why Flask?** It is a lightweight Python framework, easy to learn, with little setup compared to Django.
3. **Why SQLite?** It is a file-based database that needs no server, ideal for small projects. (Limitation: not suited for many concurrent users.)
4. **What is CRUD?** Create, Read, Update, Delete – the four basic database operations. Tasks use all four.
5. **How are passwords stored?** Never as plain text. `generate_password_hash` stores a salted hash; `check_password_hash` verifies at login.
6. **How does login/session work?** After valid login, the user id is stored in Flask's signed session cookie. `login_required` checks it on protected pages. Logout clears the session.
7. **How do you ensure students see only their own tasks?** Every SQL query includes `user_id = ?` from the session, so another user's task id returns 404.
8. **How is SQL injection prevented?** By parameterized queries (`?` placeholders) instead of string concatenation.
9. **What is CSRF and how is it handled?** An attack that tricks a logged-in user's browser into sending unwanted requests. Each form has a secret token compared with the one in the session.
10. **What is Agile?** An iterative approach delivering software in small increments with continuous feedback.
11. **What is Scrum? Name its roles and events.** An Agile framework. Roles: Product Owner, Scrum Master, Development Team. Events: Sprint, Planning, Daily Scrum, Review, Retrospective.
12. **Product Backlog vs Sprint Backlog?** Product Backlog = all desired features; Sprint Backlog = items chosen for the current sprint.
13. **What is DevOps?** Practices combining development and operations to build, test and release software faster and more reliably.
14. **What is Git and why GitHub?** Git is a version-control system tracking changes; GitHub hosts repositories online for backup, collaboration and CI.
15. **What is Docker?** A tool that packages the app and its dependencies in a container so it runs identically everywhere. The Dockerfile describes how to build the image.
16. **Dockerfile vs docker-compose?** Dockerfile builds one image; docker-compose runs and configures containers (ports, env variables, volumes) with one command.
17. **What is CI/CD?** Continuous Integration automatically builds and tests code on every push; Continuous Delivery/Deployment automatically releases it.
18. **What does your GitHub Actions workflow do?** On every push/pull request it installs dependencies, runs unit tests, starts the app and checks it responds, then builds the Docker image.
19. **What is unit testing / unittest?** Testing small pieces of code automatically. Python's built-in `unittest` module; our tests cover registration, login and task CRUD.
20. **Why use environment variables?** To keep secrets (SECRET_KEY) and settings out of source code.
21. **What is a template engine?** Jinja2 inserts Python data into HTML templates (`{{ }}`, `{% %}`).
22. **How are the pending/completed views and search built?** The dashboard builds a SQL query with optional `WHERE` conditions for search text, category, priority and status.
23. **Future improvements?** Email reminders, PostgreSQL, REST API, password reset, calendar view.
