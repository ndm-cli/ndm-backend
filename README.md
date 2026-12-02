![Heading](assets/titel.png)

![Python](https://img.shields.io/badge/python-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54)
![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=green)
![DjangoREST](https://img.shields.io/badge/django%20rest-ff1709?style=for-the-badge&logo=django&logoColor=white)
![Postgres](https://img.shields.io/badge/postgres-%23316192.svg?style=for-the-badge&logo=postgresql&logoColor=white)
![PyPi](https://img.shields.io/badge/pypi-%23ececec.svg?style=for-the-badge&logo=pypi&logoColor=1f73b7)
![Gunicorn](https://img.shields.io/badge/gunicorn-%298729.svg?style=for-the-badge&logo=gunicorn&logoColor=white)
![UV](https://img.shields.io/badge/-UV-%23000000?style=for-the-badge&logo=uv)

[![NDM](https://custom-icon-badges.demolab.com/badge/Node_Dependency_Monitor-NDM?style=for-the-badge&logo=ndm&label=NDM&labelColor=white&color=gray)](https://api.ndm-cli.dev)

[![CodeQL](https://github.com/ndm-cli/ndm-backend/actions/workflows/github-code-scanning/codeql/badge.svg)](https://github.com/ndm-cli/ndm-backend/actions/workflows/github-code-scanning/codeql)
[![Django CI](https://github.com/ndm-cli/ndm-backend/actions/workflows/django-ci.yml/badge.svg)](https://github.com/ndm-cli/ndm-backend/actions/workflows/django-ci.yml)
[![JavaScript Unit Tests](https://github.com/ndm-cli/ndm-backend/actions/workflows/js-tests.yml/badge.svg)](https://github.com/ndm-cli/ndm-backend/actions/workflows/js-tests.yml)
[![Ruff](https://github.com/ndm-cli/ndm-backend/actions/workflows/ruff.yml/badge.svg)](https://github.com/ndm-cli/ndm-backend/actions/workflows/ruff.yml)

**Status**:  
Stable (v1)  
he API is considered stable.  
Breaking changes will only be introduced in major releases.

The CLI communicates with this backend via a REST API to analyze packages in isolated sandboxes.

---

# About

ndm-backend is the server component of [ndm](https://github.com/ndm-cli/ndm).

It provides:
- package analysis
- sandbox execution
- analysis caching
- a REST API for the CLI

---

# Contents
- [Installation](#installation)
- [Docker Setup](docs/docker/README.md)
- [Documentation](docs/README.md)
- [Contribution](CONTRIBUTING.md)
- [Website](#website)
- [License](#license)
- [The Team](#the-team)

---

# Website
[api.ndm-cli.dev](https://api.ndm-cli.dev) here you can find the start of the backend.  
[ndm-cli.dev](https://ndm-cli.dev) is the official website of the NDM project.

---

# License
This project is published under the **Apache 2.0 License**.  
[More information](LICENSE)

---

# Installation
Please create a Fork if you want to contribute. Read [CONTRIBUTING](CONTRIBUTING.md)

## Prerequisites

- Postgres DB (mandatory)
- Redis (optional)
- Opensandbox Server (optional)

## Dependencies
Install dependencies and create virtual environment
```bash
uv sync
```

## Environment variables
Create a .env file in the root directory.

Copy the content of .env.example to .env and change the values as needed.

## Migrations
Run the following command to apply the migrations
```bash
uv run manage.py migrate
```

## Run the server
Finally, run the server
```bash
uv run manage.py runserver
```

# Docker Setup
If you want to run your own NDM Server use the provided docker image.  
You can find all the information about the Docker setup in the [docker documentation](docs/docker/README.md).

---

# The Team
| name         | role        | github                                           |
|--------------|-------------|--------------------------------------------------|
| entenute     | main dev    | [@entenute](https://github.com/entenute)         |
| KArtoffelUTE | backend dev | [@KArtoffelUTE](https://github.com/KArtoffelUTE) |
