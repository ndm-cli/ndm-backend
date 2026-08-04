# Contributing to Node Dependency Monitor backend

First of all, thank you for considering contributing to Node Dependency Monitor backend (NDM)!

We welcome bug reports, feature requests, documentation improvements, code contributions, and security-related enhancements.

## Before You Start

Please check the existing Issues and Pull Requests before opening a new one. Someone may already be working on the same idea.

If you're planning a larger change, open an Issue first so we can discuss the implementation.

---

# Reporting Bugs

Please use the [Bug Report](.github/ISSUE_TEMPLATE/bug_report.md) template and include:

- Operating System
- Python version and Django version
- NDM version
- Steps to reproduce
- Expected behavior
- Actual behavior
- Screenshots or logs (if available)

---

# Suggesting Features

[Feature requests](.github/ISSUE_TEMPLATE/feature_request.md) are always welcome.

Please explain:

- The problem you're trying to solve
- Your proposed solution
- Possible alternatives
- Additional context

---

# Development Setup

clone the repository
```bash
git clone git@github.com:ndm-cli/ndm-backend.git
```
Create a virtual environment and activate it (we recommend Python 3.13 or higher)
(Linux and MacOS)
```bash
python3 -m venv venv
source venv/bin/activate
```
(Windows)
```bash
python -m venv venv
venv\Scripts\activate
```
Install the dependencies
```bash
pip install -r requirements.txt
```
Create a .env file in the root directory and add the following variables
```
SECRET_KEY=your-secret-key
DEBUG=True

POSTGRES_DB=your-database-name
POSTGRES_USER=your-username
POSTGRES_PASSWORD=your-password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

ALLOWED_HOSTS=localhost

CORS_ALLOWED_ORIGINS=http://localhost:3000
CSRF_TRUSTED_ORIGINS=http://localhost:3000
```
Then run the following command to apply the migrations
```bash
python manage.py migrate
```
Finally, run the server
```bash
python manage.py runserver
```

---

# Coding Guidelines

Please follow these guidelines:

- Keep code readable and well documented.
- Prefer small and focused Pull Requests.
- Write meaningful commit messages.
- Follow the existing project structure.
- Avoid unnecessary dependencies.

---

# Pull Request Process

1. Fork the repository.
2. Create a feature branch.

```bash
git checkout -b feature/my-feature
```

3. Commit your changes.

```bash
git commit -m "Add amazing feature"
```

4. Push your branch.

```bash
git push origin feature/my-feature
```

5. Open a Pull Request using the [provided template](.github/PULL_REQUEST_TEMPLATE.md).

---

# Code Style

- Use descriptive variable names.
- Keep functions focused.
- Remove unused code.
- Keep comments up to date.

---

# Questions

If you have any questions, feel free to open a Discussion or Issue.

Thank you for helping improve Node Dependency Monitor!